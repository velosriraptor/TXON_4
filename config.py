"""Configuration and secure secret management for LUMORA AI.

Uses a single credential — ``GEMINI_API_KEY`` — read from Streamlit Cloud
secrets (``st.secrets``) first, then falling back to environment variables
loaded from ``.env`` via ``python-dotenv``. No API keys are hardcoded.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Load local .env file if present (safe no-op when running on Streamlit Cloud).
load_dotenv()


APP_TITLE = "LUMORA AI"
APP_SUBTITLE = "Where imagination meets infinite horizons."
APP_TAGLINE = "Where imagination meets infinite horizons."

# Google Gemini models used exclusively for prompt enhancement and image generation.
DEFAULT_GEMINI_TEXT_MODEL = "gemini-3.5-flash-lite"
GEMINI_TEXT_FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
)

DEFAULT_GEMINI_IMAGE_MODEL = "gemini-3.1-flash-image"
GEMINI_IMAGE_FALLBACK_MODELS: tuple[str, ...] = (
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
    "gemini-2.5-flash-image",
)

# Aspect ratio presets mapped to preview dimensions (multiples of 16).
ASPECT_RATIOS: dict[str, tuple[int, int, str]] = {
    "Square (1:1)": (1024, 1024, "Balanced studio canvas"),
    "Landscape (16:9)": (1280, 720, "Cinematic widescreen"),
    "Portrait (4:5)": (896, 1120, "Editorial vertical"),
    "Classic Photo (3:2)": (1152, 768, "Traditional framing"),
    "Compact Square (512)": (512, 512, "Fast draft preview"),
}

# Mapping from UI aspect-ratio labels to Gemini ImageConfig aspect_ratio strings.
ASPECT_RATIO_API_MAP: dict[str, str] = {
    "Square (1:1)": "1:1",
    "Landscape (16:9)": "16:9",
    "Portrait (4:5)": "4:5",
    "Classic Photo (3:2)": "3:2",
    "Compact Square (512)": "1:1",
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


def resolve_gemini_aspect_ratio(width: int, height: int) -> str:
    """Resolve UI width/height dimensions to a supported Gemini aspect ratio string."""
    for label, (w, h, _) in ASPECT_RATIOS.items():
        if w == width and h == height:
            return ASPECT_RATIO_API_MAP.get(label, "1:1")

    ratio = width / height if height else 1.0
    if ratio >= 1.65:
        return "16:9"
    if ratio >= 1.3:
        return "3:2"
    if ratio <= 0.85:
        return "4:5"
    return "1:1"


@dataclass(frozen=True)
class ProviderStatus:
    """Availability status for Google Gemini credentials."""

    gemini_key: str | None

    @property
    def gemini_configured(self) -> bool:
        """Return True when ``GEMINI_API_KEY`` is configured."""
        return bool(self.gemini_key)

    @property
    def available_llm_providers(self) -> list[str]:
        """Prompt enhancement engine (Google Gemini)."""
        return ["Google Gemini"]

    @property
    def available_image_providers(self) -> list[str]:
        """Image generation engine (native Google Gemini)."""
        return [f"Google Gemini ({DEFAULT_GEMINI_IMAGE_MODEL})"]


def get_provider_status() -> ProviderStatus:
    """Inspect configured ``GEMINI_API_KEY`` without exposing its value."""
    return ProviderStatus(gemini_key=get_secret("GEMINI_API_KEY"))
