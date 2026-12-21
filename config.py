"""Configuration and secure secret management for LUMORA AI.

Reads API credentials from Streamlit Cloud secrets (``st.secrets``) first,
then falls back to environment variables loaded from ``.env`` via python-dotenv.
No API keys or tokens are hardcoded.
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

# Network timeout defaults (in seconds).
TEXT_API_TIMEOUT = 35
IMAGE_API_TIMEOUT = 90
IMAGE_MAX_RETRIES = 2

# Default LLM prompt-enhancement endpoints (kept intact).
POLLINATIONS_TEXT_URL = "https://text.pollinations.ai/openai"
POLLINATIONS_TEXT_GET_URL = "https://text.pollinations.ai"
POLLINATIONS_GATEWAY_CHAT_URL = "https://gen.pollinations.ai/v1/chat/completions"

# Cloudflare Workers AI text-to-image endpoint.
CLOUDFLARE_API_BASE_URL = "https://api.cloudflare.com/client/v4/accounts"

# Optional third-party API endpoints.
OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"
HUGGINGFACE_ROUTER_URL = "https://router.huggingface.co/hf-inference/models"

# Default model selections.
DEFAULT_POLLINATIONS_TEXT_MODEL = "openai"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
DEFAULT_CLOUDFLARE_IMAGE_MODEL = "@cf/black-forest-labs/flux-1-schnell"
DEFAULT_CLOUDFLARE_STEPS = 4
DEFAULT_HF_IMAGE_MODEL = "black-forest-labs/FLUX.1-schnell"

# Aspect ratio presets mapped to image dimensions (multiples of 16).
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
    """Resolved availability of LLM and image-generation providers."""

    gemini_key: str | None
    openai_key: str | None
    groq_key: str | None
    pollinations_key: str | None
    cloudflare_account_id: str | None
    cloudflare_api_token: str | None
    hf_token: str | None

    @property
    def cloudflare_configured(self) -> bool:
        """Return True when both Cloudflare account ID and API token are set."""
        return bool(self.cloudflare_account_id and self.cloudflare_api_token)

    @property
    def available_llm_providers(self) -> list[str]:
        """List LLM providers ready to use, ordered by preference."""
        providers: list[str] = ["Pollinations AI (Free)"]
        if self.gemini_key:
            providers.insert(0, "Google Gemini")
        if self.openai_key:
            providers.append("OpenAI")
        if self.groq_key:
            providers.append("Groq")
        return providers

    @property
    def available_image_providers(self) -> list[str]:
        """List text-to-image providers (Cloudflare Workers AI primary, no Pollinations)."""
        providers: list[str] = ["Cloudflare Workers AI (FLUX.1-schnell)"]
        if self.hf_token:
            providers.append("Hugging Face (FLUX.1-schnell)")
        return providers


def get_provider_status() -> ProviderStatus:
    """Inspect configured secrets/env vars without exposing secret values."""
    return ProviderStatus(
        gemini_key=get_secret("GEMINI_API_KEY") or get_secret("GOOGLE_API_KEY"),
        openai_key=get_secret("OPENAI_API_KEY"),
        groq_key=get_secret("GROQ_API_KEY"),
        pollinations_key=get_secret("POLLINATIONS_API_KEY"),
        cloudflare_account_id=get_secret("CLOUDFLARE_ACCOUNT_ID"),
        cloudflare_api_token=get_secret("CLOUDFLARE_API_TOKEN"),
        hf_token=get_secret("HF_TOKEN") or get_secret("HUGGINGFACE_API_KEY"),
    )
