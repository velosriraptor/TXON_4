"""Unit tests for LUMORA AI core modules (Gemini prompt enhancer + HF Inference Providers)."""

from __future__ import annotations

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from PIL import Image
import pytest

from config import ProviderStatus
from modules.image_generator import (
    ImageGenerationError,
    generate_image,
    parse_hf_error,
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


def _fake_status(gemini_key: str | None = "test-gemini-key", hf_token: str | None = "hf_test_token") -> ProviderStatus:
    return ProviderStatus(gemini_key=gemini_key, hf_token=hf_token)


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
    with patch("modules.prompt_enhancer.get_provider_status", return_value=_fake_status(None, "hf_tok")):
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


def test_hf_missing_token_raises_clear_error() -> None:
    with patch("modules.image_generator.get_provider_status", return_value=_fake_status("gem_key", None)):
        with pytest.raises(ImageGenerationError, match="HF_TOKEN") as caught:
            generate_image("snowy alpine ridge", "Cinematic")
    assert caught.value.info is not None
    assert caught.value.info.category == "auth"
    assert caught.value.info.title == "HF_TOKEN Missing"


def test_hf_image_generation_decodes_with_pillow_and_exports_png() -> None:
    sample_img = Image.new("RGB", (640, 640), (140, 185, 225))
    mock_client = MagicMock()
    mock_client.text_to_image.return_value = sample_img

    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("huggingface_hub.InferenceClient", return_value=mock_client) as mock_cls:
            res = generate_image("snowy alpine ridge", "Cinematic", width=640, height=640, seed=42)

    mock_cls.assert_called_once()
    assert mock_cls.call_args.kwargs["provider"] == "auto"
    assert mock_cls.call_args.kwargs["api_key"] == "hf_test_token"
    assert res.provider_used == "Hugging Face"
    assert res.model_used == "black-forest-labs/FLUX.1-schnell"
    assert res.width == 640 and res.height == 640

    png_bytes, _, _ = image_to_bytes(res.image, fmt="PNG")
    jpg_bytes, _, _ = image_to_bytes(res.image, fmt="JPEG", jpeg_quality=92)
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert jpg_bytes[:3] == b"\xff\xd8\xff"


def test_hf_error_classification_and_no_retry_on_402() -> None:
    billing_info = parse_hf_error(Exception("402 Payment Required"), "black-forest-labs/FLUX.1-schnell")
    assert billing_info.category == "billing"
    assert billing_info.should_auto_retry is False

    auth_info = parse_hf_error(Exception("401 Unauthorized"), "black-forest-labs/FLUX.1-schnell")
    assert auth_info.category == "auth"

    rl_info = parse_hf_error(Exception("429 Too Many Requests retry-after 45"), "black-forest-labs/FLUX.1-schnell")
    assert rl_info.category == "rate_limit"
    assert rl_info.retry_seconds == 45

    unavail_info = parse_hf_error(Exception("410 Gone"), "black-forest-labs/FLUX.1-schnell")
    assert unavail_info.category == "not_found"

    # Confirm 402 does NOT cycle fallback models.
    mock_client = MagicMock()
    mock_client.text_to_image.side_effect = RuntimeError("402 Payment Required")
    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("huggingface_hub.InferenceClient", return_value=mock_client):
            with pytest.raises(ImageGenerationError) as caught:
                generate_image("alpine dawn", "Minimalist")
    assert mock_client.text_to_image.call_count == 1
    assert caught.value.info is not None and caught.value.info.category == "billing"


def test_hf_404_model_fallback_succeeds() -> None:
    sample_img = Image.new("RGB", (512, 512), (100, 150, 210))
    mock_client = MagicMock()
    mock_client.text_to_image.side_effect = [
        RuntimeError("404 Not Found"),
        sample_img,
    ]
    with patch("modules.image_generator.get_provider_status", return_value=_fake_status()):
        with patch("huggingface_hub.InferenceClient", return_value=mock_client):
            res = generate_image("alpine ridge", "Watercolour", width=512, height=512)
    assert res.model_used == "black-forest-labs/FLUX.1-dev"
    assert mock_client.text_to_image.call_count == 2
