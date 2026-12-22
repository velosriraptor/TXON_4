"""Unit tests for LUMORA AI core modules (Gemini-only architecture)."""

from __future__ import annotations

import base64
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from PIL import Image
import pytest

from config import ProviderStatus, resolve_gemini_aspect_ratio
from modules.image_generator import (
    ImageGenerationError,
    generate_image,
    parse_gemini_error,
)
from modules.image_processor import (
    ImageProcessingError,
    build_download_filename,
    get_image_metadata,
    image_to_bytes,
    image_to_data_uri,
    load_asset_data_uri,
    load_image_from_bytes,
    make_thumbnail,
)
from modules.prompt_enhancer import (
    PromptEnhancementError,
    _clean_prompt_text,
    enhance_prompt,
)
from modules.styles import STYLE_NAMES, VISUAL_STYLES, get_style


def _make_sample_bytes(mode: str = "RGB", fmt: str = "PNG", size: tuple[int, int] = (256, 192)) -> bytes:
    """Create a real in-memory test image for Pillow conversion tests."""
    color = (120, 170, 220, 180) if mode == "RGBA" else (120, 170, 220)
    img = Image.new(mode, size, color=color)
    buf = BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _fake_status(gemini_key: str | None = "test-gemini-key") -> ProviderStatus:
    return ProviderStatus(gemini_key=gemini_key)


def _fake_gemini_image_response(raw_bytes: bytes, mime_type: str = "image/png") -> SimpleNamespace:
    part = SimpleNamespace(
        inline_data=SimpleNamespace(mime_type=mime_type, data=raw_bytes),
        text=None,
    )
    return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[part]))])


def test_all_required_styles_present() -> None:
    expected = {
        "Photorealistic",
        "Digital Art",
        "Anime",
        "Cinematic",
        "Minimalist",
        "3D Illustration",
        "Fantasy",
        "Watercolour",
    }
    assert set(STYLE_NAMES) == expected
    assert len(VISUAL_STYLES) == 8
    assert get_style("Unknown Style").name == VISUAL_STYLES[0].name


def test_load_and_convert_rgb_png_and_jpeg() -> None:
    raw = _make_sample_bytes("RGB", "PNG", (320, 240))
    img = load_image_from_bytes(raw)
    assert img.size == (320, 240)
    assert img.mode == "RGB"

    png_bytes, png_mime, png_ext = image_to_bytes(img, fmt="PNG")
    assert png_mime == "image/png"
    assert png_ext == "png"
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"

    jpg_bytes, jpg_mime, jpg_ext = image_to_bytes(img, fmt="JPEG", jpeg_quality=90)
    assert jpg_mime == "image/jpeg"
    assert jpg_ext == "jpg"
    assert jpg_bytes[:3] == b"\xff\xd8\xff"


def test_rgba_to_jpeg_conversion_succeeds() -> None:
    raw = _make_sample_bytes("RGBA", "PNG", (128, 128))
    img = load_image_from_bytes(raw)
    jpg_bytes, mime, ext = image_to_bytes(img, fmt="JPG", jpeg_quality=85)
    assert mime == "image/jpeg"
    assert ext == "jpg"
    decoded = Image.open(BytesIO(jpg_bytes))
    assert decoded.mode == "RGB"
    assert decoded.size == (128, 128)


def test_invalid_image_bytes_raises_processing_error() -> None:
    with pytest.raises(ImageProcessingError):
        load_image_from_bytes(b"not an image")
    with pytest.raises(ImageProcessingError):
        load_image_from_bytes(b"")


def test_thumbnail_and_metadata_and_filename() -> None:
    raw = _make_sample_bytes("RGB", "PNG", (1024, 512))
    img = load_image_from_bytes(raw)
    thumb = make_thumbnail(img, (256, 256))
    assert thumb.width <= 256 and thumb.height <= 256
    assert thumb.width > thumb.height

    meta = get_image_metadata(img)
    assert meta["dimensions"] == "1024 × 512"
    assert meta["width"] == 1024
    assert meta["height"] == 512

    filename = build_download_filename("Digital Art", "Glass Greenhouse @ Sunset!", "jpg")
    assert filename.startswith("lumora_ai_digital_art_glass_greenhouse")
    assert filename.endswith(".jpg")
    assert " " not in filename and "@" not in filename


def test_prompt_cleaner_and_empty_validation() -> None:
    assert _clean_prompt_text('Enhanced Prompt: "Golden valley at dusk."') == "Golden valley at dusk."
    assert _clean_prompt_text("```text\nSoft mist over pines\n```") == "Soft mist over pines"

    with pytest.raises(PromptEnhancementError):
        enhance_prompt("   ", "Photorealistic")

    with pytest.raises(ImageGenerationError):
        generate_image("", "Anime")


def test_data_uri_and_bundled_assets() -> None:
    raw = _make_sample_bytes("RGB", "PNG", (256, 256))
    img = load_image_from_bytes(raw)
    uri = image_to_data_uri(img, max_size=(128, 128))
    assert uri.startswith("data:image/jpeg;base64,")

    hero_uri = load_asset_data_uri("assets/alpine_hero.png", max_size=(320, 180))
    assert hero_uri is not None and hero_uri.startswith("data:image/jpeg;base64,")
    for style in VISUAL_STYLES:
        thumb_uri = load_asset_data_uri(style.thumbnail_path, max_size=(120, 120))
        assert thumb_uri is not None, f"Missing thumbnail for {style.name}"


def test_aspect_ratio_mapping_for_gemini() -> None:
    assert resolve_gemini_aspect_ratio(1024, 1024) == "1:1"
    assert resolve_gemini_aspect_ratio(1280, 720) == "16:9"
    assert resolve_gemini_aspect_ratio(896, 1120) == "4:5"
    assert resolve_gemini_aspect_ratio(1152, 768) == "3:2"
    assert resolve_gemini_aspect_ratio(512, 512) == "1:1"


def test_missing_gemini_key_raises_clean_errors() -> None:
    with patch("modules.prompt_enhancer.get_provider_status", return_value=_fake_status(None)):
        with pytest.raises(PromptEnhancementError, match="GEMINI_API_KEY"):
            enhance_prompt("misty alpine lake", "Minimalist")

    with patch("modules.image_generator.get_provider_status", return_value=_fake_status(None)):
        with pytest.raises(ImageGenerationError, match="GEMINI_API_KEY"):
            generate_image("misty alpine lake", "Minimalist")


def test_gemini_prompt_enhancer_success_and_quota_error() -> None:
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        text='"Sunlit glass conservatory floating over pale alpine clouds at dawn."'
    )

    with patch("modules.prompt_enhancer.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            result = enhance_prompt("floating conservatory", "Fantasy")

    assert result.provider_used == "Google Gemini"
    assert result.model_used == "gemini-3.5-flash-lite"
    assert result.enhanced_prompt == "Sunlit glass conservatory floating over pale alpine clouds at dawn."

    mock_client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED quota")
    with patch("modules.prompt_enhancer.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            with pytest.raises(PromptEnhancementError, match="quota|usage limit"):
                enhance_prompt("floating conservatory", "Fantasy")


def test_gemini_image_generation_decodes_with_pillow_and_exports() -> None:
    sample_png = _make_sample_bytes("RGB", "PNG", (640, 640))
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = _fake_gemini_image_response(sample_png, "image/png")

    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            res = generate_image("snowy alpine ridge", "Cinematic", width=512, height=512, seed=42)

    assert res.provider_used == "Google Gemini"
    assert res.model_used == "gemini-3.1-flash-image"
    assert res.width == 512 and res.height == 512
    png_bytes, _, _ = image_to_bytes(res.image, fmt="PNG")
    jpg_bytes, _, _ = image_to_bytes(res.image, fmt="JPEG", jpeg_quality=92)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert jpg_bytes[:3] == b"\xff\xd8\xff"


def test_gemini_image_base64_and_404_fallback_and_quota_error() -> None:
    sample_jpg = _make_sample_bytes("RGB", "JPEG", (1024, 1024))
    b64_str = base64.b64encode(sample_jpg).decode("ascii")
    b64_resp = _fake_gemini_image_response(b64_str, "image/jpeg")  # type: ignore[arg-type]

    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = [
        RuntimeError("404 NOT_FOUND model unavailable"),
        b64_resp,
    ]

    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            res = generate_image("glacier valley", "Photorealistic", width=1024, height=1024)

    assert res.model_used == "gemini-3.1-flash-lite-image"
    assert res.width == 1024 and res.height == 1024

    mock_client.models.generate_content.side_effect = RuntimeError("429 RESOURCE_EXHAUSTED")
    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            with pytest.raises(ImageGenerationError, match="quota|usage limit"):
                generate_image("glacier valley", "Photorealistic")


def test_gemini_image_missing_payload_raises_clean_error() -> None:
    empty_resp = SimpleNamespace(
        candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=None, text="Unable to render.")]))]
    )
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = empty_resp

    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            with pytest.raises(ImageGenerationError, match="did not return an image"):
                generate_image("test prompt", "Anime")


class _FakeClientError(Exception):
    def __init__(self, code: int, status: str, message: str, details: dict) -> None:
        super().__init__(message)
        self.code = code
        self.status = status
        self.message = message
        self.details = details


def test_parse_gemini_zero_quota_error_disables_retry() -> None:
    msg = (
        "You exceeded your current quota.\n"
        "* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 0, model: gemini-3.1-flash-image\n"
        "* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_input_token_count, limit: 0, model: gemini-3.1-flash-image\n"
        "Please retry in 18h16m4s."
    )
    exc = _FakeClientError(
        429,
        "RESOURCE_EXHAUSTED",
        msg,
        {
            "error": {
                "code": 429,
                "status": "RESOURCE_EXHAUSTED",
                "message": msg,
                "details": [
                    {
                        "@type": "type.googleapis.com/google.rpc.QuotaFailure",
                        "violations": [
                            {
                                "quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_requests",
                                "quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier",
                                "description": "Generate content requests per day limit exceeded on Free Tier.",
                                "quotaDimensions": {"model": "gemini-3.1-flash-image"},
                            },
                            {
                                "quotaMetric": "generativelanguage.googleapis.com/generate_content_free_tier_input_token_count",
                                "quotaId": "GenerateContentInputTokensPerModelPerMinute-FreeTier",
                                "description": "Generate content input tokens per minute limit exceeded on Free Tier.",
                                "quotaDimensions": {"model": "gemini-3.1-flash-image"},
                            },
                        ],
                    },
                    {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "65764s"},
                ],
            }
        },
    )
    info = parse_gemini_error(exc, "gemini-3.1-flash-image")
    assert info.category == "zero_quota"
    assert info.should_auto_retry is False
    assert info.retry_seconds == 65764
    assert info.retry_display == "18h 16m 4s"
    assert len(info.violations) == 2
    assert all(v.limit == 0 for v in info.violations)

    # Confirm generate_image does NOT cycle fallback models or retry on zero quota.
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = exc
    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            with pytest.raises(ImageGenerationError) as caught:
                generate_image("alpine dawn", "Minimalist")
    assert mock_client.models.generate_content.call_count == 1
    assert caught.value.info is not None
    assert caught.value.info.category == "zero_quota"


def test_parse_gemini_rate_daily_and_billing_distinction() -> None:
    rpm_exc = _FakeClientError(
        429,
        "RESOURCE_EXHAUSTED",
        "* Quota exceeded for metric: generate_content_free_tier_requests, limit: 10\nPlease retry in 42s.",
        {
            "error": {
                "code": 429,
                "status": "RESOURCE_EXHAUSTED",
                "message": "Rate limit exceeded",
                "details": [
                    {
                        "@type": "type.googleapis.com/google.rpc.QuotaFailure",
                        "violations": [
                            {
                                "quotaMetric": "generate_content_free_tier_requests",
                                "quotaId": "GenerateRequestsPerMinutePerProjectPerModel-FreeTier",
                                "description": "Requests per minute limit exceeded.",
                            }
                        ],
                    },
                    {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "42s"},
                ],
            }
        },
    )
    rpm_info = parse_gemini_error(rpm_exc, "gemini-3.1-flash-image")
    assert rpm_info.category == "rate_limit"
    assert rpm_info.retry_seconds == 42
    assert rpm_info.retry_display == "42s"
    assert rpm_info.should_auto_retry is True

    daily_exc = _FakeClientError(
        429,
        "RESOURCE_EXHAUSTED",
        "* Quota exceeded for metric: generate_content_requests, limit: 50\nPlease retry in 10h0m0s.",
        {
            "error": {
                "code": 429,
                "status": "RESOURCE_EXHAUSTED",
                "message": "Daily limit exceeded",
                "details": [
                    {
                        "@type": "type.googleapis.com/google.rpc.QuotaFailure",
                        "violations": [
                            {
                                "quotaMetric": "generate_content_requests",
                                "quotaId": "GenerateRequestsPerDayPerProjectPerModel",
                                "description": "Requests per day limit exceeded.",
                            }
                        ],
                    },
                    {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": "36000s"},
                ],
            }
        },
    )
    daily_info = parse_gemini_error(daily_exc, "gemini-3.1-flash-image")
    assert daily_info.category == "daily_limit"
    assert daily_info.should_auto_retry is False

    billing_exc = _FakeClientError(
        429,
        "RESOURCE_EXHAUSTED",
        "Quota exceeded because billing is not enabled on this project.",
        {},
    )
    billing_info = parse_gemini_error(billing_exc, "gemini-3.1-flash-image")
    assert billing_info.category == "billing"
    assert billing_info.should_auto_retry is False
