"""Configuration and secure secret management for LUMORA AI.

Reads credentials from Streamlit Cloud secrets (``st.secrets``) first, then
falls back to environment variables loaded from ``.env`` via ``python-dotenv``.
No API keys or tokens are hardcoded.

- Prompt Enhancement: Google Gemini (``GEMINI_API_KEY``) via ``google-genai``
- Image Generation: Hugging Face Inference Providers (``HF_TOKEN``) via ``huggingface_hub``
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Load local .env file if present (safe no-op when running on Streamlit Cloud).
load_dotenv(override=False)


APP_TITLE = "LUMORA AI"
APP_SUBTITLE = "Where imagination meets infinite horizons."
APP_TAGLINE = "Where imagination meets infinite horizons."

# Google Gemini models used exclusively for AI prompt enhancement.
DEFAULT_GEMINI_TEXT_MODEL = "gemini-3.5-flash-lite"
GEMINI_TEXT_FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
)

# Hugging Face Inference Providers models used for text-to-image generation.
DEFAULT_HF_IMAGE_MODEL = "black-forest-labs/FLUX.1-schnell"
HF_IMAGE_FALLBACK_MODELS: tuple[str, ...] = (
    "black-forest-labs/FLUX.1-schnell",
    "black-forest-labs/FLUX.1-dev",
    "stabilityai/stable-diffusion-xl-base-1.0",
)
IMAGE_REQUEST_TIMEOUT = 90

# Aspect ratio presets mapped to preview & generation dimensions (multiples of 16).
ASPECT_RATIOS: dict[str, tuple[int, int, str]] = {
    "Square (1:1)": (1024, 1024, "Balanced studio canvas"),
    "Landscape (16:9)": (1280, 720, "Cinematic widescreen"),
    "Portrait (4:5)": (896, 1120, "Editorial vertical"),
    "Classic Photo (3:2)": (1152, 768, "Traditional framing"),
    "Compact Square (512)": (512, 512, "Fast draft preview"),
}

DEFAULT_ASPECT_RATIO = "Square (1:1)"

# Quick-start inspiration ideas for the Idea Canvas.
INSPIRATION_IDEAS: list[str] = [
    "A glass greenhouse floating above misty Alpine clouds at sunrise",
    "Serene wooden tea pavilion overlooking a mirror-still glacier lake",
    "Iridescent paper lanterns drifting past snow-capped twilight peaks",
    "Minimalist alabaster sculpture bathed in soft morning sky light",
]

# Session history cap to keep memory usage reasonable on cloud deployments.
MAX_HISTORY_ITEMS = 24


def get_secret(key: str, default: str | None = None) -> str | None:
    """Safely retrieve a secret from ``st.secrets`` or environment variables.

    Args:
        key: Name of the secret or environment variable.
        default: Value returned when the key is missing or empty.

    Returns:
        The trimmed secret string, or ``default`` if unavailable.
    """
    try:
        import streamlit as st

        if key in st.secrets:
            val = str(st.secrets[key]).strip()
            if val:
                return val
    except Exception:
        # Running outside Streamlit runtime or no secrets.toml exists.
        pass

    env_val = os.getenv(key, "").strip()
    return env_val if env_val else default


@dataclass(frozen=True)
class ProviderStatus:
    """Availability status for prompt-enhancement and image-generation credentials."""

    gemini_key: str | None
    hf_token: str | None

    @property
    def gemini_configured(self) -> bool:
        """Return True when ``GEMINI_API_KEY`` is configured for prompt enhancement."""
        return bool(self.gemini_key)

    @property
    def hf_configured(self) -> bool:
        """Return True when ``HF_TOKEN`` is configured for image generation."""
        return bool(self.hf_token)

    @property
    def available_llm_providers(self) -> list[str]:
        """Prompt enhancement engine (Google Gemini)."""
        return ["Google Gemini"]

    @property
    def available_image_providers(self) -> list[str]:
        """Image generation engine (Hugging Face Inference Providers)."""
        return ["Hugging Face (FLUX.1-schnell)"]


def get_provider_status() -> ProviderStatus:
    """Inspect configured secrets/env vars without exposing their values."""
    return ProviderStatus(
        gemini_key=get_secret("GEMINI_API_KEY"),
        hf_token=get_secret("HF_TOKEN"),
    )
