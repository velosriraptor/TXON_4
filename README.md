# LUMORA AI

> *"Where imagination meets infinite horizons."*

An Alpine-inspired, frosted-glass AI creative studio built with **Python**, **Streamlit**, **Pillow (PIL)**, **Google Gemini / LLM prompt enhancement**, and **Cloudflare Workers AI (`@cf/black-forest-labs/flux-1-schnell`)** for fast, high-quality text-to-image generation.

---

## Visual Identity & Experience

- **Full-Screen Alpine Front Page:** Panoramic snowy Alpine mountain illustration with drifting clouds, subtle parallax motion, frosted minimal navigation, *"Create Beyond Imagination."* heading, **Start Creating** CTA, and *"Swipe up to create"* cue.
- **Alpine Palette:** Glacier Blue (`#DCEEFF`), Ice Blue (`#EFF7FF`), Sky Blue (`#A9D3F5`), Ocean Blue (`#6FA8D6`), Snow White (`#FFFFFF`), Slate Blue (`#425B75`), Mist Lavender (`#E5E6FA`).
- **Organized Creative Workspace:**
  - **01 · Idea Canvas:** Large prompt input, suggested creative sparks, **🪄 AI Enhance** (LLM prompt enhancer), and editable enhanced prompt.
  - **02 · Visual Style:** Clean 4×2 responsive grid with curated thumbnails (`Photorealistic`, `Digital Art`, `Anime`, `Cinematic`, `Minimalist`, `3D Illustration`, `Fantasy`, `Watercolour`).
  - **03 · Creative Settings:** Compact panel for aspect ratio, number of images, and engine selection, plus collapsible advanced settings (Prompt AI engine, seed, JPEG quality).
  - **04 · Generate & Showcase:** Luminous blue glowing loader, prominent artwork preview, **PNG & JPEG downloads** (powered by Pillow), **Regenerate**, and **Try Another Style**.
- **Gallery & History Tabs:** Pinterest-inspired 3-column masonry **Gallery** (with favourites filter) and chronological **History** timeline — real session-generated artwork only.

---

## Project Structure

```text
TXON_4/
├── app.py                          # LUMORA AI Streamlit application
├── config.py                       # App constants, model defaults & secure secret loader
├── assets/
│   ├── alpine_hero.png             # Panoramic Alpine mountain hero illustration
│   └── styles/                     # 8 curated style preview thumbnails
├── modules/
│   ├── styles.py                   # Style metadata, thumbnail paths & prompt directives
│   ├── prompt_enhancer.py          # LLM prompt enhancer (Gemini, OpenAI, Groq, Pollinations text)
│   ├── image_generator.py          # Cloudflare Workers AI (FLUX.1-schnell) image generator
│   └── image_processor.py          # Pillow decoding, PNG/JPEG export & data URIs
├── ui/
│   └── theme.py                    # Alpine frosted-glass CSS, animations & HTML helpers
├── .streamlit/
│   ├── config.toml                 # Light Alpine Streamlit theme config
│   └── secrets.toml.example        # Template for Streamlit Cloud secrets
├── tests/
│   └── test_modules.py             # Unit tests for styles, Pillow, assets & Cloudflare API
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

### 2. Add Cloudflare Workers AI credentials
Create a Cloudflare API token with **Workers AI (Read/Edit)** permissions and copy your **Account ID** from the Cloudflare Dashboard → **AI → Workers AI**.

Add them to **`.env`** (local):
```env
CLOUDFLARE_ACCOUNT_ID=your-cloudflare-account-id
CLOUDFLARE_API_TOKEN=your-cloudflare-api-token
GEMINI_API_KEY=your-gemini-api-key
```

Or to **`.streamlit/secrets.toml`** (local or Streamlit Community Cloud → **App Settings → Secrets**):
```toml
CLOUDFLARE_ACCOUNT_ID = "your-cloudflare-account-id"
CLOUDFLARE_API_TOKEN = "your-cloudflare-api-token"
GEMINI_API_KEY = "your-gemini-api-key"
```

> **Security note:** `.env` and `.streamlit/secrets.toml` are listed in `.gitignore`. Never hardcode credentials in source files.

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

- **Missing Cloudflare credentials:** Ensure both `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` are set in `.env` or `.streamlit/secrets.toml`. LUMORA AI does **not** fall back to Pollinations for image generation.
- **HTTP 401 / 403:** Verify the token value and confirm it has **Workers AI** permissions for your account ID.
- **HTTP 429 / daily free allocation reached:** Cloudflare Workers AI free tier provides a daily neuron quota. Wait for the reset window or upgrade your Cloudflare Workers AI plan.
