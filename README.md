# LUMORA AI

> *"Where imagination meets infinite horizons."*

An Alpine-inspired, frosted-glass AI creative studio built with **Python**, **Streamlit**, **Pillow (PIL)**, and **Google Gemini** (`google-genai`) for **both** AI prompt enhancement and native image generation — requiring only a single `GEMINI_API_KEY`.

---

## Visual Identity & Experience

- **Full-Screen Alpine Front Page:** Panoramic snowy Alpine mountain illustration with drifting clouds, subtle parallax motion, fixed frosted smooth-scroll navigation (**Create**, **Styles**, **Gallery**), *"Create Beyond Imagination."* heading, **Start Creating** CTA, *"Swipe up to create"* cue, and floating **↑ Top** button.
- **Alpine Palette:** Glacier Blue (`#DCEEFF`), Ice Blue (`#EFF7FF`), Sky Blue (`#A9D3F5`), Ocean Blue (`#6FA8D6`), Snow White (`#FFFFFF`), Slate Blue (`#425B75`), Mist Lavender (`#E5E6FA`).
- **Organized Creative Workspace:**
  - **01 · Idea Canvas:** Large prompt input, suggested creative sparks, **🪄 AI Enhance** (Gemini `gemini-3.5-flash-lite`), and editable enhanced prompt.
  - **02 · Visual Style:** Clean 4×2 responsive grid with curated thumbnails (`Photorealistic`, `Digital Art`, `Anime`, `Cinematic`, `Minimalist`, `3D Illustration`, `Fantasy`, `Watercolour`).
  - **03 · Creative Settings:** Compact panel for aspect ratio (`1:1`, `16:9`, `4:5`, `3:2`, `512×512`), number of images, and collapsible advanced options (seed, JPEG quality).
  - **04 · Generate & Showcase:** Luminous blue glowing loader, native Gemini image generation (`gemini-3.1-flash-image`), prominent artwork preview, **PNG & JPEG downloads** (Pillow), **Regenerate**, and **Try Another Style**.
- **Gallery & History Tabs:** Pinterest-inspired 3-column masonry **Gallery** (with favourites filter) and chronological **History** timeline — real session-generated artwork only.

---

## Project Structure

```text
TXON_4/
├── app.py                          # LUMORA AI Streamlit application
├── config.py                       # App constants, model defaults & GEMINI_API_KEY loader
├── assets/
│   ├── alpine_hero.png             # Panoramic Alpine mountain hero illustration
│   └── styles/                     # 8 curated style preview thumbnails
├── modules/
│   ├── __init__.py
│   ├── styles.py                   # Style metadata, thumbnail paths & prompt directives
│   ├── prompt_enhancer.py          # Google Gemini prompt enhancer (google-genai)
│   ├── image_generator.py          # Native Google Gemini image generator (google-genai)
│   └── image_processor.py          # Pillow decoding, PNG/JPEG export & data URIs
├── ui/
│   ├── __init__.py
│   └── theme.py                    # Alpine frosted-glass CSS, animations & smooth scroll nav
├── .streamlit/
│   ├── config.toml                 # Light Alpine Streamlit theme config
│   └── secrets.toml.example        # Template for Streamlit Cloud secrets
├── tests/
│   └── test_modules.py             # Unit tests for styles, Pillow, assets & Gemini integration
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## Setup & Configuration

### 1. Install dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Configure `GEMINI_API_KEY`
Create an API key in [Google AI Studio](https://aistudio.google.com/). *(Note: native Gemini image generation models require available image quota/billing on your Google AI Studio project.)*

Add it to **`.env`** (local):
```env
GEMINI_API_KEY=your-gemini-api-key
```

Or to **`.streamlit/secrets.toml`** (local or Streamlit Community Cloud → **App Settings → Secrets**):
```toml
GEMINI_API_KEY = "your-gemini-api-key"
```

> **Security note:** `.env` and `.streamlit/secrets.toml` are excluded by `.gitignore`. Never hardcode API keys in source files.

### 3. Run locally
```bash
python -m streamlit run app.py
```

Open **http://localhost:8501**.

---

## Running Verification Tests

```bash
python -m pytest tests/test_modules.py -v
```

---

## Troubleshooting

- **Missing `GEMINI_API_KEY`:** Ensure `GEMINI_API_KEY` is set in `.env` or `.streamlit/secrets.toml`.
- **HTTP 429 / Quota or usage limit exceeded:** Native Gemini image generation (`gemini-3.1-flash-image`) requires available image quota on your Google AI Studio plan. Check your usage limits and billing settings in Google AI Studio.
- **HTTP 401 / 403:** Verify your `GEMINI_API_KEY` is valid and has access to the Gemini API.
