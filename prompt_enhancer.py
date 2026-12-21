"""LLM-powered prompt enhancement module for ARTISTRY AI.

Transforms brief user ideas into rich, descriptive, style-aligned prompts
ready for text-to-image models. Defaults to the free Pollinations AI text
endpoint (no API key required) and optionally supports Google Gemini,
OpenAI, and Groq when API keys are configured.
"""

from __future__ import annotations

from dataclasses import dataclass
import time
from urllib.parse import quote
import requests

from config import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROQ_MODEL,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_POLLINATIONS_TEXT_MODEL,
    GROQ_CHAT_URL,
    OPENAI_CHAT_URL,
    POLLINATIONS_GATEWAY_CHAT_URL,
    POLLINATIONS_TEXT_GET_URL,
    POLLINATIONS_TEXT_URL,
    TEXT_API_TIMEOUT,
    get_provider_status,
)
from modules.styles import get_style


class PromptEnhancementError(Exception):
    """Raised when an LLM provider fails to enhance a prompt."""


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
    """Create the system instruction guiding the LLM as a visual director."""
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

    # Remove surrounding markdown code fences if present.
    if cleaned.startswith("```") and cleaned.endswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.lower().startswith("text"):
            cleaned = cleaned[4:].strip()

    # Remove common introductory labels.
    for prefix in ("Enhanced Prompt:", "Prompt:", "Final Prompt:"):
        if cleaned.lower().startswith(prefix.lower()):
            cleaned = cleaned[len(prefix) :].strip()

    # Remove balanced outer quotes.
    if len(cleaned) >= 2 and cleaned[0] == cleaned[-1] and cleaned[0] in ('"', "'"):
        cleaned = cleaned[1:-1].strip()

    return " ".join(cleaned.split())


def _call_openai_compatible(
    url: str,
    model: str | None,
    system_prompt: str,
    user_message: str,
    api_key: str | None = None,
    timeout: int = TEXT_API_TIMEOUT,
) -> str:
    """Send a chat completion request to any OpenAI-compatible HTTP endpoint."""
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload: dict[str, object] = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": 0.75,
        "max_tokens": 260,
    }
    if model:
        payload["model"] = model

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=timeout)
    except requests.Timeout as exc:
        raise PromptEnhancementError(
            "The prompt enhancer timed out. Please try again in a moment."
        ) from exc
    except requests.RequestException as exc:
        raise PromptEnhancementError(
            f"Network error while contacting the LLM service: {exc}"
        ) from exc

    if response.status_code == 429:
        raise PromptEnhancementError(
            "Rate limit reached on the prompt enhancer (HTTP 429). "
            "Please wait a few seconds and retry."
        )
    if response.status_code == 402:
        raise PromptEnhancementError(
            "This LLM endpoint requires an API key (HTTP 402). "
            "Add GEMINI_API_KEY, OPENAI_API_KEY, or POLLINATIONS_API_KEY to continue."
        )
    if response.status_code in (500, 502, 503, 504):
        raise PromptEnhancementError(
            f"The LLM service is temporarily busy (HTTP {response.status_code}). "
            "Please wait a moment and try again, or configure a free GEMINI_API_KEY."
        )
    if response.status_code >= 400:
        detail = response.text[:240].strip()
        raise PromptEnhancementError(
            f"LLM API returned HTTP {response.status_code}. {detail}"
        )

    try:
        data = response.json()
        content = data["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise PromptEnhancementError(
            "Received an unexpected response format from the LLM API."
        ) from exc

    cleaned = _clean_prompt_text(str(content))
    if not cleaned:
        raise PromptEnhancementError("The LLM returned an empty prompt. Please retry.")
    return cleaned


def _enhance_with_pollinations(
    idea: str,
    style_name: str,
    api_key: str | None = None,
) -> tuple[str, str]:
    """Enhance prompt using Pollinations AI (free public or authenticated gateway)."""
    system_prompt = _build_system_prompt(style_name)
    user_message = f"User idea: {idea}\nVisual style: {style_name}"

    if api_key:
        try:
            prompt = _call_openai_compatible(
                url=POLLINATIONS_GATEWAY_CHAT_URL,
                model=DEFAULT_POLLINATIONS_TEXT_MODEL,
                system_prompt=system_prompt,
                user_message=user_message,
                api_key=api_key,
            )
            return prompt, f"gateway/{DEFAULT_POLLINATIONS_TEXT_MODEL}"
        except PromptEnhancementError:
            # Fall back to public endpoint if the gateway key or route fails.
            pass

    candidate_models: list[str | None] = [
        DEFAULT_POLLINATIONS_TEXT_MODEL,
        "gpt-oss",
        "ovh-reasoning",
        None,
    ]
    last_error: PromptEnhancementError | None = None
    for idx, candidate in enumerate(candidate_models):
        try:
            prompt = _call_openai_compatible(
                url=POLLINATIONS_TEXT_URL,
                model=candidate,
                system_prompt=system_prompt,
                user_message=user_message,
            )
            return prompt, candidate or "pollinations-default"
        except PromptEnhancementError as exc:
            last_error = exc
            err_text = str(exc)
            if idx < len(candidate_models) - 1 and (
                "HTTP 503" in err_text
                or "HTTP 429" in err_text
                or "Invalid model or alias" in err_text
            ):
                time.sleep(1.5 if "Invalid model" in err_text else 2.5)
                continue
            break

    # Compact GET fallback for resilience against transient POST issues.
    short_prompt = (
        f"Expand this into one 70-word {style_name} image prompt only, no quotes: {idea}"
    )
    fallback_url = f"{POLLINATIONS_TEXT_GET_URL}/{quote(short_prompt, safe='')}"
    try:
        resp = requests.get(fallback_url, timeout=TEXT_API_TIMEOUT)
        if resp.status_code == 200:
            cleaned = _clean_prompt_text(resp.text)
            if cleaned:
                return cleaned, "pollinations-text-get"
    except requests.RequestException:
        pass

    if last_error is not None:
        raise last_error
    raise PromptEnhancementError(
        "Pollinations AI text service is temporarily unavailable. "
        "Please wait a few seconds and retry, or add a GEMINI_API_KEY."
    )


def _enhance_with_gemini(idea: str, style_name: str, api_key: str) -> tuple[str, str]:
    """Enhance prompt using Google's official google-genai SDK."""
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise PromptEnhancementError(
            "google-genai package is not installed. Run: pip install google-genai"
        ) from exc

    system_prompt = _build_system_prompt(style_name)
    user_message = f"User idea: {idea}\nVisual style: {style_name}"

    candidate_models = [DEFAULT_GEMINI_MODEL, "gemini-3.1-flash-lite"]
    last_exc: Exception | None = None

    try:
        client = genai.Client(api_key=api_key)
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
                    return cleaned, model_name
            except Exception as exc:
                last_exc = exc
                err_str = str(exc)
                if "404" in err_str or "NOT_FOUND" in err_str or "503" in err_str:
                    continue
                raise PromptEnhancementError(f"Gemini API error: {exc}") from exc

        if last_exc is not None:
            raise PromptEnhancementError(f"Gemini API error: {last_exc}") from last_exc
        raise PromptEnhancementError("Gemini returned an empty prompt.")
    except PromptEnhancementError:
        raise
    except Exception as exc:
        raise PromptEnhancementError(f"Gemini API error: {exc}") from exc


def enhance_prompt(
    idea: str,
    style_name: str,
    provider: str | None = None,
) -> EnhancementResult:
    """Enhance a user's short idea into a detailed image-generation prompt.

    Args:
        idea: Short concept entered by the user.
        style_name: One of the curated visual styles in ``modules.styles``.
        provider: Optional explicit provider name from
            ``ProviderStatus.available_llm_providers``.

    Returns:
        An :class:`EnhancementResult` containing the enhanced prompt and metadata.

    Raises:
        PromptEnhancementError: If the idea is empty or the selected API fails.
    """
    clean_idea = (idea or "").strip()
    if not clean_idea:
        raise PromptEnhancementError("Please enter a short image idea first.")

    status = get_provider_status()
    chosen = provider or status.available_llm_providers[0]
    started = time.perf_counter()

    if chosen == "Google Gemini":
        if not status.gemini_key:
            raise PromptEnhancementError("GEMINI_API_KEY is not configured.")
        text, model = _enhance_with_gemini(clean_idea, style_name, status.gemini_key)
    elif chosen == "OpenAI":
        if not status.openai_key:
            raise PromptEnhancementError("OPENAI_API_KEY is not configured.")
        text = _call_openai_compatible(
            url=OPENAI_CHAT_URL,
            model=DEFAULT_OPENAI_MODEL,
            system_prompt=_build_system_prompt(style_name),
            user_message=f"User idea: {clean_idea}\nVisual style: {style_name}",
            api_key=status.openai_key,
        )
        model = DEFAULT_OPENAI_MODEL
    elif chosen == "Groq":
        if not status.groq_key:
            raise PromptEnhancementError("GROQ_API_KEY is not configured.")
        text = _call_openai_compatible(
            url=GROQ_CHAT_URL,
            model=DEFAULT_GROQ_MODEL,
            system_prompt=_build_system_prompt(style_name),
            user_message=f"User idea: {clean_idea}\nVisual style: {style_name}",
            api_key=status.groq_key,
        )
        model = DEFAULT_GROQ_MODEL
    else:
        text, model = _enhance_with_pollinations(
            clean_idea, style_name, api_key=status.pollinations_key
        )
        chosen = "Pollinations AI (Free)"

    elapsed = time.perf_counter() - started
    return EnhancementResult(
        enhanced_prompt=text,
        original_idea=clean_idea,
        style_name=style_name,
        provider_used=chosen,
        model_used=model,
        elapsed_seconds=round(elapsed, 2),
    )
