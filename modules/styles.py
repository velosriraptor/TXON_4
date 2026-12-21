"""Visual style definitions for LUMORA AI.

Each style provides a display label, creative description, representative
thumbnail asset path, harmonious Alpine accent color, fallback gradient,
and prompt guidance fed into the LLM prompt enhancer.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VisualStyle:
    """Metadata, thumbnail path, and prompt guidance for an artistic style."""

    name: str
    tagline: str
    glyph: str
    accent: str
    gradient: str
    thumbnail_path: str
    prompt_directive: str


VISUAL_STYLES: list[VisualStyle] = [
    VisualStyle(
        name="Photorealistic",
        tagline="True-to-life lens & serene natural light",
        glyph="◎",
        accent="#6FA8D6",
        gradient="linear-gradient(135deg, #DCEEFF 0%, #A9D3F5 52%, #6FA8D6 100%)",
        thumbnail_path="assets/styles/photorealistic.png",
        prompt_directive=(
            "ultra-photorealistic fine-art photography, natural physical lighting, shot on full-frame "
            "35mm or 85mm prime lens, crisp micro-textures, authentic depth of field, subtle film grain, "
            "editorial magazine realism, balanced exposure"
        ),
    ),
    VisualStyle(
        name="Digital Art",
        tagline="Luminous concept art & crisp brushwork",
        glyph="✦",
        accent="#8892D6",
        gradient="linear-gradient(135deg, #E5E6FA 0%, #C2D7F6 52%, #7D9FD3 100%)",
        thumbnail_path="assets/styles/digital_art.png",
        prompt_directive=(
            "polished contemporary digital illustration and concept art, expressive brushwork, "
            "luminous color harmony, intricate focal details, dynamic composition, clean edge control, "
            "gallery-grade aesthetic"
        ),
    ),
    VisualStyle(
        name="Anime",
        tagline="Radiant Japanese feature-film cel art",
        glyph="✿",
        accent="#7CB8E8",
        gradient="linear-gradient(135deg, #EFF7FF 0%, #B8DCF8 50%, #E5E6FA 100%)",
        thumbnail_path="assets/styles/anime.png",
        prompt_directive=(
            "high-budget modern anime feature film frame, crisp expressive lineart, radiant cel shading, "
            "atmospheric painted sky and background art, delicate rim lighting, emotional storytelling, "
            "Makoto Shinkai and Studio Ghibli inspired warmth"
        ),
    ),
    VisualStyle(
        name="Cinematic",
        tagline="Atmospheric wide-lens movie framing",
        glyph="▤",
        accent="#5A8FB8",
        gradient="linear-gradient(135deg, #D5E8F7 0%, #8BB7D9 52%, #527CA1 100%)",
        thumbnail_path="assets/styles/cinematic.png",
        prompt_directive=(
            "cinematic widescreen movie still, dramatic soft volumetric lighting, morning mist atmosphere, "
            "anamorphic bokeh, refined cool-and-warm color grading, intentional rule-of-thirds framing, "
            "tactile production design, storytelling mood"
        ),
    ),
    VisualStyle(
        name="Minimalist",
        tagline="Calm geometry & airy negative space",
        glyph="○",
        accent="#88B7C9",
        gradient="linear-gradient(135deg, #FFFFFF 0%, #EFF7FF 55%, #DCEEFF 100%)",
        thumbnail_path="assets/styles/minimalist.png",
        prompt_directive=(
            "refined minimalist fine-art composition, generous negative space, restrained cohesive palette, "
            "clean geometric balance, soft diffused natural light, serene Scandinavian-Japanese gallery elegance, "
            "zero visual clutter"
        ),
    ),
    VisualStyle(
        name="3D Illustration",
        tagline="Tactile sculpted clay & studio light",
        glyph="◈",
        accent="#76A9DC",
        gradient="linear-gradient(135deg, #E8F2FF 0%, #B7D7F6 52%, #C9CCF2 100%)",
        thumbnail_path="assets/styles/3d_illustration.png",
        prompt_directive=(
            "charming high-craft 3D studio render, soft subsurface scattering, tactile matte clay and brushed "
            "material shaders, global illumination, gentle ambient occlusion, sculpted rounded silhouettes, "
            "soft pastel studio lighting"
        ),
    ),
    VisualStyle(
        name="Fantasy",
        tagline="Ethereal realms & luminous wonder",
        glyph="✧",
        accent="#9B97D8",
        gradient="linear-gradient(135deg, #E5E6FA 0%, #C7D8FA 52%, #9AB4E3 100%)",
        thumbnail_path="assets/styles/fantasy.png",
        prompt_directive=(
            "enchanting ethereal fantasy artwork, mythic worldbuilding, delicate iridescent light accents, "
            "majestic architectural scale, swirling silver-blue mist, intricate ornamental details, serene "
            "luminous palette, awe-inspiring storybook atmosphere"
        ),
    ),
    VisualStyle(
        name="Watercolour",
        tagline="Soft pigment washes on cotton paper",
        glyph="◐",
        accent="#8BA8CC",
        gradient="linear-gradient(135deg, #FFFFFF 0%, #E5E6FA 48%, #DCEEFF 100%)",
        thumbnail_path="assets/styles/watercolour.png",
        prompt_directive=(
            "delicate traditional watercolour painting on cold-pressed textured cotton paper, translucent "
            "layered washes, organic pigment blooms and soft bleeding edges, gentle hand-drawn ink accents, "
            "airy white paper highlights, poetic luminous tones"
        ),
    ),
]

STYLE_BY_NAME: dict[str, VisualStyle] = {style.name: style for style in VISUAL_STYLES}
STYLE_NAMES: list[str] = [style.name for style in VISUAL_STYLES]
DEFAULT_STYLE = VISUAL_STYLES[0].name


def get_style(name: str) -> VisualStyle:
    """Return the VisualStyle matching ``name``, defaulting to the first style."""
    return STYLE_BY_NAME.get(name, VISUAL_STYLES[0])
