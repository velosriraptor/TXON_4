# LUMORA AI

> *"Where imagination meets infinite horizons."*

An Alpine-inspired, frosted-glass AI creative studio built with **Python**, **Streamlit**, and **Pillow (PIL)**:
- **AI Prompt Enhancement:** Google Gemini (`google-genai`, `GEMINI_API_KEY`)
- **AI Image Generation:** Hugging Face Inference Providers (`huggingface_hub`, `HF_TOKEN`, `FLUX.1-schnell`) — zero Gemini image-generation calls.

---

## Visual Identity & Features

- **Full-Screen Alpine Front Page:** Panoramic snowy Alpine mountain illustration with drifting clouds, subtle parallax motion, fixed frosted smooth-scroll navigation (**Create**, **Styles**, **Gallery**), *"Create Beyond Imagination."* heading, **Start Creating** CTA, *"Swipe up to create"* cue, and floating **↑ Top** button.
- **Organized Creative Workspace:**
  - **01 · Idea Canvas:** Large prompt input, suggested creative sparks, **🪄 AI Enhance**, and editable enhanced prompt.
  - **02 · Visual Style:** Clean 4×2 responsive grid with curated thumbnails (`Photorealistic`, `Digital Art`, `Anime`, `Cinematic`, `Minimalist`, `3D Illustration`, `Fantasy`, `Watercolour`).
  - **03 · Creative Settings:** Aspect ratio, number of images, and collapsible advanced options (seed, JPEG export quality).
  - **04 · Generate & Showcase:** Luminous blue glowing loader, prominent artwork preview, **PNG & JPEG downloads** (Pillow), **Regenerate**, and **Try Another Style**.
- **Gallery & History Tabs:** Pinterest-inspired 3-column masonry **Gallery** (with favourites filter) and chronological **History** timeline — real session-generated artwork only.

---

## Project Structure

```text
TXON_4/
├── app.py                          # LUMORA AI Streamlit application
├── config.py                       # Constants, model defaults & secret loader
├── assets/
│   ├── alpine_hero.png             # Panoramic Alpine mountain hero illustration
│   └── styles/                     # 8 curated style preview thumbnails
├── modules/
│   ├── __init__.py
│   ├── styles.py                   # Style metadata, thumbnail paths & prompt directives
│   ├── prompt_enhancer.py          # Google Gemini prompt enhancer (GEMINI_API_KEY)
│   ├── image_generator.py          # Hugging Face Inference Providers generator (HF_TOKEN)
│   └── image_processor.py          # Pillow decoding, PNG/JPEG export & data URIs
├── ui/
│   ├── __init__.py
│   └── theme.py                    # Alpine frosted-glass CSS, animations & smooth scroll nav
├── .streamlit/
│   ├── config.toml                 # Light Alpine Streamlit theme config
│   └── secrets.toml.example        # Template for Streamlit Cloud secrets
├── tests/
│   └── test_modules.py             # Unit tests for styles, Pillow, assets, Gemini LLM & HF image gen
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## Setup & Deployment

### 1. Install dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Configure credentials
- **`GEMINI_API_KEY`** from [Google AI Studio](https://aistudio.google.com/) (prompt enhancement).
- **`HF_TOKEN`** from [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) with **Make calls to Inference Providers** enabled (image generation).

Add them to **`.env`** locally:
```env
GEMINI_API_KEY=your-gemini-api-key
HF_TOKEN=hf_your_token_here
```

Or to **Streamlit Community Cloud → App Settings → Secrets** (or local `.streamlit/secrets.toml`):
```toml
GEMINI_API_KEY = "your-gemini-api-key"
HF_TOKEN = "hf_your_token_here"
```

> **Security note:** `.env` and `.streamlit/secrets.toml` are listed in `.gitignore`. Never commit tokens or hardcode them in source files.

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

- **Missing `HF_TOKEN`:** Add `HF_TOKEN=hf_...` in `.env` or Streamlit Cloud → **App Settings → Secrets**, then reboot/reload the app.
- **HTTP 401 / 403:** Verify your `HF_TOKEN` has the **Make calls to Inference Providers** fine-grained permission enabled.
- **HTTP 402 (Payment Required):** Your Hugging Face Inference Providers monthly credits/balance are exhausted. Check [huggingface.co/settings/billing](https://huggingface.co/settings/billing).
- **HTTP 429 (Rate Limit):** Wait for the displayed countdown to finish and retry.
