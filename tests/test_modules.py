"""Unit tests for LUMORA AI core modules (Gemini prompt enhancer + Pollinations Free API Classic)."""

from __future__ import annotations

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from PIL import Image
import pytest

from config import ProviderStatus
from modules.image_generator import (
    ImageGenerationError,
    build_pollinations_url,
    generate_image,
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


def test_gemini_prompt_enhancer_success_and_missing_key() -> None:
    with patch("modules.prompt_enhancer.get_provider_status", return_value=_fake_status(None)):
        with pytest.raises(PromptEnhancementError, match="GEMINI_API_KEY"):
            enhance_prompt("misty alpine lake", "Minimalist")

    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = SimpleNamespace(
        text='"Sunlit glass conservatory floating over pale alpine clouds at dawn."'
    )
    with patch("modules.prompt_enhancer.get_provider_status", return_value=_fake_status()):
        with patch("google.genai.Client", return_value=mock_client):
            result = enhance_prompt("floating conservatory", "Fantasy")
    assert result.provider_used == "Google Gemini"
    assert result.model_used == "gemini-3.5-flash-lite"


def test_pollinations_exact_url_pattern() -> None:
    url = build_pollinations_url("A serene alpine lake, morning mist & sun")
    assert url == (
        "https://image.pollinations.ai/prompt/"
        "A%20serene%20alpine%20lake%2C%20morning%20mist%20%26%20sun"
        "?width=768&height=768"
    )


def test_pollinations_validates_content_type_and_pillow_exports() -> None:
    img_bytes = _make_sample_bytes("RGB", "JPEG", (768, 768))
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.headers = {"content-type": "image/jpeg"}
    mock_resp.content = img_bytes

    with patch("modules.image_generator.requests.get", return_value=mock_resp) as mock_get:
        res = generate_image("snowy alpine ridge", "Cinematic")

    called_url = mock_get.call_args.args[0]
    assert called_url == "https://image.pollinations.ai/prompt/snowy%20alpine%20ridge?width=768&height=768"
    assert res.provider_used == "Pollinations Free API"
    assert res.width == 768 and res.height == 768
    png_bytes, _, _ = image_to_bytes(res.image, fmt="PNG")
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"

    # Reject non-image Content-Type.
    bad_resp = MagicMock()
    bad_resp.status_code = 200
    bad_resp.headers = {"content-type": "text/html; charset=utf-8"}
    bad_resp.content = b"<html>not an image</html>"
    with patch("modules.image_generator.requests.get", return_value=bad_resp):
        with pytest.raises(ImageGenerationError, match="non-image"):
            generate_image("snowy alpine ridge", "Cinematic")


def test_pollinations_http_402_handles_gracefully() -> None:
    cooldown_resp = MagicMock()
    cooldown_resp.status_code = 402
    cooldown_resp.headers = {"content-type": "application/json"}
    cooldown_resp.json.return_value = {
        "error": {"message": "Free limit reached: 1 image every 45 seconds per network. Retry after 32s."}
    }
    with patch("modules.image_generator.requests.get", return_value=cooldown_resp):
        with pytest.raises(ImageGenerationError, match="45 seconds") as caught:
            generate_image("misty alpine peak", "Minimalist")

    assert caught.value.info is not None
    assert caught.value.info.http_code == 402
    assert caught.value.info.category == "rate_limit"
    assert caught.value.info.retry_seconds == 32
    assert caught.value.info.should_auto_retry is False
