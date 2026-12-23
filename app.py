"""LUMORA AI — Full-screen Alpine landing page & organized creative workspace.

Flow:
1. Full-screen snowy Alpine mountain front page (logo, minimal nav, headline,
   subtitle, Start Creating button, subtle "Swipe up to create" cue)
2. Organized Creative Workspace (#create-workspace):
   - 01 Idea Canvas (large prompt input, AI Enhance, compact suggested prompts)
   - 02 Visual Style (clean 4×2 responsive grid with thumbnails & selected state)
   - 03 Creative Settings (compact panel + collapsible advanced options)
   - 04 Generate & prominent Artwork Showcase immediately beneath
3. Gallery & History in clean tabbed sections beneath the workspace
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import sys
import time
import uuid
import streamlit as st

# Ensure the project root is on sys.path for reliable imports on Streamlit Community Cloud.
APP_ROOT = str(Path(__file__).resolve().parent)
if APP_ROOT not in sys.path:
    sys.path.insert(0, APP_ROOT)

from config import (
    APP_SUBTITLE,
    APP_TITLE,
    ASPECT_RATIOS,
    DEFAULT_ASPECT_RATIO,
    INSPIRATION_IDEAS,
    MAX_HISTORY_ITEMS,
    get_provider_status,
)
from modules.image_generator import ImageGenerationError, generate_image
from modules.image_processor import (
    build_download_filename,
    get_image_metadata,
    image_to_bytes,
    image_to_data_uri,
    load_asset_data_uri,
    make_thumbnail,
)
from modules.prompt_enhancer import PromptEnhancementError, enhance_prompt
from modules.styles import DEFAULT_STYLE, VISUAL_STYLES, get_style
from ui.theme import (
    inject_studio_theme,
    render_active_summary,
    render_empty_preview,
    render_gallery_card,
    render_hero,
    render_history_card_meta,
    render_html_block,
    render_loading_panel,
    render_preview_details,
    render_quota_error_card,
    render_section_header,
    render_step_heading,
    render_style_card,
)


st.set_page_config(
    page_title=f"{APP_TITLE} — {APP_SUBTITLE}",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data(show_spinner=False)
def get_hero_uri() -> str | None:
    """Cache the panoramic Alpine hero illustration as a base64 data URI."""
    return load_asset_data_uri("assets/alpine_hero.png", max_size=(1600, 900), quality=84)


@st.cache_data(show_spinner=False)
def get_style_thumbnail_uris() -> dict[str, str | None]:
    """Cache all 8 representative style thumbnail images as data URIs."""
    return {
        style.name: load_asset_data_uri(
            style.thumbnail_path, max_size=(380, 380), quality=82
        )
        for style in VISUAL_STYLES
    }


def init_session_state() -> None:
    """Initialize required session state keys once per user session."""
    defaults: dict[str, object] = {
        "selected_style": DEFAULT_STYLE,
        "idea_input": "",
        "enhanced_prompt_editor": "",
        "enhancement_meta": None,
        "current_item": None,
        "last_image_error": None,
        "retry_until_ts": None,
        "history": [],
        "favourites": set(),
        "gallery_filter": "All Creations",
        "pending_idea": None,
        "pending_enhanced_prompt": None,
        "aspect_label": DEFAULT_ASPECT_RATIO,
        "num_images": 1,
        "use_random_seed": True,
        "custom_seed": 42077,
        "jpeg_quality": 92,
        "llm_provider": None,
        "image_provider": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def apply_pending_widget_updates() -> None:
    """Apply queued state updates before Streamlit instantiates widgets."""
    if st.session_state.pending_idea is not None:
        st.session_state.idea_input = st.session_state.pending_idea
        st.session_state.pending_idea = None

    if st.session_state.pending_enhanced_prompt is not None:
        st.session_state.enhanced_prompt_editor = st.session_state.pending_enhanced_prompt
        st.session_state.pending_enhanced_prompt = None


def clear_history() -> None:
    """Clear all session-based generation history and favourites."""
    st.session_state.history = []
    st.session_state.favourites = set()
    st.session_state.current_item = None


def toggle_favourite(item_id: str) -> None:
    """Toggle favourite status for a generated gallery item."""
    favs: set[str] = set(st.session_state.favourites)
    if item_id in favs:
        favs.remove(item_id)
    else:
        favs.add(item_id)
    st.session_state.favourites = favs


def format_bytes_label(raw: bytes) -> str:
    """Return a concise file size string such as ``480 KB`` or ``1.2 MB``."""
    size_kb = len(raw) / 1024
    return f"{size_kb / 1024:.2f} MB" if size_kb >= 1024 else f"{size_kb:.0f} KB"


def resolve_settings() -> tuple[str, str, int, int, int | None, int, int]:
    """Read active generation settings with instant widget synchronization."""
    status = get_provider_status()
    llm_options = status.available_llm_providers
    img_options = status.available_image_providers

    raw_llm = st.session_state.get("ctrl_llm_provider", st.session_state.llm_provider)
    raw_img = st.session_state.get("ctrl_image_provider", st.session_state.image_provider)
    raw_aspect = st.session_state.get("ctrl_aspect_ratio", st.session_state.aspect_label)
    raw_count = st.session_state.get("ctrl_num_images", st.session_state.num_images)
    raw_rand = st.session_state.get("ctrl_random_seed", st.session_state.use_random_seed)
    raw_seed = st.session_state.get("ctrl_custom_seed", st.session_state.custom_seed)
    raw_jpeg = st.session_state.get("ctrl_jpeg_quality", st.session_state.jpeg_quality)

    llm_provider = raw_llm if raw_llm in llm_options else llm_options[0]
    image_provider = raw_img if raw_img in img_options else img_options[0]
    aspect_label = raw_aspect if raw_aspect in ASPECT_RATIOS else DEFAULT_ASPECT_RATIO

    width, height, _ = ASPECT_RATIOS[aspect_label]
    seed_value = None if bool(raw_rand) else int(raw_seed)
    return (
        llm_provider,
        image_provider,
        width,
        height,
        seed_value,
        int(raw_jpeg),
        int(raw_count),
    )


def render_style_grid(thumbnail_uris: dict[str, str | None]) -> None:
    """Render all 8 visual style cards in a clean, balanced 4×2 responsive grid."""
    rows = [VISUAL_STYLES[:4], VISUAL_STYLES[4:]]
    for row_idx, row in enumerate(rows):
        cols = st.columns(4, gap="medium")
        for col, style in zip(cols, row):
            is_selected = st.session_state.selected_style == style.name
            with col:
                render_style_card(
                    style,
                    selected=is_selected,
                    thumbnail_uri=thumbnail_uris.get(style.name),
                )
                btn_label = f"✓ {style.name}" if is_selected else style.name
                if st.button(
                    btn_label,
                    key=f"style_btn_{style.name}",
                    use_container_width=True,
                    type="primary" if is_selected else "secondary",
                    help=f"Select {style.name} style: {style.tagline}",
                ):
                    st.session_state.selected_style = style.name
                    st.rerun()
        if row_idx == 0:
            render_html_block('<div class="style-row-spacer"></div>')


def render_creative_settings_panel() -> None:
    """Compact panel for aspect ratio, count & engine, plus collapsible advanced settings."""
    status = get_provider_status()
    llm_options = status.available_llm_providers
    img_options = status.available_image_providers

    c1, c2, c3 = st.columns([1.25, 0.9, 1.35], gap="medium")
    with c1:
        aspect_keys = list(ASPECT_RATIOS.keys())
        st.session_state.aspect_label = st.selectbox(
            "Aspect ratio",
            options=aspect_keys,
            index=aspect_keys.index(st.session_state.aspect_label)
            if st.session_state.aspect_label in aspect_keys
            else 0,
            key="ctrl_aspect_ratio",
        )
    with c2:
        st.session_state.num_images = int(
            st.selectbox(
                "Number of images",
                options=[1, 2],
                index=[1, 2].index(int(st.session_state.num_images)),
                key="ctrl_num_images",
                help="Sequential renders using Hugging Face Inference Providers (FLUX.1-schnell).",
            )
        )
    with c3:
        st.session_state.image_provider = st.selectbox(
            "Image engine",
            options=img_options,
            index=img_options.index(st.session_state.image_provider)
            if st.session_state.image_provider in img_options
            else 0,
            key="ctrl_image_provider",
        )

    with st.expander("Advanced settings (Prompt AI, seed & export quality)", expanded=False):
        a1, a2, a3, a4 = st.columns([1.3, 0.9, 0.9, 1.1], vertical_alignment="center", gap="medium")
        with a1:
            st.session_state.llm_provider = st.selectbox(
                "Prompt AI engine",
                options=llm_options,
                index=llm_options.index(st.session_state.llm_provider)
                if st.session_state.llm_provider in llm_options
                else 0,
                key="ctrl_llm_provider",
            )
        with a2:
            st.session_state.use_random_seed = st.toggle(
                "Randomize seed",
                value=bool(st.session_state.use_random_seed),
                key="ctrl_random_seed",
            )
        with a3:
            if not st.session_state.use_random_seed:
                st.session_state.custom_seed = int(
                    st.number_input(
                        "Custom seed",
                        min_value=1,
                        max_value=9_999_999,
                        value=int(st.session_state.custom_seed),
                        step=1,
                        key="ctrl_custom_seed",
                    )
                )
            else:
                st.caption("Random seed each render.")
        with a4:
            st.session_state.jpeg_quality = int(
                st.slider(
                    "JPEG quality",
                    min_value=70,
                    max_value=95,
                    value=int(st.session_state.jpeg_quality),
                    step=1,
                    key="ctrl_jpeg_quality",
                )
            )
        st.caption(
            "Prompt enhancement uses **Google Gemini** (`GEMINI_API_KEY`). "
            "Image generation uses **Hugging Face Inference Providers** (`HF_TOKEN`). "
            "Set both in `.env` or Streamlit Cloud Secrets."
        )


def handle_enhance_prompt(
    llm_provider: str,
    status_slot: st.delta_generator.DeltaGenerator,
) -> None:
    """Invoke the LLM prompt enhancer with a serene glowing loading state."""
    idea = st.session_state.idea_input.strip()
    if not idea:
        st.warning("Describe an idea in the Idea Canvas first, or pick one of the suggested prompts.")
        return

    style_name = st.session_state.selected_style
    status_slot.html(
        render_loading_panel(
            "Shaping your creative vision...",
            f"Expanding into {style_name} detail via {llm_provider}.",
        )
    )

    try:
        result = enhance_prompt(
            idea=idea,
            style_name=style_name,
            provider=llm_provider,
        )
    except PromptEnhancementError as exc:
        status_slot.empty()
        st.error(f"Prompt enhancement could not complete: {exc}")
        return

    status_slot.empty()
    st.session_state.pending_enhanced_prompt = result.enhanced_prompt
    st.session_state.enhancement_meta = {
        "provider": result.provider_used,
        "model": result.model_used,
        "elapsed": result.elapsed_seconds,
        "style": result.style_name,
    }
    st.toast(f"Enhanced in {result.elapsed_seconds:.1f}s", icon="🪄")
    st.rerun()


def handle_generate_images(
    image_provider: str,
    width: int,
    height: int,
    seed_value: int | None,
    num_images: int,
    preview_slot: st.delta_generator.DeltaGenerator,
    force_random_seed: bool = False,
) -> None:
    """Generate one or more original artworks with luminous loading feedback."""
    prompt_to_use = st.session_state.enhanced_prompt_editor.strip()
    original_idea = st.session_state.idea_input.strip()
    style_name = st.session_state.selected_style

    if not prompt_to_use:
        if original_idea:
            style = get_style(style_name)
            prompt_to_use = f"{original_idea}, {style.prompt_directive}"
            st.session_state.pending_enhanced_prompt = prompt_to_use
        else:
            st.warning("Describe the world you imagine before generating artwork.")
            return

    generated_entries: list[dict[str, object]] = []
    last_exc: ImageGenerationError | None = None

    for idx in range(num_images):
        label = (
            f"Bringing your imagination to life... ({idx + 1} of {num_images})"
            if num_images > 1
            else "Bringing your imagination to life..."
        )
        preview_slot.html(
            render_loading_panel(
                label,
                f"Painting {width} × {height} px in {style_name} style with {image_provider}.",
            )
        )

        effective_seed = None if (force_random_seed or idx > 0) else seed_value
        try:
            result = generate_image(
                prompt=prompt_to_use,
                style_name=style_name,
                width=width,
                height=height,
                seed=effective_seed,
                provider=image_provider,
            )
        except ImageGenerationError as exc:
            last_exc = exc
            # Preserve the user's enhanced prompt & never auto-retry on error.
            st.session_state.last_image_error = exc.info
            if (
                exc.info is not None
                and exc.info.category in ("rate_limit", "unavailable")
                and exc.info.retry_seconds
            ):
                st.session_state.retry_until_ts = time.time() + int(exc.info.retry_seconds)
            else:
                st.session_state.retry_until_ts = None
            break

        item_id = uuid.uuid4().hex[:10]
        entry = {
            "id": item_id,
            "image": result.image,
            "thumbnail": make_thumbnail(result.image, max_size=(420, 420)),
            "gallery_uri": image_to_data_uri(result.image, max_size=(540, 720), quality=84),
            "original_idea": original_idea or result.prompt_used,
            "prompt_used": result.prompt_used,
            "style_name": result.style_name,
            "width": result.width,
            "height": result.height,
            "seed": result.seed,
            "provider_used": result.provider_used,
            "model_used": result.model_used,
            "elapsed_seconds": result.elapsed_seconds,
            "created_at": datetime.now().strftime("%H:%M"),
            "status_label": "Freshly created",
        }
        generated_entries.append(entry)

        if idx < num_images - 1:
            time.sleep(1.5)

    preview_slot.empty()

    if generated_entries:
        for entry in generated_entries:
            st.session_state.history.insert(0, entry)
        st.session_state.history = st.session_state.history[:MAX_HISTORY_ITEMS]
        st.session_state.current_item = generated_entries[-1]
        if last_exc is None:
            st.session_state.last_image_error = None
            st.session_state.retry_until_ts = None
            st.toast(f"Created {len(generated_entries)} artwork(s)!", icon="✨")
        else:
            st.warning(f"Created {len(generated_entries)} image(s); next request stopped due to quota/rate limit.")
        st.rerun()
        return

    if last_exc is not None:
        if last_exc.info is not None:
            rem = None
            if st.session_state.retry_until_ts:
                rem = max(0, int(st.session_state.retry_until_ts - time.time()))
            with preview_slot.container():
                render_quota_error_card(last_exc.info, remaining_seconds=rem)
                if st.session_state.current_item is None:
                    render_empty_preview()
        else:
            st.error(f"Could not generate image: {last_exc}")


def render_result_showcase(
    jpeg_quality: int,
) -> tuple[st.delta_generator.DeltaGenerator, bool]:
    """Render quota notice (if active) and generated artwork beneath the workspace."""
    preview_slot = st.empty()
    regenerate_requested = False

    err_info = st.session_state.last_image_error
    remaining_secs: int | None = None
    if st.session_state.retry_until_ts is not None:
        rem = int(st.session_state.retry_until_ts - time.time())
        if rem > 0:
            remaining_secs = rem
        else:
            st.session_state.retry_until_ts = None

    item = st.session_state.current_item
    if item is None:
        with preview_slot.container():
            if err_info is not None:
                render_quota_error_card(err_info, remaining_seconds=remaining_secs)
            render_empty_preview()
        return preview_slot, False

    with preview_slot.container():
        if err_info is not None:
            render_quota_error_card(err_info, remaining_seconds=remaining_secs)
        with st.container(border=True):
            img_col, detail_col = st.columns([1.35, 1], gap="large")
            with img_col:
                st.image(
                    item["image"],
                    caption=f"{item['style_name']} · {item['width']} × {item['height']} px · Seed {item['seed']}",
                    use_container_width=True,
                )
            with detail_col:
                render_preview_details(
                    status_text=item.get("status_label", "Freshly created"),
                    style_name=item["style_name"],
                    enhanced_prompt=item["prompt_used"],
                    original_idea=item["original_idea"],
                    dimensions=f"{item['width']} × {item['height']}",
                    seed=item["seed"],
                    elapsed_seconds=item["elapsed_seconds"],
                    provider=f"{item['provider_used']} ({item['model_used']})",
                )

                png_bytes, png_mime, png_ext = image_to_bytes(item["image"], fmt="PNG")
                jpg_bytes, jpg_mime, jpg_ext = image_to_bytes(
                    item["image"], fmt="JPEG", jpeg_quality=jpeg_quality
                )
                png_name = build_download_filename(item["style_name"], item["original_idea"], png_ext)
                jpg_name = build_download_filename(item["style_name"], item["original_idea"], jpg_ext)

                dl1, dl2 = st.columns(2, gap="small")
                with dl1:
                    st.download_button(
                        label=f"↓ PNG ({format_bytes_label(png_bytes)})",
                        data=png_bytes,
                        file_name=png_name,
                        mime=png_mime,
                        use_container_width=True,
                        key=f"dl_png_{item['id']}",
                        help="Download lossless PNG image",
                    )
                with dl2:
                    st.download_button(
                        label=f"↓ JPEG ({format_bytes_label(jpg_bytes)})",
                        data=jpg_bytes,
                        file_name=jpg_name,
                        mime=jpg_mime,
                        use_container_width=True,
                        key=f"dl_jpg_{item['id']}",
                        help="Download optimized JPEG image",
                    )

                act1, act2 = st.columns(2, gap="small")
                with act1:
                    if st.button(
                        "↻ Regenerate",
                        use_container_width=True,
                        type="primary",
                        key=f"regen_{item['id']}",
                        help="Generate a fresh variation with a new seed",
                    ):
                        regenerate_requested = True
                with act2:
                    render_html_block(
                        '<a role="button" href="#visual-styles" data-scroll-target="visual-styles" '
                        'style="display:flex;align-items:center;justify-content:center;width:100%;'
                        'min-height:2.38rem;border-radius:999px;border:1.5px solid rgba(139,190,232,0.72);'
                        'background:rgba(255,255,255,0.92);color:#1E3348;text-decoration:none;'
                        'font-size:0.83rem;font-weight:600;box-sizing:border-box;cursor:pointer;">'
                        '✦ Try Another Style</a>'
                    )

                meta = get_image_metadata(item["image"])
                st.caption(f"Pillow (PIL) · `{meta['mode']}` · JPEG quality `{jpeg_quality}%`")

    return preview_slot, regenerate_requested


def render_gallery_tab(jpeg_quality: int) -> None:
    """Render Pinterest-inspired masonry gallery inside the Gallery tab."""
    history = st.session_state.history
    if not history:
        render_html_block(
            """
            <div class="empty-canvas-alpine">
                <div class="empty-icon-alpine">◎</div>
                <div class="empty-title-alpine">No creations yet</div>
                <p class="empty-text-alpine">
                    Generate your first artwork in the workspace above to begin your personal Alpine gallery.
                </p>
            </div>
            """
        )
        return

    c1, c2, _, c4 = st.columns([1.1, 1.3, 2.3, 1.1], vertical_alignment="center")
    with c1:
        if st.button(
            f"All ({len(history)})",
            key="filter_all_gallery",
            use_container_width=True,
            type="primary" if st.session_state.gallery_filter == "All Creations" else "secondary",
        ):
            st.session_state.gallery_filter = "All Creations"
            st.rerun()
    with c2:
        fav_count = sum(1 for h in history if h["id"] in st.session_state.favourites)
        if st.button(
            f"♥ Favourites ({fav_count})",
            key="filter_fav_gallery",
            use_container_width=True,
            type="primary" if st.session_state.gallery_filter == "Favourites" else "secondary",
        ):
            st.session_state.gallery_filter = "Favourites"
            st.rerun()
    with c4:
        if st.button("Clear Gallery", key="gallery_clear_history", use_container_width=True):
            clear_history()
            st.rerun()

    visible_items = (
        [h for h in history if h["id"] in st.session_state.favourites]
        if st.session_state.gallery_filter == "Favourites"
        else history
    )
    if not visible_items:
        st.info("No favourites saved yet. Click ♡ under any artwork to pin it here.")
        return

    render_html_block('<div style="height: 0.55rem;"></div>')
    masonry_cols = st.columns(3, gap="medium")
    for idx, entry in enumerate(visible_items):
        col = masonry_cols[idx % 3]
        is_fav = entry["id"] in st.session_state.favourites
        with col:
            render_gallery_card(
                image_uri=entry["gallery_uri"],
                style_name=entry["style_name"],
                created_at=entry["created_at"],
                enhanced_prompt=entry["prompt_used"],
                is_favourite=is_fav,
            )
            a1, a2, a3 = st.columns([1.15, 0.85, 1], gap="small")
            with a1:
                if st.button("Open", key=f"open_{entry['id']}", use_container_width=True, help="Load into preview showcase"):
                    revisited = dict(entry)
                    revisited["status_label"] = "Loaded from gallery"
                    st.session_state.current_item = revisited
                    st.session_state.selected_style = entry["style_name"]
                    st.session_state.pending_idea = entry["original_idea"]
                    st.session_state.pending_enhanced_prompt = entry["prompt_used"]
                    st.rerun()
            with a2:
                if st.button(
                    "♥" if is_fav else "♡",
                    key=f"fav_{entry['id']}",
                    use_container_width=True,
                    help="Remove from favourites" if is_fav else "Add to favourites",
                ):
                    toggle_favourite(entry["id"])
                    st.rerun()
            with a3:
                dl_bytes, dl_mime, dl_ext = image_to_bytes(entry["image"], fmt="PNG", jpeg_quality=jpeg_quality)
                st.download_button(
                    "↓ PNG",
                    data=dl_bytes,
                    file_name=build_download_filename(entry["style_name"], entry["original_idea"], dl_ext),
                    mime=dl_mime,
                    use_container_width=True,
                    key=f"g_dl_{entry['id']}",
                    help="Download PNG image",
                )
            render_html_block('<div style="height: 0.65rem;"></div>')


def render_history_tab(jpeg_quality: int) -> None:
    """Render structured chronological history inside the History tab."""
    history = st.session_state.history
    if not history:
        render_html_block(
            """
            <div class="empty-canvas-alpine">
                <div class="empty-icon-alpine">↺</div>
                <div class="empty-title-alpine">No history yet</div>
                <p class="empty-text-alpine">
                    Every artwork generated during this session is logged here with its prompt, seed, and export links.
                </p>
            </div>
            """
        )
        return

    _, clear_col = st.columns([4.2, 1.1])
    with clear_col:
        if st.button("Clear History", key="history_clear_btn", use_container_width=True):
            clear_history()
            st.rerun()

    for entry in history:
        with st.container(border=True):
            t_col, m_col, act_col = st.columns([0.85, 2.55, 1.1], vertical_alignment="center", gap="medium")
            with t_col:
                st.image(entry["thumbnail"], use_container_width=True)
            with m_col:
                render_history_card_meta(
                    style_name=entry["style_name"],
                    created_at=entry["created_at"],
                    original_idea=entry["original_idea"],
                    enhanced_prompt=entry["prompt_used"],
                    dimensions=f"{entry['width']} × {entry['height']}",
                    seed=entry["seed"],
                    elapsed_seconds=entry["elapsed_seconds"],
                )
            with act_col:
                if st.button("Open Preview", key=f"h_open_{entry['id']}", use_container_width=True, type="primary"):
                    revisited = dict(entry)
                    revisited["status_label"] = "Loaded from history"
                    st.session_state.current_item = revisited
                    st.session_state.selected_style = entry["style_name"]
                    st.session_state.pending_idea = entry["original_idea"]
                    st.session_state.pending_enhanced_prompt = entry["prompt_used"]
                    st.rerun()

                png_b, png_m, png_e = image_to_bytes(entry["image"], fmt="PNG")
                st.download_button(
                    f"↓ PNG ({format_bytes_label(png_b)})",
                    data=png_b,
                    file_name=build_download_filename(entry["style_name"], entry["original_idea"], png_e),
                    mime=png_m,
                    use_container_width=True,
                    key=f"h_png_{entry['id']}",
                )
                jpg_b, jpg_m, jpg_e = image_to_bytes(entry["image"], fmt="JPEG", jpeg_quality=jpeg_quality)
                st.download_button(
                    f"↓ JPEG ({format_bytes_label(jpg_b)})",
                    data=jpg_b,
                    file_name=build_download_filename(entry["style_name"], entry["original_idea"], jpg_e),
                    mime=jpg_m,
                    use_container_width=True,
                    key=f"h_jpg_{entry['id']}",
                )


def main() -> None:
    """Run LUMORA AI: full-screen Alpine hero → creative workspace → gallery/history."""
    init_session_state()
    apply_pending_widget_updates()
    inject_studio_theme()

    llm_provider, image_provider, width, height, seed_value, jpeg_quality, num_images = (
        resolve_settings()
    )
    hf_ready = get_provider_status().hf_configured
    access_mode = "HF FLUX" if hf_ready else "Setup"

    # 1. Complete, immersive full-screen Alpine mountain front page.
    render_hero(active_mode=access_mode, hero_data_uri=get_hero_uri())

    # 2. Organized Creative Workspace (revealed cleanly on scroll / swipe up).
    render_section_header(
        "Creative Workspace",
        "Shape Your Next Vision",
        "Describe your idea, select a visual aesthetic, adjust settings, and bring it to life.",
        anchor_id="create-workspace",
        centered=True,
    )

    with st.container(border=True):
        # Step 1: Idea Canvas
        render_step_heading("01", "Idea Canvas")
        st.text_area(
            "Describe the world you imagine",
            key="idea_input",
            placeholder="Describe the world you imagine...",
            height=108,
            label_visibility="collapsed",
        )

        # Compact suggested prompts + AI Enhance + Clear on clean rows
        spark_cols = st.columns([1.1, 1.1, 1.1, 1.1, 1.05], gap="small")
        for idx, (col, sample) in enumerate(zip(spark_cols[:4], INSPIRATION_IDEAS)):
            short_label = sample if len(sample) <= 22 else f"{sample[:19].rstrip()}..."
            with col:
                if st.button(
                    short_label,
                    key=f"starter_{idx}",
                    use_container_width=True,
                    help=sample,
                ):
                    st.session_state.pending_idea = sample
                    st.rerun()
        with spark_cols[4]:
            enhance_clicked = st.button(
                "🪄 AI Enhance",
                key="enhance_prompt_btn",
                use_container_width=True,
                help="Expand your idea into a richly detailed image prompt using AI",
            )

        enhance_status_slot = st.empty()
        if enhance_clicked:
            handle_enhance_prompt(llm_provider, enhance_status_slot)

        has_enhanced = bool(st.session_state.enhanced_prompt_editor.strip())
        with st.expander(
            "AI-Enhanced Prompt (editable)" if has_enhanced else "AI-Enhanced Prompt (optional)",
            expanded=has_enhanced,
        ):
            meta = st.session_state.enhancement_meta
            if meta:
                st.caption(
                    f"Enhanced via **{meta['provider']}** (`{meta['model']}`) · `{meta['elapsed']:.1f}s`"
                )
            st.text_area(
                "AI-Enhanced Prompt",
                key="enhanced_prompt_editor",
                placeholder="Click AI Enhance above to expand your idea — or write a detailed prompt directly.",
                height=96,
                label_visibility="collapsed",
            )

        render_html_block('<div style="height: 0.7rem;"></div>')

        # Step 2: Visual Style (clean 4×2 responsive grid)
        render_step_heading("02", "Visual Style", anchor_id="visual-styles")
        render_style_grid(get_style_thumbnail_uris())

        render_html_block('<div style="height: 0.75rem;"></div>')

        # Step 3: Creative Settings (compact panel + collapsible advanced)
        render_step_heading("03", "Creative Settings")
        render_creative_settings_panel()

        render_html_block('<div style="height: 0.65rem;"></div>')

        # Step 4: Generate
        render_step_heading("04", "Generate")
        gen_col, summary_col, clear_col = st.columns(
            [1.45, 2.8, 0.75], vertical_alignment="center", gap="medium"
        )
        with gen_col:
            generate_clicked = st.button(
                "✦ Generate Artwork",
                type="primary",
                key="generate_image_btn",
                use_container_width=True,
                help="Generate original artwork from your prompt and selected style",
            )
        with summary_col:
            render_active_summary(
                style_name=st.session_state.selected_style,
                width=width,
                height=height,
                num_images=num_images,
                image_provider=image_provider,
            )
        with clear_col:
            if st.button("Clear", key="reset_fields_btn", use_container_width=True, help="Clear idea and enhanced prompt"):
                st.session_state.pending_idea = ""
                st.session_state.pending_enhanced_prompt = ""
                st.session_state.enhancement_meta = None
                st.rerun()

    # Prominent generated artwork result immediately beneath the workspace.
    render_html_block('<div style="height: 0.9rem;"></div>')
    preview_slot, regenerate_requested = render_result_showcase(jpeg_quality)

    if generate_clicked or regenerate_requested:
        handle_generate_images(
            image_provider=image_provider,
            width=width,
            height=height,
            seed_value=seed_value,
            num_images=1 if regenerate_requested else num_images,
            preview_slot=preview_slot,
            force_random_seed=regenerate_requested,
        )

    # 3. Gallery & History in clearly labelled tabs beneath the creator workspace.
    render_html_block('<div style="height: 1.6rem;"></div>')
    render_section_header(
        "Collection",
        "Gallery & History",
        "Explore your session creations in a masonry gallery or revisit the full timeline.",
        anchor_id="gallery-section",
        centered=True,
    )

    count = len(st.session_state.history)
    tab_gallery, tab_history = st.tabs(
        [
            f"Gallery ({count})" if count else "Gallery",
            f"History ({count})" if count else "History",
        ]
    )
    with tab_gallery:
        render_gallery_tab(jpeg_quality)
    with tab_history:
        render_history_tab(jpeg_quality)

    render_html_block(
        """
        <footer class="lumora-footer">
            <strong>LUMORA AI</strong> · Where imagination meets infinite horizons. ·
            Session-only gallery &amp; history.
        </footer>
        """
    )


if __name__ == "__main__":
    main()
