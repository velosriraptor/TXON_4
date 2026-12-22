"""Native Google Gemini image-generation module for LUMORA AI.

Uses the official ``google-genai`` Python SDK and ``GEMINI_API_KEY`` with
``gemini-3.1-flash-image`` (falling back to ``gemini-3.1-flash-lite-image`` or
``gemini-2.5-flash-image`` only if a model returns HTTP 404 / NOT_FOUND).
No third-party image providers or fallbacks are used.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
import random
import time
from PIL import Image

from config import (
    DEFAULT_GEMINI_IMAGE_MODEL,
    GEMINI_IMAGE_FALLBACK_MODELS,
    get_provider_status,
    resolve_gemini_aspect_ratio,
)
from modules.image_processor import ImageProcessingError, load_image_from_bytes

__all__ = ["GenerationResult", "ImageGenerationError", "generate_image"]


class ImageGenerationError(Exception):
    """Raised when Google Gemini fails to generate an image."""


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


def _format_gemini_image_error(exc: Exception) -> str:
    """Map Gemini SDK errors into clear, actionable user-facing messages."""
    err_str = str(exc)
    upper = err_str.upper()

    if "429" in err_str or "RESOURCE_EXHAUSTED" in upper or "QUOTA" in upper:
        return (
            "Google Gemini image quota or usage limit exceeded (HTTP 429). "
            "Check your Google AI Studio plan, rate limits, and billing status — "
            "native Gemini image generation requires available image quota on your API key."
        )
    if "401" in err_str or "403" in err_str or "PERMISSION_DENIED" in upper or "API_KEY_INVALID" in upper:
        return (
            "Google Gemini rejected your API key or permissions (HTTP 401/403). "
            "Verify `GEMINI_API_KEY` in `.env` or `.streamlit/secrets.toml`."
        )
    if "SAFETY" in upper or "BLOCKED" in upper or "PROHIBITED" in upper:
        return (
            "Google Gemini could not generate this image due to safety policies. "
            "Please adjust your prompt and try again."
        )
    if "400" in err_str or "INVALID_ARGUMENT" in upper:
        return f"Google Gemini rejected the request (HTTP 400): {err_str[:240]}"
    if "503" in err_str or "UNAVAILABLE" in upper:
        return (
            "Google Gemini image service is temporarily busy (HTTP 503). "
            "Please wait a moment and try again."
        )
    if "404" in err_str or "NOT_FOUND" in upper:
        return (
            "The requested Gemini image model is unavailable for this API key (HTTP 404)."
        )
    return f"Google Gemini image generation error: {err_str[:280]}"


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

    Args:
        prompt: Detailed text prompt describing the artwork to render.
        style_name: Selected visual style name for metadata tracking.
        width: Target width used to resolve aspect ratio (and compact 512 resize).
        height: Target height used to resolve aspect ratio (and compact 512 resize).
        seed: Optional integer seed stored in generation metadata.
        provider: Optional display label (always uses Google Gemini).

    Returns:
        A :class:`GenerationResult` containing the decoded Pillow image and metadata.

    Raises:
        ImageGenerationError: If prompt is empty, ``GEMINI_API_KEY`` is missing,
            or Gemini fails to return an image.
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
            "`.streamlit/secrets.toml` to generate images with Google Gemini."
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
    last_error: str | None = None

    try:
        client = genai.Client(api_key=status.gemini_key)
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
                err_str = str(exc)
                if "404" in err_str or "NOT_FOUND" in err_str.upper():
                    last_error = _format_gemini_image_error(exc)
                    continue
                raise ImageGenerationError(_format_gemini_image_error(exc)) from exc

            raw_bytes = _extract_image_bytes(response)
            if not raw_bytes:
                feedback = _extract_text_feedback(response)
                detail = f" Model message: {feedback}" if feedback else ""
                raise ImageGenerationError(
                    "Google Gemini did not return an image for this prompt."
                    f"{detail} Please rephrase your prompt and try again."
                )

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
        raise ImageGenerationError(_format_gemini_image_error(exc)) from exc

    raise ImageGenerationError(
        last_error or "No supported Google Gemini image model is available for this API key."
    )
