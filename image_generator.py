"""Text-to-image generation module for LUMORA AI.

Uses **Cloudflare Workers AI** (``@cf/black-forest-labs/flux-1-schnell``) via
Python ``requests`` as the primary image-generation backend, authenticated
with ``CLOUDFLARE_ACCOUNT_ID`` and ``CLOUDFLARE_API_TOKEN`` from Streamlit
secrets or environment variables. Optionally supports Hugging Face Inference
API (``FLUX.1-schnell``) when ``HF_TOKEN`` is configured.

Pollinations AI is intentionally NOT used for image generation or fallback.
"""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
import random
import time
import requests
from PIL import Image

from config import (
    CLOUDFLARE_API_BASE_URL,
    DEFAULT_CLOUDFLARE_IMAGE_MODEL,
    DEFAULT_CLOUDFLARE_STEPS,
    DEFAULT_HF_IMAGE_MODEL,
    HUGGINGFACE_ROUTER_URL,
    IMAGE_API_TIMEOUT,
    IMAGE_MAX_RETRIES,
    get_provider_status,
)
from modules.image_processor import ImageProcessingError, load_image_from_bytes

__all__ = ["GenerationResult", "ImageGenerationError", "generate_image"]


class ImageGenerationError(Exception):
    """Raised when an image-generation API request fails."""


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


def _parse_cloudflare_error(response: requests.Response) -> tuple[str, int | None]:
    """Extract a readable message and optional numeric error code from Cloudflare JSON."""
    try:
        data = response.json()
    except ValueError:
        text = response.text.strip()[:240]
        return text or f"HTTP {response.status_code}", None

    if isinstance(data, dict):
        errors = data.get("errors")
        if isinstance(errors, list) and errors:
            first = errors[0]
            if isinstance(first, dict):
                code = first.get("code")
                msg = str(first.get("message") or "").strip()
                if msg:
                    return msg, code if isinstance(code, int) else None
        msg = str(data.get("message") or "").strip()
        if msg:
            return msg, None
    return f"HTTP {response.status_code}", None


def _is_quota_error(status_code: int, message: str, error_code: int | None) -> bool:
    """Identify Cloudflare rate-limit or daily neuron quota exhaustion."""
    lowered = message.lower()
    if status_code == 429:
        return True
    if error_code in (4006, 3036, 7000, 10000):
        # 3036: daily free allocation / neuron quota exceeded on Workers AI
        if error_code == 3036 or "quota" in lowered or "limit" in lowered:
            return True
    return any(
        token in lowered
        for token in (
            "daily free allocation",
            "quota exceeded",
            "rate limit",
            "neurons",
            "allocation",
            "too many requests",
        )
    )


def _decode_cloudflare_image(response: requests.Response) -> Image.Image:
    """Decode Cloudflare Workers AI FLUX JSON base64 payload (or binary image) with Pillow."""
    content_type = response.headers.get("content-type", "").lower()

    # Some Workers AI deployments may return binary image bytes directly.
    if content_type.startswith("image/"):
        return load_image_from_bytes(response.content)

    try:
        data = response.json()
    except ValueError as exc:
        raise ImageGenerationError(
            "Cloudflare Workers AI returned an unreadable non-JSON response."
        ) from exc

    if not isinstance(data, dict):
        raise ImageGenerationError(
            "Cloudflare Workers AI returned an unexpected response payload."
        )

    if data.get("success") is False:
        err_msg, err_code = _parse_cloudflare_error(response)
        if _is_quota_error(response.status_code, err_msg, err_code):
            raise ImageGenerationError(
                f"Cloudflare Workers AI quota or rate limit reached: {err_msg}. "
                "Wait for your daily free neuron allocation to reset or check your Cloudflare billing plan."
            )
        raise ImageGenerationError(f"Cloudflare Workers AI error: {err_msg}")

    result = data.get("result")
    b64_image = result.get("image") if isinstance(result, dict) else None
    if not b64_image or not isinstance(b64_image, str):
        raise ImageGenerationError(
            "Cloudflare Workers AI response did not include an image payload (`result.image`)."
        )

    # Strip optional data URI prefix if present.
    if "," in b64_image and b64_image.lstrip().startswith("data:"):
        b64_image = b64_image.split(",", 1)[1]

    try:
        raw_bytes = base64.b64decode(b64_image, validate=False)
    except (binascii.Error, ValueError) as exc:
        raise ImageGenerationError(
            "Failed to decode the Base64 image returned by Cloudflare Workers AI."
        ) from exc

    return load_image_from_bytes(raw_bytes)


def _generate_with_cloudflare(
    prompt: str,
    seed: int,
    account_id: str,
    api_token: str,
    steps: int = DEFAULT_CLOUDFLARE_STEPS,
    model: str = DEFAULT_CLOUDFLARE_IMAGE_MODEL,
) -> tuple[Image.Image, str]:
    """Generate an image using Cloudflare Workers AI FLUX.1-schnell via REST."""
    url = f"{CLOUDFLARE_API_BASE_URL}/{account_id}/ai/run/{model}"
    headers = {
        "Authorization": f"Bearer {api_token}",
        "Content-Type": "application/json",
    }
    payload: dict[str, object] = {
        "prompt": prompt[:2048],
        "steps": max(1, min(8, int(steps))),
        "seed": int(seed),
    }

    last_error = "Unknown Cloudflare Workers AI error."

    for attempt in range(IMAGE_MAX_RETRIES + 1):
        try:
            response = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=IMAGE_API_TIMEOUT,
            )
        except requests.Timeout:
            last_error = (
                "Cloudflare Workers AI request timed out. Please try again in a moment."
            )
            if attempt < IMAGE_MAX_RETRIES:
                time.sleep(1.5 * (attempt + 1))
                continue
            break
        except requests.RequestException as exc:
            last_error = f"Network error while contacting Cloudflare Workers AI: {exc}"
            if attempt < IMAGE_MAX_RETRIES:
                time.sleep(1.5)
                continue
            break

        if response.status_code == 200:
            try:
                image = _decode_cloudflare_image(response)
                return image, model
            except ImageProcessingError as exc:
                raise ImageGenerationError(str(exc)) from exc

        err_msg, err_code = _parse_cloudflare_error(response)

        if response.status_code == 401:
            raise ImageGenerationError(
                "Cloudflare authentication failed (HTTP 401). "
                "Verify your CLOUDFLARE_API_TOKEN in `.env` or `.streamlit/secrets.toml`."
            )
        if response.status_code == 403:
            raise ImageGenerationError(
                "Cloudflare rejected access (HTTP 403). Ensure your CLOUDFLARE_ACCOUNT_ID is "
                "correct and your API token has Workers AI permissions."
            )
        if _is_quota_error(response.status_code, err_msg, err_code):
            raise ImageGenerationError(
                f"Cloudflare Workers AI quota or rate limit exceeded (HTTP {response.status_code}): "
                f"{err_msg}. Check your daily neuron allocation or upgrade your Cloudflare plan."
            )
        if response.status_code == 400:
            raise ImageGenerationError(
                f"Cloudflare Workers AI rejected the request (HTTP 400): {err_msg}"
            )
        if response.status_code in (500, 502, 503, 504):
            last_error = (
                f"Cloudflare Workers AI is temporarily unavailable (HTTP {response.status_code}): "
                f"{err_msg}. Please try again shortly."
            )
            if attempt < IMAGE_MAX_RETRIES:
                time.sleep(2.0 * (attempt + 1))
                continue
            break

        raise ImageGenerationError(
            f"Cloudflare Workers AI returned HTTP {response.status_code}: {err_msg}"
        )

    raise ImageGenerationError(last_error)


def _generate_with_huggingface(
    prompt: str,
    width: int,
    height: int,
    seed: int,
    hf_token: str,
) -> tuple[Image.Image, str]:
    """Optional Hugging Face Inference API (FLUX.1-schnell) image generator."""
    url = f"{HUGGINGFACE_ROUTER_URL}/{DEFAULT_HF_IMAGE_MODEL}"
    headers = {
        "Authorization": f"Bearer {hf_token}",
        "Accept": "image/png",
        "Content-Type": "application/json",
    }
    payload = {
        "inputs": prompt,
        "parameters": {
            "width": width,
            "height": height,
            "seed": seed,
        },
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=IMAGE_API_TIMEOUT,
        )
    except requests.Timeout as exc:
        raise ImageGenerationError(
            "Hugging Face image generation timed out. Please try again."
        ) from exc
    except requests.RequestException as exc:
        raise ImageGenerationError(
            f"Network error while contacting Hugging Face: {exc}"
        ) from exc

    if response.status_code == 401:
        raise ImageGenerationError(
            "Hugging Face rejected the API token (HTTP 401). "
            "Check your HF_TOKEN in .env or Streamlit secrets."
        )
    if response.status_code == 503:
        raise ImageGenerationError(
            "The Hugging Face model is warming up (HTTP 503). "
            "Please wait 15–20 seconds and retry."
        )
    if response.status_code == 429:
        raise ImageGenerationError(
            "Hugging Face rate limit reached (HTTP 429). Please retry shortly."
        )
    if response.status_code >= 400:
        detail = response.text[:220].strip()
        raise ImageGenerationError(
            f"Hugging Face API returned HTTP {response.status_code}. {detail}"
        )

    try:
        image = load_image_from_bytes(response.content)
    except ImageProcessingError as exc:
        raise ImageGenerationError(str(exc)) from exc

    return image, DEFAULT_HF_IMAGE_MODEL


def generate_image(
    prompt: str,
    style_name: str,
    width: int = 1024,
    height: int = 1024,
    seed: int | None = None,
    provider: str | None = None,
    steps: int = DEFAULT_CLOUDFLARE_STEPS,
) -> GenerationResult:
    """Generate an original image from a detailed prompt using Cloudflare Workers AI.

    Args:
        prompt: Detailed text prompt describing the artwork to render.
        style_name: Selected visual style name for metadata tracking.
        width: Requested canvas width in pixels (passed to Hugging Face if selected).
        height: Requested canvas height in pixels (passed to Hugging Face if selected).
        seed: Optional integer seed for reproducible generations.
        provider: Optional explicit provider name from
            ``ProviderStatus.available_image_providers``.
        steps: Diffusion steps for Cloudflare FLUX.1-schnell (1–8, default 4).

    Returns:
        A :class:`GenerationResult` containing the Pillow image and metadata.

    Raises:
        ImageGenerationError: If credentials are missing, prompt is empty, or the API fails.
    """
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        raise ImageGenerationError(
            "Please provide a prompt (or enhance your idea first) before generating."
        )

    resolved_seed = int(seed) if seed is not None else random.randint(1, 9_999_999)
    status = get_provider_status()
    chosen = provider or status.available_image_providers[0]

    started = time.perf_counter()

    if chosen.startswith("Hugging Face"):
        if not status.hf_token:
            raise ImageGenerationError(
                "HF_TOKEN is not configured. Add HF_TOKEN or switch to Cloudflare Workers AI."
            )
        image, model_used = _generate_with_huggingface(
            clean_prompt, width, height, resolved_seed, status.hf_token
        )
    else:
        chosen = "Cloudflare Workers AI (FLUX.1-schnell)"
        if not status.cloudflare_configured:
            missing = []
            if not status.cloudflare_account_id:
                missing.append("CLOUDFLARE_ACCOUNT_ID")
            if not status.cloudflare_api_token:
                missing.append("CLOUDFLARE_API_TOKEN")
            raise ImageGenerationError(
                f"Missing Cloudflare credentials: {', '.join(missing)}. "
                "Add them to `.env` or `.streamlit/secrets.toml` to generate images "
                "with Cloudflare Workers AI (FLUX.1-schnell)."
            )
        image, model_used = _generate_with_cloudflare(
            prompt=clean_prompt,
            seed=resolved_seed,
            account_id=status.cloudflare_account_id,  # type: ignore[arg-type]
            api_token=status.cloudflare_api_token,  # type: ignore[arg-type]
            steps=steps,
        )

    elapsed = time.perf_counter() - started
    return GenerationResult(
        image=image,
        prompt_used=clean_prompt,
        style_name=style_name,
        width=image.width,
        height=image.height,
        seed=resolved_seed,
        provider_used=chosen,
        model_used=model_used,
        elapsed_seconds=round(elapsed, 2),
    )
