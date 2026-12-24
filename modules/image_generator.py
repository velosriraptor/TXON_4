"""Pollinations Free API Classic image-generation module for LUMORA AI.

Generates images without requiring any API key, token, billing, or ``.env``
value using the exact pattern:

    https://image.pollinations.ai/prompt/{URL_ENCODED_ENHANCED_PROMPT}?width=768&height=768

Downloads with ``requests``, checks that the HTTP ``Content-Type`` is an image,
validates with Pillow (PIL), and handles HTTP 402 gracefully by informing the
user that the free endpoint permits one image every 45 seconds.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import random
import re
import time
from urllib.parse import quote
import requests
from PIL import Image

from config import (
    IMAGE_REQUEST_TIMEOUT,
    POLLINATIONS_IMAGE_BASE_URL,
    POLLINATIONS_IMAGE_HEIGHT,
    POLLINATIONS_IMAGE_WIDTH,
)
from modules.image_processor import ImageProcessingError, load_image_from_bytes

__all__ = [
    "GenerationResult",
    "ImageGenerationError",
    "QuotaErrorInfo",
    "QuotaViolation",
    "build_pollinations_url",
    "generate_image",
]

POLLINATIONS_SITE_URL = "https://pollinations.ai"
POLLINATIONS_COOLDOWN_SECONDS = 45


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

    category: str  # rate_limit | unavailable | bad_request | unknown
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
    help_url: str = POLLINATIONS_SITE_URL
    usage_url: str = POLLINATIONS_SITE_URL


class ImageGenerationError(Exception):
    """Raised when Pollinations Free API Classic fails to return a valid image."""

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


def build_pollinations_url(prompt: str) -> str:
    """Build the exact Pollinations Free API Classic URL for an enhanced prompt."""
    encoded_prompt = quote(prompt.strip(), safe="")
    return (
        f"{POLLINATIONS_IMAGE_BASE_URL}/{encoded_prompt}"
        f"?width={POLLINATIONS_IMAGE_WIDTH}&height={POLLINATIONS_IMAGE_HEIGHT}"
    )


def _extract_retry_seconds(response: requests.Response, default: int = POLLINATIONS_COOLDOWN_SECONDS) -> int:
    """Parse an explicit retry countdown from Pollinations' JSON body if provided."""
    try:
        data = response.json()
    except ValueError:
        return default

    if isinstance(data, dict):
        err = data.get("error")
        msg = str(err.get("message") if isinstance(err, dict) else (err or data.get("message") or ""))
        match = re.search(r"retry\s+after\s+(\d+)\s*s", msg, re.IGNORECASE)
        if match:
            return max(1, int(match.group(1)))
    return default


def generate_image(
    prompt: str,
    style_name: str,
    width: int = POLLINATIONS_IMAGE_WIDTH,
    height: int = POLLINATIONS_IMAGE_HEIGHT,
    seed: int | None = None,
    provider: str | None = None,
) -> GenerationResult:
    """Generate an original image using Pollinations Free API Classic.

    No API key, token, billing, or ``.env`` value is required.
    """
    clean_prompt = (prompt or "").strip()
    if not clean_prompt:
        raise ImageGenerationError(
            "Please provide a prompt (or enhance your idea first) before generating."
        )

    resolved_seed = int(seed) if seed is not None else random.randint(1, 9_999_999)
    url = build_pollinations_url(clean_prompt)
    started = time.perf_counter()

    try:
        response = requests.get(url, timeout=IMAGE_REQUEST_TIMEOUT)
    except requests.Timeout as exc:
        info = QuotaErrorInfo(
            category="unavailable",
            title="Image Generation Timed Out",
            summary="Pollinations Free API Classic took too long to respond.",
            guidance="Please wait a moment and click Generate Artwork again. Your enhanced prompt is preserved.",
            model="pollinations-classic",
            http_code=408,
            status="TIMEOUT",
        )
        raise ImageGenerationError(info.summary, info=info) from exc
    except requests.RequestException as exc:
        info = QuotaErrorInfo(
            category="unavailable",
            title="Network Error",
            summary=f"Could not reach Pollinations Free API Classic: {exc}",
            guidance="Check your internet connection and try again. Your enhanced prompt is preserved.",
            model="pollinations-classic",
            status="NETWORK_ERROR",
        )
        raise ImageGenerationError(info.summary, info=info) from exc

    if response.status_code == 402:
        wait_secs = _extract_retry_seconds(response, default=POLLINATIONS_COOLDOWN_SECONDS)
        info = QuotaErrorInfo(
            category="rate_limit",
            title="Free Tier Cooldown Active (HTTP 402)",
            summary=(
                "The free Pollinations endpoint permits one image every 45 seconds per network. "
                f"Please wait {wait_secs}s before retrying."
            ),
            guidance=(
                "Your enhanced prompt has been preserved. Wait for the countdown to finish, "
                "then click Generate Artwork again — no API key or billing is required."
            ),
            model="pollinations-classic",
            http_code=402,
            status="FREE_LIMIT",
            retry_seconds=wait_secs,
            retry_display=f"{wait_secs}s",
            should_auto_retry=False,
        )
        raise ImageGenerationError(info.summary, info=info)

    if response.status_code == 429:
        wait_secs = _extract_retry_seconds(response, default=POLLINATIONS_COOLDOWN_SECONDS)
        info = QuotaErrorInfo(
            category="rate_limit",
            title="Rate Limit Reached (HTTP 429)",
            summary=(
                "The free Pollinations endpoint permits one image every 45 seconds per network. "
                f"Please wait {wait_secs}s before retrying."
            ),
            guidance="Your enhanced prompt has been preserved. Wait briefly and try again.",
            model="pollinations-classic",
            http_code=429,
            status="TOO_MANY_REQUESTS",
            retry_seconds=wait_secs,
            retry_display=f"{wait_secs}s",
            should_auto_retry=False,
        )
        raise ImageGenerationError(info.summary, info=info)

    if response.status_code >= 400:
        info = QuotaErrorInfo(
            category="unavailable" if response.status_code >= 500 else "bad_request",
            title="Image Generation Unavailable",
            summary=f"Pollinations Free API Classic returned HTTP {response.status_code}.",
            guidance="Please wait a moment or adjust your prompt and retry. Your enhanced prompt is saved.",
            model="pollinations-classic",
            http_code=response.status_code,
        )
        raise ImageGenerationError(info.summary, info=info)

    content_type = response.headers.get("content-type", "").lower()
    if not content_type.startswith("image/"):
        info = QuotaErrorInfo(
            category="bad_request",
            title="Non-Image Response Received",
            summary=(
                "Pollinations Free API Classic returned a non-image response "
                f"(Content-Type: {content_type or 'unknown'})."
            ),
            guidance="Please wait a moment and try generating again. Your enhanced prompt is preserved.",
            model="pollinations-classic",
            http_code=response.status_code,
        )
        raise ImageGenerationError(info.summary, info=info)

    try:
        image = load_image_from_bytes(response.content)
    except ImageProcessingError as exc:
        raise ImageGenerationError(str(exc)) from exc

    elapsed = time.perf_counter() - started
    return GenerationResult(
        image=image,
        prompt_used=clean_prompt,
        style_name=style_name,
        width=image.width,
        height=image.height,
        seed=resolved_seed,
        provider_used="Pollinations Free API",
        model_used="classic",
        elapsed_seconds=round(elapsed, 2),
    )
