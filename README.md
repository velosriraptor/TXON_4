# LUMORA AI

> *"Where imagination meets infinite horizons."*

An Alpine-inspired, frosted-glass AI creative studio built with **Python**, **Streamlit**, and **Pillow (PIL)**:
- **AI Prompt Enhancement:** Google Gemini (`google-genai`, `GEMINI_API_KEY`)
- **AI Image Generation:** **Pollinations Free API Classic** — requires **no API key, token, billing, or `.env` value**!

Image URL pattern:
```text
https://image.pollinations.ai/prompt/{URL_ENCODED_ENHANCED_PROMPT}?width=768&height=768
```

---

## Features

- **Full-Screen Alpine Front Page:** Panoramic snowy Alpine mountain illustration with drifting clouds, subtle parallax motion, fixed frosted smooth-scroll navigation (**Create**, **Styles**, **Gallery**), *"Create Beyond Imagination."* heading, **Start Creating** CTA, *"Swipe up to create"* cue, and floating **↑ Top** button.
- **Organized Creative Workspace:**
  - **01 · Idea Canvas:** Large prompt input, suggested creative sparks, **🪄 AI Enhance**, and editable enhanced prompt.
  - **02 · Visual Style:** Clean 4×2 responsive grid with curated thumbnails (`Photorealistic`, `Digital Art`, `Anime`, `Cinematic`, `Minimalist`, `3D Illustration`, `Fantasy`, `Watercolour`).
  - **03 · Creative Settings:** Canvas controls and collapsible advanced options.
  - **04 · Generate & Showcase:** Downloads image with `requests`, verifies `Content-Type` is `image/*`, validates with Pillow, displays preview alongside the enhanced prompt, and provides **PNG & JPEG download buttons**.
- **Graceful HTTP 402 Cooldown Handling:** Clearly explains that the free Pollinations endpoint permits **one image every 45 seconds** per network with a live ticking countdown — no raw tracebacks.
- **Gallery & History Tabs:** Pinterest-inspired 3-column masonry **Gallery** (with favourites filter) and chronological **History** timeline — real session-generated artwork only.

---

## Setup & Deployment

### 1. Install dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Optional: configure `GEMINI_API_KEY` for AI Prompt Enhancement
Image generation works **out of the box with zero keys**. For AI Prompt Enhancement, add `GEMINI_API_KEY` to `.env` locally or **Streamlit Community Cloud → App Settings → Secrets**:
```toml
GEMINI_API_KEY = "your-gemini-api-key"
```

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
