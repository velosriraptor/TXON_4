"""Gemini-powered prompt enhancement module for LUMORA AI.

Transforms brief user ideas into rich, descriptive, style-aligned prompts
using Google's official ``google-genai`` SDK and ``GEMINI_API_KEY``.
"""

from __future__ import annotations

from dataclasses import dataclass
import time

from config import (
    DEFAULT_GEMINI_TEXT_MODEL,
    GEMINI_TEXT_FALLBACK_MODELS,
    get_provider_status,
)
from modules.styles import get_style

__all__ = ["EnhancementResult", "PromptEnhancementError", "enhance_prompt"]


class PromptEnhancementError(Exception):
    """Raised when Gemini fails to enhance a prompt."""


@dataclass(frozen=True)
class EnhancementResult:
    """Structured output returned by :func:`enhance_prompt`."""

    enhanced_prompt: str
    original_idea: str
    style_name: str
    provider_used: str
    model_used: str
    elapsed_seconds: float


def _build_system_prompt(style_name: str) -> str:
    """Create the system instruction guiding Gemini as a visual director."""
    style = get_style(style_name)
    return (
        "You are an elite creative director and prompt engineer for a high-end "
        "AI image-generation studio. Transform the user's short idea into ONE "
        "vivid, richly detailed image-generation prompt.\n\n"
        f"Target visual style: {style.name}\n"
        f"Style qualities to weave in naturally: {style.prompt_directive}\n\n"
        "Guidelines:\n"
        "- Preserve every core subject, action, and setting requested by the user.\n"
        "- Expand with concrete details: subject appearance, environment, foreground/background "
        "depth, lighting direction and quality, color palette, lens/framing or artistic medium, "
        "textures, and atmospheric mood.\n"
        "- Write 60 to 105 words in natural, evocative descriptive phrases.\n"
        "- Output ONLY the final enhanced prompt. Do NOT include labels, headings, quotes, "
        "bullet points, markdown formatting, or explanations."
    )


def _clean_prompt_text(text: str) -> str:
    """Strip stray quotes, markdown wrappers, or common LLM prefixes."""
    cleaned = (text or "").strip()
    if not cleaned:
        return ""

    if cleaned.startswith("```") and cleaned.endswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.lower().startswith("text"):
            cleaned = cleaned[4:].strip()

    for prefix in ("Enhanced Prompt:", "Prompt:", "Final Prompt:"):
        if cleaned.lower().startswith(prefix.lower()):
            cleaned = cleaned[len(prefix) :].strip()

    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
        cleaned = cleaned[1:-1].strip()

    return " ".join(cleaned.split())


def _format_gemini_error(exc: Exception) -> str:
    """Convert raw Gemini SDK exceptions into clear, actionable user messages."""
    err_str = str(exc)
    upper = err_str.upper()

    if "429" in err_str or "RESOURCE_EXHAUSTED" in upper or "QUOTA" in upper:
        return (
            "Google Gemini usage limit or quota reached (HTTP 429). "
            "Please wait a moment and try again, or check your Google AI Studio "
            "plan and billing details."
        )
    if "401" in err_str or "403" in err_str or "PERMISSION_DENIED" in upper or "API_KEY_INVALID" in upper:
        return (
            "Google Gemini rejected your API key or permissions (HTTP 401/403). "
            "Verify `GEMINI_API_KEY` in `.env` or `.streamlit/secrets.toml`."
        )
    if "503" in err_str or "UNAVAILABLE" in upper:
        return (
            "Google Gemini is temporarily busy (HTTP 503). Please retry in a few seconds."
        )
    return f"Google Gemini API error: {err_str[:280]}"


def enhance_prompt(
    idea: str,
    style_name: str,
    provider: str | None = None,
) -> EnhancementResult:
    """Enhance a user's short idea into a detailed image-generation prompt via Gemini.

    Args:
        idea: Short concept entered by the user.
        style_name: One of the curated visual styles in ``modules.styles``.
        provider: Optional display label (always uses Google Gemini).

    Returns:
        An :class:`EnhancementResult` containing the enhanced prompt and metadata.

    Raises:
        PromptEnhancementError: If the idea is empty, key is missing, or Gemini fails.
    """
    clean_idea = (idea or "").strip()
    if not clean_idea:
        raise PromptEnhancementError("Please enter a short image idea first.")

    status = get_provider_status()
    if not status.gemini_key:
        raise PromptEnhancementError(
            "GEMINI_API_KEY is not configured. Add it to `.env` or "
            "`.streamlit/secrets.toml` to use AI prompt enhancement."
        )

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise PromptEnhancementError(
            "The `google-genai` package is not installed. Run: python -m pip install google-genai"
        ) from exc

    system_prompt = _build_system_prompt(style_name)
    user_message = f"User idea: {clean_idea}\nVisual style: {style_name}"
    candidate_models = GEMINI_TEXT_FALLBACK_MODELS or (DEFAULT_GEMINI_TEXT_MODEL,)

    started = time.perf_counter()
    last_exc: Exception | None = None

    try:
        client = genai.Client(api_key=status.gemini_key)
        for model_name in candidate_models:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_message,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.75,
                        max_output_tokens=260,
                    ),
                )
                cleaned = _clean_prompt_text(response.text or "")
                if cleaned:
                    elapsed = time.perf_counter() - started
                    return EnhancementResult(
                        enhanced_prompt=cleaned,
                        original_idea=clean_idea,
                        style_name=style_name,
                        provider_used="Google Gemini",
                        model_used=model_name,
                        elapsed_seconds=round(elapsed, 2),
                    )
            except Exception as exc:
                last_exc = exc
                err_str = str(exc)
                if "404" in err_str or "NOT_FOUND" in err_str.upper():
                    continue
                raise PromptEnhancementError(_format_gemini_error(exc)) from exc
    except PromptEnhancementError:
        raise
    except Exception as exc:
        raise PromptEnhancementError(_format_gemini_error(exc)) from exc

    if last_exc is not None:
        raise PromptEnhancementError(_format_gemini_error(last_exc)) from last_exc
    raise PromptEnhancementError("Google Gemini returned an empty prompt. Please retry.")
