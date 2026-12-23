"""Hugging Face Inference Providers image-generation module for LUMORA AI.

Uses ``huggingface_hub.InferenceClient(provider="auto", api_key=HF_TOKEN)``
to generate original artwork from enhanced prompts — with zero Gemini
image-generation calls. Validates and normalizes returned images with
Pillow (PIL) for preview, PNG, and JPEG downloads.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from io import BytesIO
import random
import re
import time
from typing import Any
from PIL import Image

from config import (
    DEFAULT_HF_IMAGE_MODEL,
    HF_IMAGE_FALLBACK_MODELS,
    IMAGE_REQUEST_TIMEOUT,
    get_provider_status,
)
from modules.image_processor import ImageProcessingError, load_image_from_bytes

__all__ = [
    "GenerationResult",
    "ImageGenerationError",
    "QuotaErrorInfo",
    "QuotaViolation",
    "generate_image",
    "parse_hf_error",
]

HF_TOKENS_URL = "https://huggingface.co/settings/tokens"
HF_BILLING_URL = "https://huggingface.co/settings/billing"
HF_INFERENCE_DOCS_URL = "https://huggingface.co/docs/inference-providers"


@dataclass(frozen=True)
class QuotaViolation:
    """Structured diagnostic detail entry for the UI error card."""

    metric: str
    quota_id: str | None = None
    limit: int | None = None
    description: str | None = None
    model: str | None = None


@dataclass(frozen=True)
class QuotaErrorInfo:
    """Structured error metadata rendered cleanly by ``render_quota_error_card``."""

    category: str  # zero_quota | billing | rate_limit | auth | bad_request | unavailable | not_found | unknown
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
    help_url: str = HF_INFERENCE_DOCS_URL
    usage_url: str = HF_BILLING_URL


class ImageGenerationError(Exception):
    """Raised when Hugging Face Inference Providers fails to generate an image."""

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


def _extract_status_code(exc: Exception) -> int | None:
    """Best-effort HTTP status code extraction from Hugging Face exceptions."""
    response = getattr(exc, "response", None)
    status_code = getattr(response, "status_code", None)
    if isinstance(status_code, int):
        return status_code
    match = re.search(
        r"\b(400|401|402|403|404|408|410|422|429|500|502|503|504)\b",
        str(exc),
    )
    return int(match.group(1)) if match else None


def _is_retryable_model_error(info: QuotaErrorInfo) -> bool:
    """Return True when trying the next Hugging Face fallback model may succeed."""
    return info.category in ("not_found", "unavailable")


def parse_hf_error(exc: Exception, model_name: str) -> QuotaErrorInfo:
    """Convert raw Hugging Face SDK exceptions into structured user-friendly diagnostics."""
    http_code = _extract_status_code(exc)
    raw_msg = str(exc).strip()
    lower = raw_msg.lower()

    if http_code in (401, 403) or "unauthorized" in lower or "forbidden" in lower:
        return QuotaErrorInfo(
            category="auth",
            title="Hugging Face Token Rejected",
            summary=(
                f"Authentication failed for `{model_name}` (HTTP {http_code or 401}). "
                "Verify your `HF_TOKEN` and confirm it has **Make calls to Inference Providers** permission."
            ),
            guidance=(
                "Create or update a fine-grained token at Hugging Face Settings → Access Tokens "
                "and set `HF_TOKEN` in `.env` or Streamlit Cloud → App Settings → Secrets."
            ),
            model=model_name,
            http_code=http_code or 401,
            status="UNAUTHORIZED",
            help_url=HF_TOKENS_URL,
            usage_url=HF_TOKENS_URL,
        )

    if http_code == 402 or "payment required" in lower or "credit" in lower or "quota" in lower:
        return QuotaErrorInfo(
            category="billing",
            title="Inference Providers Credits Exhausted",
            summary=(
                f"Hugging Face Inference Providers returned HTTP {http_code or 402} (Payment Required) "
                f"for `{model_name}`. Your monthly included credits or provider balance appear exhausted."
            ),
            guidance=(
                "Check your balance or add Inference credits under Hugging Face Settings → Billing. "
                "Your enhanced prompt has been preserved, and AI Prompt Enhancement remains available."
            ),
            model=model_name,
            http_code=http_code or 402,
            status="PAYMENT_REQUIRED",
            should_auto_retry=False,
            violations=(
                QuotaViolation(
                    metric="huggingface_inference_credits",
                    quota_id="InferenceProvidersCredits",
                    limit=0,
                    model=model_name,
                ),
            ),
            help_url=HF_INFERENCE_DOCS_URL,
            usage_url=HF_BILLING_URL,
        )

    if http_code == 429 or "rate limit" in lower or "too many requests" in lower:
        retry_secs = 30
        m_retry = re.search(r"retry[- ]?(?:after|in)\s+(\d+)", raw_msg, re.IGNORECASE)
        if m_retry:
            retry_secs = max(5, int(m_retry.group(1)))
        return QuotaErrorInfo(
            category="rate_limit",
            title="Temporary Rate Limit",
            summary=(
                f"Hugging Face Inference Providers rate limit reached for `{model_name}` (HTTP 429). "
                f"Please wait {retry_secs}s before retrying."
            ),
            guidance=(
                "Your enhanced prompt is preserved. Wait for the countdown to finish, "
                "then click Generate Artwork again."
            ),
            model=model_name,
            http_code=429,
            status="TOO_MANY_REQUESTS",
            retry_seconds=retry_secs,
            retry_display=f"{retry_secs}s",
            should_auto_retry=False,
            help_url=HF_INFERENCE_DOCS_URL,
            usage_url=HF_BILLING_URL,
        )

    if (
        http_code in (404, 410, 422)
        or "not found" in lower
        or "not supported" in lower
        or "no provider" in lower
        or "gone" in lower
    ):
        return QuotaErrorInfo(
            category="not_found",
            title="Model or Provider Unavailable",
            summary=(
                f"Hugging Face model `{model_name}` or a text-to-image provider for it "
                f"is currently unavailable (HTTP {http_code or 404})."
            ),
            guidance="Please retry shortly or check available Inference Providers on Hugging Face.",
            model=model_name,
            http_code=http_code or 404,
            status="UNAVAILABLE",
            help_url=HF_INFERENCE_DOCS_URL,
            usage_url=HF_BILLING_URL,
        )

    if http_code in (500, 502, 503, 504) or "loading" in lower or "warm" in lower:
        return QuotaErrorInfo(
            category="unavailable",
            title="Provider Temporarily Busy",
            summary=(
                f"The Hugging Face Inference Provider for `{model_name}` is temporarily busy "
                f"or warming up (HTTP {http_code or 503})."
            ),
            guidance="Wait a few seconds and try generating again. Your enhanced prompt is saved.",
            model=model_name,
            http_code=http_code or 503,
            status="SERVICE_UNAVAILABLE",
            retry_seconds=15,
            retry_display="15s",
            should_auto_retry=False,
            help_url=HF_INFERENCE_DOCS_URL,
            usage_url=HF_BILLING_URL,
        )

    if "timeout" in lower or "timed out" in lower or http_code == 408:
        return QuotaErrorInfo(
            category="unavailable",
            title="Generation Timed Out",
            summary=(
                f"Hugging Face took too long to respond for `{model_name}`. "
                "The provider may be under heavy load."
            ),
            guidance="Try again or pick Compact Square (512). Your enhanced prompt is preserved.",
            model=model_name,
            http_code=408,
            status="TIMEOUT",
            help_url=HF_INFERENCE_DOCS_URL,
            usage_url=HF_BILLING_URL,
        )

    return QuotaErrorInfo(
        category="unknown",
        title="Image Generation Error",
        summary=f"Hugging Face could not generate this image with `{model_name}`: {raw_msg[:220]}",
        guidance="Your enhanced prompt has been preserved. Please try again in a moment.",
        model=model_name,
        http_code=http_code,
        help_url=HF_INFERENCE_DOCS_URL,
        usage_url=HF_BILLING_URL,
    )


def _normalize_hf_image(raw_result: Any) -> Image.Image:
    """Validate a Hugging Face text_to_image response and return a normalized PIL Image."""
    if raw_result is None:
        raise ImageGenerationError("Hugging Face returned an empty image response.")

    if isinstance(raw_result, Image.Image):
        buf = BytesIO()
        raw_result.save(buf, format="PNG")
        return load_image_from_bytes(buf.getvalue())

    if isinstance(raw_result, (bytes, bytearray)):
        return load_image_from_bytes(bytes(raw_result))

    raise ImageGenerationError(
        f"Unexpected image payload type from Hugging Face: {type(raw_result).__name__}."
    )


def generate_image(
    prompt: str,
    style_name: str,
    width: int = 1024,
    height: int = 1024,
    seed: int | None = None,
    provider: str | None = None,
) -> GenerationResult:
    """Generate an original image using Hugging Face Inference Providers.

    Requires ``HF_TOKEN`` in environment variables (``.env``) or Streamlit secrets.
    Never falls back to Gemini image generation.
    """
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        raise ImageGenerationError(
            "Please provide a prompt (or enhance your idea first) before generating."
        )

    status = get_provider_status()
    if not status.hf_token:
        info = QuotaErrorInfo(
            category="auth",
            title="HF_TOKEN Missing",
            summary=(
                "No `HF_TOKEN` environment variable or Streamlit secret was found. "
                "Image generation requires a Hugging Face access token with Inference Providers permission."
            ),
            guidance=(
                "Add `HF_TOKEN=hf_your_token_here` to `.env` locally or to "
                "Streamlit Community Cloud → App Settings → Secrets, then reload the app."
            ),
            model=DEFAULT_HF_IMAGE_MODEL,
            help_url=HF_TOKENS_URL,
            usage_url=HF_TOKENS_URL,
        )
        raise ImageGenerationError(info.summary, info=info)

    try:
        from huggingface_hub import InferenceClient
    except ImportError as exc:
        raise ImageGenerationError(
            "The `huggingface_hub` package is not installed. Run: python -m pip install huggingface_hub"
        ) from exc

    resolved_seed = int(seed) if seed is not None else random.randint(1, 9_999_999)
    candidate_models = HF_IMAGE_FALLBACK_MODELS or (DEFAULT_HF_IMAGE_MODEL,)
    started = time.perf_counter()
    last_info: QuotaErrorInfo | None = None

    client = InferenceClient(
        provider="auto",
        api_key=status.hf_token,
        timeout=IMAGE_REQUEST_TIMEOUT,
    )

    for model_name in candidate_models:
        try:
            raw_image = client.text_to_image(
                prompt=clean_prompt,
                model=model_name,
                width=width,
                height=height,
                seed=resolved_seed,
            )
            image = _normalize_hf_image(raw_image)
        except ImageGenerationError:
            raise
        except ImageProcessingError as exc:
            raise ImageGenerationError(str(exc)) from exc
        except Exception as exc:
            info = parse_hf_error(exc, model_name=model_name)
            if _is_retryable_model_error(info):
                last_info = info
                continue
            # Do NOT retry auth, billing/credit, or rate-limit errors across models.
            raise ImageGenerationError(info.summary, info=info) from exc

        elapsed = time.perf_counter() - started
        return GenerationResult(
            image=image,
            prompt_used=clean_prompt,
            style_name=style_name,
            width=image.width,
            height=image.height,
            seed=resolved_seed,
            provider_used="Hugging Face",
            model_used=model_name,
            elapsed_seconds=round(elapsed, 2),
        )

    final_info = last_info or QuotaErrorInfo(
        category="not_found",
        title="Model Unavailable",
        summary="No Hugging Face text-to-image model/provider is currently available.",
        guidance="Check Inference Providers status on Hugging Face and try again shortly.",
        model=DEFAULT_HF_IMAGE_MODEL,
        help_url=HF_INFERENCE_DOCS_URL,
        usage_url=HF_BILLING_URL,
    )
    raise ImageGenerationError(final_info.summary, info=final_info)
