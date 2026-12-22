"""Native Google Gemini image-generation module for LUMORA AI.

Uses the official ``google-genai`` Python SDK and ``GEMINI_API_KEY`` with
``gemini-3.1-flash-image`` (falling back to ``gemini-3.1-flash-lite-image`` or
``gemini-2.5-flash-image`` ONLY when a model returns HTTP 404 / NOT_FOUND).

Includes structured parsing of Google's ``RESOURCE_EXHAUSTED`` (HTTP 429)
payloads — distinguishing zero-quota model access, billing restrictions,
daily limits, and temporary per-minute rate limits — extracting exact quota
metrics and ``RetryInfo`` durations, and never auto-retrying zero-quota
models. No third-party image providers or fallbacks are used.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass, field
import math
import random
import re
import time
from typing import Any
from PIL import Image

from config import (
    DEFAULT_GEMINI_IMAGE_MODEL,
    GEMINI_IMAGE_FALLBACK_MODELS,
    get_provider_status,
    resolve_gemini_aspect_ratio,
)
from modules.image_processor import ImageProcessingError, load_image_from_bytes

__all__ = [
    "GenerationResult",
    "ImageGenerationError",
    "QuotaErrorInfo",
    "QuotaViolation",
    "generate_image",
    "parse_gemini_error",
]

DEFAULT_RATE_LIMIT_URL = "https://aistudio.google.com/docs/rate-limits"
DEFAULT_USAGE_URL = "https://aistudio.google.com/rate-limit"


@dataclass(frozen=True)
class QuotaViolation:
    """One structured quota metric entry reported by Google's QuotaFailure."""

    metric: str
    quota_id: str | None = None
    limit: int | None = None
    description: str | None = None
    model: str | None = None


@dataclass(frozen=True)
class QuotaErrorInfo:
    """Structured diagnostic details extracted from a Gemini API error."""

    category: str  # zero_quota | billing | daily_limit | rate_limit | auth | safety | bad_request | unavailable | not_found | unknown
    title: str
    summary: str
    guidance: str
    model: str
    http_code: int | None = None
    status: str | None = None
    retry_seconds: int | None = None
    retry_display: str | None = None
    should_auto_retry: bool = False
    violations: tuple[QuotaViolation, ...] = field(default_factory=tuple)
    help_url: str = DEFAULT_RATE_LIMIT_URL
    usage_url: str = DEFAULT_USAGE_URL


class ImageGenerationError(Exception):
    """Raised when Google Gemini fails to generate an image."""

    def __init__(self, message: str, info: QuotaErrorInfo | None = None) -> None:
        super().__init__(message)
        self.info = info


@dataclass(frozen=True)
class GenerationResult:
    """Artwork and generation metadata returned by :func:`generate_image`."""

    image: Image.Image
    prompt_used: str
    style_name: str
    width: int
    height: int
    seed: int
    provider_used: str
    model_used: str
    elapsed_seconds: float


def format_retry_duration(seconds: int | None) -> str | None:
    """Format a retry duration in seconds as a concise human-readable string."""
    if seconds is None or seconds <= 0:
        return None
    total = int(seconds)
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    parts: list[str] = []
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    if secs or not parts:
        parts.append(f"{secs}s")
    return " ".join(parts)


def _parse_duration_text(raw: str) -> int | None:
    """Parse Google duration strings like ``65764s`` or ``18h16m4.404s``."""
    if not raw:
        return None
    text = raw.strip()
    # Simple seconds format (e.g. RetryInfo.retryDelay = "65764s" or "42.5s").
    simple = re.fullmatch(r"(\d+(?:\.\d+)?)s", text)
    if simple:
        return max(1, int(math.ceil(float(simple.group(1)))))

    # Compound format (e.g. "18h16m4.40457978s", "2m30s").
    compound = re.search(
        r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?",
        text,
    )
    if compound and any(compound.groups()):
        hours = int(compound.group(1) or 0)
        minutes = int(compound.group(2) or 0)
        secs = float(compound.group(3) or 0.0)
        total = hours * 3600 + minutes * 60 + secs
        if total > 0:
            return int(math.ceil(total))
    return None


def _extract_error_envelope(exc: Exception) -> tuple[int | None, str | None, str, list[dict[str, Any]]]:
    """Extract (http_code, status, message, details_list) from a google-genai exception."""
    http_code = getattr(exc, "code", None)
    status = getattr(exc, "status", None)
    raw_msg = str(getattr(exc, "message", None) or str(exc))
    details_list: list[dict[str, Any]] = []

    details_attr = getattr(exc, "details", None)
    if isinstance(details_attr, dict):
        err_obj = details_attr.get("error", details_attr)
        if isinstance(err_obj, dict):
            if http_code is None and isinstance(err_obj.get("code"), int):
                http_code = err_obj["code"]
            if not status and err_obj.get("status"):
                status = str(err_obj["status"])
            if err_obj.get("message"):
                raw_msg = str(err_obj["message"])
            raw_details = err_obj.get("details")
            if isinstance(raw_details, list):
                details_list = [d for d in raw_details if isinstance(d, dict)]

    if http_code is None:
        m = re.search(r"\b(400|401|402|403|404|429|500|502|503|504)\b", raw_msg)
        if m:
            http_code = int(m.group(1))

    return http_code, status, raw_msg, details_list


def _extract_limits_by_metric_from_message(message: str) -> dict[str, int]:
    """Parse ``limit: N`` entries reported inline inside Google's error message."""
    limits: dict[str, int] = {}
    pattern = re.compile(
        r"metric:\s*([^,\s]+),\s*limit:\s*(\d+)(?:,\s*model:\s*([^,\s]+))?",
        re.IGNORECASE,
    )
    for metric, limit_str, model in pattern.findall(message):
        lim = int(limit_str)
        # Keep the lowest reported limit per metric so limit:0 is never masked.
        if metric not in limits or lim < limits[metric]:
            limits[metric] = lim
        if model:
            key = f"{metric}|{model}"
            if key not in limits or lim < limits[key]:
                limits[key] = lim
    return limits


def parse_gemini_error(exc: Exception, model_name: str) -> QuotaErrorInfo:
    """Inspect a Gemini SDK error and return structured quota/error diagnostics."""
    http_code, status, message, details_list = _extract_error_envelope(exc)
    upper_msg = message.upper()
    upper_status = (status or "").upper()

    retry_seconds: int | None = None
    help_url = DEFAULT_RATE_LIMIT_URL
    violations: list[QuotaViolation] = []
    inline_limits = _extract_limits_by_metric_from_message(message)

    for item in details_list:
        dtype = str(item.get("@type") or "")
        if dtype.endswith("RetryInfo") and item.get("retryDelay"):
            parsed = _parse_duration_text(str(item["retryDelay"]))
            if parsed is not None:
                retry_seconds = parsed
        elif dtype.endswith("Help"):
            links = item.get("links") or []
            if isinstance(links, list):
                for link in links:
                    if isinstance(link, dict) and link.get("url"):
                        help_url = str(link["url"])
                        break
        elif dtype.endswith("QuotaFailure"):
            raw_violations = item.get("violations") or []
            for v in raw_violations:
                if not isinstance(v, dict):
                    continue
                metric = str(v.get("quotaMetric") or "unknown")
                dims = v.get("quotaDimensions") if isinstance(v.get("quotaDimensions"), dict) else {}
                v_model = str(dims.get("model")) if dims.get("model") else model_name
                limit_val = inline_limits.get(f"{metric}|{v_model}", inline_limits.get(metric))
                violations.append(
                    QuotaViolation(
                        metric=metric,
                        quota_id=str(v.get("quotaId")) if v.get("quotaId") else None,
                        limit=limit_val,
                        description=str(v.get("description")) if v.get("description") else None,
                        model=v_model,
                    )
                )

    # Fallback: parse inline metrics if QuotaFailure details were absent.
    if not violations and inline_limits:
        seen_metrics: set[str] = set()
        for key, lim in inline_limits.items():
            metric = key.split("|", 1)[0]
            if metric in seen_metrics:
                continue
            seen_metrics.add(metric)
            violations.append(QuotaViolation(metric=metric, limit=lim, model=model_name))

    # Fallback: parse "Please retry in ..." from error message text.
    if retry_seconds is None:
        m_retry = re.search(r"retry in\s+([0-9hms\.]+)", message, re.IGNORECASE)
        if m_retry:
            retry_seconds = _parse_duration_text(m_retry.group(1))

    retry_display = format_retry_duration(retry_seconds)

    # Classify exact failure category.
    is_quota = (
        http_code == 429
        or "RESOURCE_EXHAUSTED" in upper_status
        or "RESOURCE_EXHAUSTED" in upper_msg
        or "QUOTA" in upper_msg
    )

    if is_quota:
        has_zero_limit = any(v.limit == 0 for v in violations) or "limit: 0" in message.lower()
        quota_ids_upper = " ".join((v.quota_id or "").upper() for v in violations)
        descs_lower = " ".join((v.description or "").lower() for v in violations)
        combined = f"{quota_ids_upper} {upper_msg}"

        has_billing_cue = any(
            tok in message.lower()
            for tok in ("billing account", "enable billing", "billing is not enabled", "billing required")
        )
        is_daily = "PERDAY" in combined or "per day" in descs_lower or "per day" in message.lower()
        is_per_minute = (
            "PERMINUTE" in combined
            or "per minute" in descs_lower
            or "per minute" in message.lower()
        )

        if has_zero_limit:
            return QuotaErrorInfo(
                category="zero_quota",
                title="Zero Quota on Current Plan",
                summary=(
                    f"Model `{model_name}` currently has a limit of 0 on your API key's tier "
                    "(HTTP 429 · RESOURCE_EXHAUSTED). Automatic retries are disabled because "
                    "requests cannot succeed until quota is enabled."
                ),
                guidance=(
                    "Enable billing or upgrade your plan in Google AI Studio to unlock image "
                    "generation quota. Your enhanced prompt has been preserved, and AI Prompt "
                    "Enhancement remains fully available."
                ),
                model=model_name,
                http_code=http_code or 429,
                status=status or "RESOURCE_EXHAUSTED",
                retry_seconds=retry_seconds,
                retry_display=retry_display,
                should_auto_retry=False,
                violations=tuple(violations),
                help_url=help_url,
            )

        if has_billing_cue:
            return QuotaErrorInfo(
                category="billing",
                title="Billing Configuration Required",
                summary=(
                    f"Google Gemini declined image generation on `{model_name}` because billing "
                    "is not active on the associated project (HTTP 429 · RESOURCE_EXHAUSTED)."
                ),
                guidance=(
                    "Link an active billing account in Google AI Studio / Google Cloud Console "
                    "for this API key. Your enhanced prompt has been preserved."
                ),
                model=model_name,
                http_code=http_code or 429,
                status=status or "RESOURCE_EXHAUSTED",
                retry_seconds=retry_seconds,
                retry_display=retry_display,
                should_auto_retry=False,
                violations=tuple(violations),
                help_url=help_url,
            )

        if is_daily and (retry_seconds is None or retry_seconds > 300):
            when_note = f" Retry window reported by Google: {retry_display}." if retry_display else ""
            return QuotaErrorInfo(
                category="daily_limit",
                title="Daily Quota Limit Reached",
                summary=(
                    f"You have reached today's request limit for `{model_name}` "
                    f"(HTTP 429 · RESOURCE_EXHAUSTED).{when_note}"
                ),
                guidance=(
                    "Wait for the daily quota reset or raise your daily limit in Google AI Studio. "
                    "Your enhanced prompt is saved so you can generate right away when quota resets."
                ),
                model=model_name,
                http_code=http_code or 429,
                status=status or "RESOURCE_EXHAUSTED",
                retry_seconds=retry_seconds,
                retry_display=retry_display,
                should_auto_retry=False,
                violations=tuple(violations),
                help_url=help_url,
            )

        # Temporary per-minute rate limit (RPM / TPM).
        wait_note = f" Please wait {retry_display} before trying again." if retry_display else " Please wait briefly before retrying."
        return QuotaErrorInfo(
            category="rate_limit",
            title="Temporary Rate Limit",
            summary=(
                f"Per-minute {'rate' if is_per_minute else 'usage'} limit reached for `{model_name}` "
                f"(HTTP 429 · RESOURCE_EXHAUSTED).{wait_note}"
            ),
            guidance=(
                "Your enhanced prompt is preserved. Wait for the countdown below to finish, "
                "then click Generate Artwork again."
            ),
            model=model_name,
            http_code=http_code or 429,
            status=status or "RESOURCE_EXHAUSTED",
            retry_seconds=retry_seconds or 30,
            retry_display=retry_display or "30s",
            should_auto_retry=bool(retry_seconds and 0 < retry_seconds <= 120),
            violations=tuple(violations),
            help_url=help_url,
        )

    if http_code in (401, 403) or "PERMISSION_DENIED" in upper_status or "API_KEY_INVALID" in upper_msg:
        return QuotaErrorInfo(
            category="auth",
            title="API Key Rejected",
            summary=(
                f"Google Gemini rejected your API key or permissions for `{model_name}` "
                f"(HTTP {http_code or 401})."
            ),
            guidance="Verify `GEMINI_API_KEY` in `.env` or `.streamlit/secrets.toml`.",
            model=model_name,
            http_code=http_code or 401,
            status=status or "UNAUTHENTICATED",
            help_url=help_url,
        )

    if "SAFETY" in upper_msg or "BLOCKED" in upper_msg or "PROHIBITED" in upper_msg:
        return QuotaErrorInfo(
            category="safety",
            title="Prompt Blocked by Safety Policy",
            summary="Google Gemini declined to generate an image for this prompt due to safety guidelines.",
            guidance="Adjust phrasing in your enhanced prompt and try generating again.",
            model=model_name,
            http_code=http_code,
            status=status or "SAFETY_BLOCKED",
            help_url=help_url,
        )

    if http_code == 400 or "INVALID_ARGUMENT" in upper_status:
        return QuotaErrorInfo(
            category="bad_request",
            title="Invalid Generation Request",
            summary=f"Google Gemini rejected the request parameters: {message[:220]}",
            guidance="Check your prompt wording and selected aspect ratio, then retry.",
            model=model_name,
            http_code=400,
            status=status or "INVALID_ARGUMENT",
            help_url=help_url,
        )

    if http_code == 503 or "UNAVAILABLE" in upper_status:
        return QuotaErrorInfo(
            category="unavailable",
            title="Gemini Temporarily Busy",
            summary=f"`{model_name}` is temporarily unavailable (HTTP 503).",
            guidance="Wait a few seconds and click Generate Artwork again. Your prompt is saved.",
            model=model_name,
            http_code=503,
            status=status or "UNAVAILABLE",
            retry_seconds=retry_seconds or 15,
            retry_display=retry_display or "15s",
            should_auto_retry=True,
            help_url=help_url,
        )

    if http_code == 404 or "NOT_FOUND" in upper_status:
        return QuotaErrorInfo(
            category="not_found",
            title="Model Not Available",
            summary=f"Gemini model `{model_name}` is not available for this API key (HTTP 404).",
            guidance="Check your Google AI Studio model availability settings.",
            model=model_name,
            http_code=404,
            status=status or "NOT_FOUND",
            help_url=help_url,
        )

    return QuotaErrorInfo(
        category="unknown",
        title="Image Generation Error",
        summary=f"Google Gemini could not complete this request: {message[:240]}",
        guidance="Your enhanced prompt has been preserved. Please try again in a moment.",
        model=model_name,
        http_code=http_code,
        status=status,
        retry_seconds=retry_seconds,
        retry_display=retry_display,
        help_url=help_url,
    )


def _extract_image_bytes(response: object) -> bytes | None:
    """Extract raw image bytes from a ``google-genai`` generate_content response."""
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            inline_data = getattr(part, "inline_data", None)
            if inline_data is None:
                continue
            mime_type = str(getattr(inline_data, "mime_type", "") or "").lower()
            if mime_type and not mime_type.startswith("image/"):
                continue
            data = getattr(inline_data, "data", None)
            if not data:
                continue
            if isinstance(data, (bytes, bytearray)):
                return bytes(data)
            if isinstance(data, str):
                payload = data.split(",", 1)[1] if data.lstrip().startswith("data:") and "," in data else data
                try:
                    return base64.b64decode(payload, validate=False)
                except (binascii.Error, ValueError) as exc:
                    raise ImageGenerationError(
                        "Failed to decode Base64 image data returned by Google Gemini."
                    ) from exc
    return None


def _extract_text_feedback(response: object) -> str:
    """Pull any explanatory text returned when Gemini declines to emit an image."""
    texts: list[str] = []
    candidates = getattr(response, "candidates", None) or []
    for candidate in candidates:
        content = getattr(candidate, "content", None)
        parts = getattr(content, "parts", None) or []
        for part in parts:
            text = getattr(part, "text", None)
            if text:
                texts.append(str(text).strip())
    return " ".join(texts).strip()[:240]


def generate_image(
    prompt: str,
    style_name: str,
    width: int = 1024,
    height: int = 1024,
    seed: int | None = None,
    provider: str | None = None,
) -> GenerationResult:
    """Generate an original image using Google Gemini's native image model.

    Never auto-retries when a model has zero available quota or daily/billing
    limits. Never falls back to any third-party image provider.
    """
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        raise ImageGenerationError(
            "Please provide a prompt (or enhance your idea first) before generating."
        )

    status = get_provider_status()
    if not status.gemini_key:
        raise ImageGenerationError(
            "GEMINI_API_KEY is not configured. Add it to `.env` or "
            "`.streamlit/secrets.toml` to generate images with Google Gemini.",
            info=QuotaErrorInfo(
                category="auth",
                title="Gemini API Key Missing",
                summary="No `GEMINI_API_KEY` was found in your environment or Streamlit secrets.",
                guidance="Add `GEMINI_API_KEY` to `.env` or `.streamlit/secrets.toml` and retry.",
                model=DEFAULT_GEMINI_IMAGE_MODEL,
            ),
        )

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise ImageGenerationError(
            "The `google-genai` package is not installed. Run: python -m pip install google-genai"
        ) from exc

    resolved_seed = int(seed) if seed is not None else random.randint(1, 9_999_999)
    aspect_ratio = resolve_gemini_aspect_ratio(width, height)
    candidate_models = GEMINI_IMAGE_FALLBACK_MODELS or (DEFAULT_GEMINI_IMAGE_MODEL,)

    started = time.perf_counter()
    last_info: QuotaErrorInfo | None = None

    try:
        # Disable hidden SDK retries so zero-quota 429 errors fail fast and cleanly.
        http_opts = None
        if hasattr(types, "HttpOptions") and hasattr(types, "HttpRetryOptions"):
            http_opts = types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=1)
            )
        client_kwargs: dict[str, Any] = {"api_key": status.gemini_key}
        if http_opts is not None:
            client_kwargs["http_options"] = http_opts
        client = genai.Client(**client_kwargs)

        for model_name in candidate_models:
            try:
                config = types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
                )
                response = client.models.generate_content(
                    model=model_name,
                    contents=clean_prompt,
                    config=config,
                )
            except Exception as exc:
                info = parse_gemini_error(exc, model_name=model_name)
                if info.category == "not_found":
                    last_info = info
                    continue
                # Do NOT auto-retry or cycle models on zero-quota, billing, daily, or rate limits.
                raise ImageGenerationError(info.summary, info=info) from exc

            raw_bytes = _extract_image_bytes(response)
            if not raw_bytes:
                feedback = _extract_text_feedback(response)
                detail = f" Model message: {feedback}" if feedback else ""
                info = QuotaErrorInfo(
                    category="safety" if feedback else "unknown",
                    title="No Image Returned",
                    summary=f"Google Gemini did not return an image for this prompt.{detail}",
                    guidance="Your enhanced prompt has been preserved. Try rephrasing gently and retry.",
                    model=model_name,
                )
                raise ImageGenerationError(info.summary, info=info)

            try:
                image = load_image_from_bytes(raw_bytes)
            except ImageProcessingError as exc:
                raise ImageGenerationError(str(exc)) from exc

            # Match Compact Square (512) preset cleanly when requested.
            if width == 512 and height == 512 and (image.width > 512 or image.height > 512):
                image = image.resize((512, 512), Image.Resampling.LANCZOS)

            elapsed = time.perf_counter() - started
            return GenerationResult(
                image=image,
                prompt_used=clean_prompt,
                style_name=style_name,
                width=image.width,
                height=image.height,
                seed=resolved_seed,
                provider_used="Google Gemini",
                model_used=model_name,
                elapsed_seconds=round(elapsed, 2),
            )
    except ImageGenerationError:
        raise
    except Exception as exc:
        info = parse_gemini_error(exc, model_name=DEFAULT_GEMINI_IMAGE_MODEL)
        raise ImageGenerationError(info.summary, info=info) from exc

    final_info = last_info or QuotaErrorInfo(
        category="not_found",
        title="Model Not Available",
        summary="No supported Google Gemini image model is available for this API key.",
        guidance="Verify image model availability in Google AI Studio.",
        model=DEFAULT_GEMINI_IMAGE_MODEL,
    )
    raise ImageGenerationError(final_info.summary, info=final_info)
