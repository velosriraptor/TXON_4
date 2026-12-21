"""Unit tests for ARTISTRY AI core modules."""

from __future__ import annotations

import base64
from io import BytesIO
from unittest.mock import MagicMock, patch
from PIL import Image
import pytest

from config import ProviderStatus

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
from modules.image_generator import ImageGenerationError, generate_image
from modules.prompt_enhancer import (
    PromptEnhancementError,
    _clean_prompt_text,
    enhance_prompt,
)
from modules.styles import STYLE_NAMES, VISUAL_STYLES, get_style


def _make_sample_bytes(mode: str = "RGB", fmt: str = "PNG", size: tuple[int, int] = (256, 192)) -> bytes:
    """Create a real in-memory test image for Pillow conversion tests."""
    color = (120, 90, 220, 180) if mode == "RGBA" else (120, 90, 220)
    img = Image.new(mode, size, color=color)
    buf = BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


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


def _fake_provider_status(account_id: str | None = "acct_123", token: str | None = "tok_abc") -> ProviderStatus:
    return ProviderStatus(
        gemini_key=None,
        openai_key=None,
        groq_key=None,
        pollinations_key=None,
        cloudflare_account_id=account_id,
        cloudflare_api_token=token,
        hf_token=None,
    )


def test_cloudflare_missing_credentials_raises_without_pollinations_fallback() -> None:
    with patch("modules.image_generator.get_provider_status", return_value=_fake_provider_status(None, None)):
        with patch("modules.image_generator.requests.get") as mock_get:
            with pytest.raises(ImageGenerationError, match="CLOUDFLARE_ACCOUNT_ID"):
                generate_image("snowy alpine peaks", "Minimalist")
            mock_get.assert_not_called()


def test_cloudflare_flux_base64_json_decodes_with_pillow() -> None:
    sample_png = _make_sample_bytes("RGB", "JPEG", (512, 512))
    b64 = base64.b64encode(sample_png).decode("ascii")

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.headers = {"content-type": "application/json"}
    mock_resp.json.return_value = {"success": True, "errors": [], "result": {"image": b64}}

    with patch("modules.image_generator.get_provider_status", return_value=_fake_provider_status()):
        with patch("modules.image_generator.requests.post", return_value=mock_resp) as mock_post:
            result = generate_image("misty alpine peak", "Cinematic", seed=99, steps=4)

    assert mock_post.called
    called_url = mock_post.call_args.args[0]
    assert "api.cloudflare.com/client/v4/accounts/acct_123/ai/run/@cf/black-forest-labs/flux-1-schnell" in called_url
    assert mock_post.call_args.kwargs["headers"]["Authorization"] == "Bearer tok_abc"
    assert mock_post.call_args.kwargs["json"] == {"prompt": "misty alpine peak", "steps": 4, "seed": 99}
    assert result.width == 512 and result.height == 512
    assert result.provider_used == "Cloudflare Workers AI (FLUX.1-schnell)"
    assert result.model_used == "@cf/black-forest-labs/flux-1-schnell"

    # Confirm PNG & JPEG downloads work on decoded Pillow image.
    png_bytes, _, _ = image_to_bytes(result.image, fmt="PNG")
    jpg_bytes, _, _ = image_to_bytes(result.image, fmt="JPEG", jpeg_quality=90)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert jpg_bytes[:3] == b"\xff\xd8\xff"


def test_cloudflare_quota_and_auth_errors_handled() -> None:
    quota_resp = MagicMock()
    quota_resp.status_code = 429
    quota_resp.headers = {"content-type": "application/json"}
    quota_resp.json.return_value = {
        "success": False,
        "errors": [{"code": 3036, "message": "You have exceeded the daily free allocation of neurons."}],
    }

    with patch("modules.image_generator.get_provider_status", return_value=_fake_provider_status()):
        with patch("modules.image_generator.requests.post", return_value=quota_resp):
            with pytest.raises(ImageGenerationError, match="quota"):
                generate_image("alpine dawn", "Photorealistic")

    auth_resp = MagicMock()
    auth_resp.status_code = 401
    auth_resp.headers = {"content-type": "application/json"}
    auth_resp.json.return_value = {"success": False, "errors": [{"code": 10000, "message": "Authentication error"}]}

    with patch("modules.image_generator.get_provider_status", return_value=_fake_provider_status()):
        with patch("modules.image_generator.requests.post", return_value=auth_resp):
            with pytest.raises(ImageGenerationError, match="401"):
                generate_image("alpine dawn", "Photorealistic")


def test_cloudflare_success_false_payload_raises_error() -> None:
    fail_resp = MagicMock()
    fail_resp.status_code = 200
    fail_resp.headers = {"content-type": "application/json"}
    fail_resp.json.return_value = {
        "success": False,
        "errors": [{"code": 3040, "message": "Capacity temporarily exceeded"}],
    }

    with patch("modules.image_generator.get_provider_status", return_value=_fake_provider_status()):
        with patch("modules.image_generator.requests.post", return_value=fail_resp):
            with pytest.raises(ImageGenerationError, match="Capacity temporarily exceeded"):
                generate_image("alpine dawn", "Fantasy")
