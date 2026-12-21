"""Image processing and format conversion utilities built on Pillow (PIL).

Handles validating raw API bytes into PIL images, converting to PNG or JPEG
with clean color-mode handling, computing metadata, and creating thumbnails
for the session gallery.
"""

from __future__ import annotations

import base64
from io import BytesIO
from pathlib import Path
import re
from datetime import datetime
from PIL import Image, ImageOps, UnidentifiedImageError


class ImageProcessingError(Exception):
    """Raised when image bytes cannot be decoded or converted."""


def load_image_from_bytes(raw_bytes: bytes) -> Image.Image:
    """Decode raw image bytes into a normalized Pillow Image object.

    Args:
        raw_bytes: Binary image payload returned by a text-to-image API.

    Returns:
        A Pillow ``Image.Image`` instance with EXIF orientation applied.

    Raises:
        ImageProcessingError: If the payload is empty or not a valid image.
    """
    if not raw_bytes:
        raise ImageProcessingError("Received an empty image response from the API.")

    try:
        with Image.open(BytesIO(raw_bytes)) as opened:
            opened.load()
            normalized = ImageOps.exif_transpose(opened)
            # Ensure image mode is reliable for Streamlit display and export.
            if normalized.mode not in ("RGB", "RGBA"):
                normalized = normalized.convert("RGB")
            return normalized.copy()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageProcessingError(
            "The API response could not be decoded as a valid image. "
            "Please try generating again."
        ) from exc


def image_to_bytes(
    image: Image.Image,
    fmt: str = "PNG",
    jpeg_quality: int = 92,
) -> tuple[bytes, str, str]:
    """Convert a Pillow Image into downloadable PNG or JPEG bytes.

    Args:
        image: Source Pillow Image.
        fmt: Target format, ``"PNG"`` or ``"JPEG"``.
        jpeg_quality: Compression quality for JPEG (1-95).

    Returns:
        Tuple of ``(image_bytes, mime_type, file_extension)``.

    Raises:
        ImageProcessingError: If an unsupported format is requested.
    """
    normalized_fmt = fmt.strip().upper()
    if normalized_fmt in ("JPG", "JPEG"):
        normalized_fmt = "JPEG"
    elif normalized_fmt != "PNG":
        raise ImageProcessingError(f"Unsupported export format: {fmt}. Use PNG or JPEG.")

    buffer = BytesIO()
    if normalized_fmt == "JPEG":
        # JPEG does not support alpha transparency; composite onto white if RGBA.
        if image.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", image.size, (255, 255, 255))
            alpha_image = image.convert("RGBA")
            background.paste(alpha_image, mask=alpha_image.split()[-1])
            export_image = background
        else:
            export_image = image.convert("RGB")

        clamped_quality = max(60, min(95, int(jpeg_quality)))
        export_image.save(
            buffer,
            format="JPEG",
            quality=clamped_quality,
            optimize=True,
            progressive=True,
        )
        return buffer.getvalue(), "image/jpeg", "jpg"

    # PNG export (lossless).
    export_image = image if image.mode in ("RGB", "RGBA") else image.convert("RGB")
    export_image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue(), "image/png", "png"


def make_thumbnail(image: Image.Image, max_size: tuple[int, int] = (420, 420)) -> Image.Image:
    """Create a fast display thumbnail preserving aspect ratio."""
    thumb = image.copy()
    thumb.thumbnail(max_size, Image.Resampling.LANCZOS)
    return thumb


def get_image_metadata(image: Image.Image) -> dict[str, str | int]:
    """Return human-readable technical details for a Pillow Image."""
    png_bytes, _, _ = image_to_bytes(image, fmt="PNG")
    size_kb = len(png_bytes) / 1024
    formatted_size = (
        f"{size_kb / 1024:.2f} MB" if size_kb >= 1024 else f"{size_kb:.0f} KB"
    )
    return {
        "width": image.width,
        "height": image.height,
        "mode": image.mode,
        "dimensions": f"{image.width} × {image.height}",
        "png_size": formatted_size,
    }


def build_download_filename(style_name: str, idea: str, extension: str) -> str:
    """Build a clean, filesystem-safe download filename."""
    slug_source = f"{style_name}_{idea}" if idea.strip() else style_name
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", slug_source.lower()).strip("_")
    slug = slug[:36] or "artwork"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ext = extension.lstrip(".").lower()
    return f"lumora_ai_{slug}_{timestamp}.{ext}"


def image_to_data_uri(
    image: Image.Image,
    max_size: tuple[int, int] = (520, 520),
    quality: int = 84,
) -> str:
    """Encode a Pillow image as a lightweight JPEG data URI for HTML cards."""
    resized = image.copy()
    resized.thumbnail(max_size, Image.Resampling.LANCZOS)
    if resized.mode in ("RGBA", "LA", "P"):
        bg = Image.new("RGB", resized.size, (239, 247, 255))
        alpha = resized.convert("RGBA")
        bg.paste(alpha, mask=alpha.split()[-1])
        resized = bg
    else:
        resized = resized.convert("RGB")
    buf = BytesIO()
    resized.save(buf, format="JPEG", quality=quality, optimize=True, progressive=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def load_asset_data_uri(
    relative_path: str | Path,
    max_size: tuple[int, int] = (1600, 900),
    quality: int = 85,
) -> str | None:
    """Load a local image asset as a base64 JPEG data URI, or None if missing."""
    path = Path(relative_path)
    if not path.is_file() and not path.is_absolute():
        project_root = Path(__file__).resolve().parent.parent
        path = project_root / path
    if not path.is_file():
        return None
    try:
        with Image.open(path) as opened:
            opened.load()
            return image_to_data_uri(opened, max_size=max_size, quality=quality)
    except (OSError, ValueError):
        return None
