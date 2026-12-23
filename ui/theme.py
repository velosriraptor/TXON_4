"""Full-screen Alpine cinematic theme & reusable HTML components for LUMORA AI.

Palette:
- Glacier Blue:  #DCEEFF
- Ice Blue:      #EFF7FF
- Sky Blue:      #A9D3F5
- Ocean Blue:    #6FA8D6
- Snow White:    #FFFFFF
- Slate Blue:    #425B75
- Mist Lavender: #E5E6FA
"""

from __future__ import annotations

import html
import streamlit as st

from modules.styles import VisualStyle


STUDIO_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600&family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --glacier-blue: #DCEEFF;
    --ice-blue: #EFF7FF;
    --sky-blue: #A9D3F5;
    --ocean-blue: #6FA8D6;
    --ocean-deep: #346B9C;
    --snow-white: #FFFFFF;
    --ink-strong: #1E3348;
    --slate-blue: #324C66;
    --slate-soft: #4D6780;
    --slate-muted: #5C748C;
    --mist-lavender: #E5E6FA;
    --shadow-soft: 0 14px 38px rgba(38, 66, 94, 0.09);
    --shadow-hover: 0 20px 46px rgba(58, 108, 152, 0.17);
    --font-display: 'Fraunces', 'Cormorant Garamond', Georgia, serif;
    --font-ui: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    --font-mono: 'JetBrains Mono', ui-monospace, monospace;
}

html {
    scroll-behavior: smooth;
}

html, body, [class*="css"] {
    font-family: var(--font-ui);
    color: var(--slate-blue);
}

.stApp {
    background:
        radial-gradient(ellipse 78% 48% at 10% 18%, rgba(220, 238, 255, 0.88), transparent 62%),
        radial-gradient(ellipse 68% 44% at 92% 28%, rgba(229, 230, 250, 0.72), transparent 60%),
        linear-gradient(180deg, #F3F9FF 0%, #EFF7FF 52%, #F6F8FF 100%);
    background-attachment: fixed;
    overflow-x: hidden;
    color: var(--slate-blue);
}

.block-container {
    max-width: 1180px;
    padding: 0 1.6rem 3.6rem 1.6rem;
}

/* Keep chrome minimal while ensuring Streamlit's transparent header NEVER blocks nav clicks */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: transparent !important;
    height: 2.2rem !important;
    pointer-events: none !important;
    z-index: 1000001 !important;
}
header[data-testid="stHeader"] button,
header[data-testid="stHeader"] [data-testid="stToolbar"],
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"],
header[data-testid="stHeader"] [data-testid="collapsedControl"] {
    pointer-events: auto !important;
}

/* High-contrast visible keyboard focus states */
button:focus-visible,
a:focus-visible,
textarea:focus-visible,
input:focus-visible,
summary:focus-visible,
[role="tab"]:focus-visible,
[role="button"]:focus-visible {
    outline: 2.5px solid var(--ocean-deep) !important;
    outline-offset: 2px !important;
}

/* Frosted Alpine sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(255, 255, 255, 0.92) 0%, rgba(239, 247, 255, 0.96) 100%);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    border-right: 1px solid rgba(169, 211, 245, 0.42);
}

/* Keyframes */
@keyframes alpineParallax {
    0% { transform: scale(1.03) translate3d(0, 0, 0); }
    50% { transform: scale(1.08) translate3d(-0.9%, -0.6%, 0); }
    100% { transform: scale(1.03) translate3d(0, 0, 0); }
}

@keyframes cloudDrift {
    0% { transform: translateX(-10%); opacity: 0.34; }
    50% { transform: translateX(10%); opacity: 0.68; }
    100% { transform: translateX(-10%); opacity: 0.34; }
}

@keyframes cloudDriftReverse {
    0% { transform: translateX(9%); opacity: 0.3; }
    50% { transform: translateX(-9%); opacity: 0.62; }
    100% { transform: translateX(9%); opacity: 0.3; }
}

@keyframes cueBounce {
    0%, 100% { transform: translateY(0); opacity: 0.82; }
    50% { transform: translateY(6px); opacity: 1; }
}

@keyframes floatSpark {
    0%, 100% { transform: translateY(0) scale(0.92); opacity: 0.55; }
    50% { transform: translateY(-9px) scale(1.08); opacity: 0.95; }
}

@keyframes auraSpin {
    to { transform: rotate(360deg); }
}

@keyframes glowBreath {
    0%, 100% {
        transform: scale(0.94);
        box-shadow: 0 0 24px rgba(111, 168, 214, 0.38), 0 0 54px rgba(229, 230, 250, 0.55);
    }
    50% {
        transform: scale(1.06);
        box-shadow: 0 0 40px rgba(111, 168, 214, 0.62), 0 0 78px rgba(169, 211, 245, 0.72);
    }
}

@keyframes mistShimmer {
    0% { transform: translateX(-100%); }
    100% { transform: translateX(100%); }
}

@keyframes badgePop {
    from { opacity: 0; transform: scale(0.84); }
    to { opacity: 1; transform: scale(1); }
}

/* =========================================================
   FULL-SCREEN CINEMATIC ALPINE HERO (FRONT PAGE)
   ========================================================= */
.lumora-hero-full {
    position: relative;
    overflow: hidden;
    width: 100vw;
    margin-left: calc(50% - 50vw);
    min-height: 96vh;
    min-height: 96svh;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 5.75rem clamp(1.25rem, 5vw, 4.2rem) 2.2rem clamp(1.25rem, 5vw, 4.2rem);
    box-sizing: border-box;
    background: linear-gradient(180deg, #CBE5FB 0%, #EFF7FF 52%, #E5E6FA 100%);
    margin-bottom: 2.2rem;
}

.lumora-hero-bg {
    position: absolute;
    inset: -3%;
    background-size: cover;
    background-position: center bottom;
    animation: alpineParallax 30s ease-in-out infinite;
    z-index: 0;
}

/* Soft morning sky & mist veil ensuring crisp typography contrast */
.lumora-hero-veil {
    position: absolute;
    inset: 0;
    background:
        radial-gradient(ellipse 65% 42% at 50% 42%, rgba(255, 255, 255, 0.42), transparent 72%),
        linear-gradient(180deg,
            rgba(239, 247, 255, 0.56) 0%,
            rgba(239, 247, 255, 0.24) 36%,
            rgba(229, 230, 250, 0.14) 68%,
            rgba(239, 247, 255, 0.88) 96%,
            #EFF7FF 100%);
    z-index: 1;
    pointer-events: none;
}

/* Drifting atmospheric clouds */
.hero-cloud {
    position: absolute;
    border-radius: 999px;
    background: radial-gradient(ellipse at center, rgba(255, 255, 255, 0.84) 0%, rgba(255, 255, 255, 0) 70%);
    pointer-events: none;
    z-index: 2;
}

.hero-cloud.c1 { top: 14%; left: 3%; width: 380px; height: 96px; animation: cloudDrift 26s ease-in-out infinite; }
.hero-cloud.c2 { top: 28%; right: 2%; width: 420px; height: 112px; animation: cloudDriftReverse 32s ease-in-out infinite; }
.hero-cloud.c3 { bottom: 20%; left: 26%; width: 520px; height: 118px; animation: cloudDrift 38s ease-in-out infinite; }

.hero-spark {
    position: absolute;
    z-index: 3;
    pointer-events: none;
    color: rgba(255, 255, 255, 0.94);
    text-shadow: 0 3px 14px rgba(78, 134, 184, 0.45);
    animation: floatSpark 5.8s ease-in-out infinite;
}

.hero-spark.s1 { top: 24%; right: 16%; font-size: 1.25rem; }
.hero-spark.s2 { top: 38%; left: 12%; font-size: 1rem; animation-delay: 1.6s; }
.hero-spark.s3 { bottom: 32%; right: 24%; font-size: 0.9rem; animation-delay: 2.8s; }

/* Fixed frosted-glass top navigation bar (above Streamlit header layer) */
.lumora-nav {
    position: fixed;
    top: 0.82rem;
    left: 50%;
    transform: translateX(-50%);
    z-index: 1000010 !important;
    pointer-events: auto !important;
    width: min(calc(100vw - 1.8rem), 1120px);
    box-sizing: border-box;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.46rem 0.72rem 0.46rem 0.95rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.78);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border: 1px solid rgba(255, 255, 255, 0.95);
    box-shadow: 0 12px 34px rgba(45, 72, 99, 0.12);
    transition: background 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
}

.lumora-nav.is-scrolled {
    background: rgba(255, 255, 255, 0.9);
    border-color: rgba(169, 211, 245, 0.68);
    box-shadow: 0 16px 40px rgba(45, 72, 99, 0.15);
}

.lumora-brand-btn {
    display: inline-flex;
    align-items: center;
    gap: 0.56rem;
    border: none;
    background: transparent;
    padding: 0.22rem 0.35rem;
    border-radius: 999px;
    cursor: pointer;
    transition: transform 0.18s ease, opacity 0.18s ease;
}

.lumora-brand-btn:hover {
    transform: translateY(-1px);
    opacity: 0.92;
}

.lumora-brand-name {
    font-family: var(--font-display);
    font-weight: 600;
    font-size: 1.04rem;
    letter-spacing: 0.04em;
    color: var(--ink-strong);
    white-space: nowrap;
}

.lumora-nav-links {
    display: flex;
    align-items: center;
    gap: 0.34rem;
    padding: 0.2rem;
    border-radius: 999px;
    background: rgba(220, 238, 255, 0.42);
    border: 1px solid rgba(169, 211, 245, 0.34);
}

.lumora-nav-btn {
    position: relative;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    appearance: none;
    border: 1px solid transparent;
    background: transparent;
    color: var(--ink-strong) !important;
    text-decoration: none !important;
    font-family: var(--font-ui);
    font-size: 0.85rem;
    font-weight: 600;
    letter-spacing: 0.01em;
    padding: 0.4rem 1.05rem;
    border-radius: 999px;
    cursor: pointer;
    white-space: nowrap;
    transition: transform 0.2s ease, background 0.22s ease, color 0.22s ease,
                box-shadow 0.22s ease, border-color 0.22s ease;
}

.lumora-nav-btn:hover {
    background: rgba(255, 255, 255, 0.85);
    color: var(--ocean-deep) !important;
    transform: translateY(-1px);
    box-shadow: 0 4px 14px rgba(78, 134, 184, 0.14);
}

.lumora-nav-btn.is-active {
    background: linear-gradient(135deg, #528FC2 0%, #447EB0 58%, #778AD0 100%);
    color: #FFFFFF !important;
    border-color: transparent;
    box-shadow: 0 6px 18px rgba(68, 126, 176, 0.34);
}

.lumora-nav-btn.is-active::after {
    content: "";
    position: absolute;
    left: 50%;
    bottom: 4px;
    transform: translateX(-50%);
    width: 14px;
    height: 2.5px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.86);
}

/* Scroll offset protection so headings are never hidden behind fixed nav */
#top,
#create-workspace,
#visual-styles,
#gallery-section {
    scroll-margin-top: 102px !important;
}

/* Floating Back-to-Top button */
.lumora-back-top {
    position: fixed;
    right: 1.35rem;
    bottom: 1.35rem;
    z-index: 1000005 !important;
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.56rem 0.96rem;
    border-radius: 999px;
    border: 1px solid rgba(169, 211, 245, 0.78);
    background: rgba(255, 255, 255, 0.86);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    color: var(--ink-strong);
    font-family: var(--font-ui);
    font-size: 0.8rem;
    font-weight: 600;
    box-shadow: 0 10px 28px rgba(45, 72, 99, 0.14);
    cursor: pointer;
    opacity: 0;
    transform: translateY(14px);
    pointer-events: none;
    transition: opacity 0.25s ease, transform 0.25s ease, background 0.2s ease,
                border-color 0.2s ease, box-shadow 0.2s ease;
}

.lumora-back-top.is-visible {
    opacity: 1;
    transform: translateY(0);
    pointer-events: auto;
}

.lumora-back-top:hover {
    background: #FFFFFF;
    border-color: var(--ocean-deep);
    color: var(--ocean-deep);
    box-shadow: 0 14px 34px rgba(78, 134, 184, 0.22);
    transform: translateY(-2px);
}

.lumora-cta-hero,
.lumora-scroll-cue {
    border: none;
    font-family: var(--font-ui);
    cursor: pointer;
}

.lumora-scroll-cue {
    background: transparent;
}

.lumora-nav-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.38rem;
    padding: 0.3rem 0.78rem;
    border-radius: 999px;
    background: linear-gradient(135deg, rgba(220, 238, 255, 0.94), rgba(229, 230, 250, 0.94));
    border: 1px solid rgba(111, 168, 214, 0.38);
    font-family: var(--font-mono);
    font-size: 0.67rem;
    font-weight: 600;
    letter-spacing: 0.04em;
    color: var(--ink-strong);
    white-space: nowrap;
}

.status-dot-alpine {
    width: 7px;
    height: 7px;
    border-radius: 999px;
    background: var(--ocean-deep);
}

/* Centerpiece cinematic headline */
.lumora-hero-center {
    position: relative;
    z-index: 4;
    text-align: center;
    max-width: 780px;
    margin: auto;
    padding: 2rem 0.5rem;
}

.lumora-tagline-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.38rem 1.05rem;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.78);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.96);
    font-size: 0.8rem;
    font-weight: 600;
    letter-spacing: 0.025em;
    color: var(--ink-strong);
    margin-bottom: 1.35rem;
    box-shadow: 0 6px 20px rgba(45, 72, 99, 0.08);
}

.lumora-hero-title {
    font-family: var(--font-display);
    font-size: clamp(2.65rem, 5.8vw, 4.7rem);
    font-weight: 500;
    line-height: 1.04;
    letter-spacing: -0.028em;
    color: #182C40;
    margin: 0 0 1rem 0;
    text-shadow: 0 8px 34px rgba(255, 255, 255, 0.92);
}

.lumora-hero-subtitle {
    font-size: clamp(1.02rem, 1.55vw, 1.2rem);
    line-height: 1.62;
    color: #29425B;
    max-width: 600px;
    margin: 0 auto 2.15rem auto;
    font-weight: 500;
    text-shadow: 0 3px 18px rgba(255, 255, 255, 0.9);
}

.lumora-cta-hero {
    display: inline-flex;
    align-items: center;
    gap: 0.55rem;
    padding: 0.96rem 2.25rem;
    border-radius: 999px;
    background: linear-gradient(135deg, #528FC2 0%, #447EB0 56%, #7C91D4 100%);
    color: #FFFFFF !important;
    text-decoration: none !important;
    font-weight: 600;
    font-size: 0.98rem;
    letter-spacing: 0.015em;
    box-shadow: 0 14px 34px rgba(68, 126, 176, 0.42);
    transition: transform 0.22s ease, box-shadow 0.22s ease, filter 0.22s ease;
}

.lumora-cta-hero:hover {
    transform: translateY(-2px);
    box-shadow: 0 20px 44px rgba(68, 126, 176, 0.54);
    filter: brightness(1.04);
}

/* Swipe up / scroll downward cue */
.lumora-scroll-cue {
    position: relative;
    z-index: 4;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 0.22rem;
    text-decoration: none !important;
    color: var(--ink-strong) !important;
    font-size: 0.78rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    margin: 0 auto;
    padding: 0.3rem 0.9rem;
    animation: cueBounce 2.6s ease-in-out infinite;
}

.scroll-cue-arrow {
    font-size: 1.15rem;
    line-height: 1;
    color: var(--ocean-deep);
}

/* =========================================================
   SECTION HEADINGS
   ========================================================= */
.lumora-section-head {
    text-align: left;
    margin: 0.2rem 0 0.75rem 0;
}

.lumora-section-head.centered {
    text-align: center;
    max-width: 680px;
    margin: 0.4rem auto 1.25rem auto;
}

.lumora-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.38rem;
    font-family: var(--font-mono);
    font-size: 0.67rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: var(--ocean-deep);
    padding: 0.25rem 0.72rem;
    border-radius: 999px;
    background: rgba(220, 238, 255, 0.92);
    border: 1px solid rgba(111, 168, 214, 0.35);
    margin-bottom: 0.45rem;
}

.lumora-section-title {
    font-family: var(--font-display);
    font-size: clamp(1.5rem, 2.5vw, 2.05rem);
    font-weight: 500;
    letter-spacing: -0.02em;
    color: var(--ink-strong);
    line-height: 1.15;
    margin: 0;
}

.lumora-section-desc {
    font-size: 0.92rem;
    color: var(--slate-soft);
    line-height: 1.55;
    margin: 0.3rem 0 0 0;
}

.workspace-step-label {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    margin: 0.25rem 0 0.4rem 0;
}

.step-num-pill {
    font-family: var(--font-mono);
    font-size: 0.66rem;
    font-weight: 600;
    color: var(--ocean-deep);
    background: var(--glacier-blue);
    border: 1px solid rgba(111, 168, 214, 0.35);
    padding: 0.16rem 0.52rem;
    border-radius: 999px;
}

.step-name-text {
    font-family: var(--font-display);
    font-size: 1.18rem;
    font-weight: 600;
    color: var(--ink-strong);
}

/* =========================================================
   FROSTED GLASS WORKSPACE CONTAINERS
   ========================================================= */
div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 24px !important;
    border: 1px solid rgba(255, 255, 255, 0.96) !important;
    background: rgba(255, 255, 255, 0.72) !important;
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    box-shadow: var(--shadow-soft) !important;
    padding: 0.6rem 0.78rem;
}

div[data-testid="stColumn"] [data-testid="stVerticalBlock"] {
    gap: 0.48rem;
}

/* =========================================================
   VISUAL STYLE CARDS (ATTRACTIVE, BALANCED, NOT OVERSIZED)
   ========================================================= */
.style-card {
    box-sizing: border-box;
    position: relative;
    display: flex;
    flex-direction: column;
    width: 100%;
    height: 172px;
    border-radius: 18px;
    background: rgba(255, 255, 255, 0.92);
    border: 1.5px solid rgba(196, 224, 248, 0.95);
    box-shadow: 0 8px 22px rgba(45, 72, 99, 0.07);
    overflow: hidden;
    transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1),
                box-shadow 0.24s ease,
                border-color 0.22s ease;
}

.style-card:hover {
    transform: translateY(-3px);
    border-color: var(--sky-blue);
    box-shadow: 0 16px 34px rgba(78, 134, 184, 0.19);
}

.style-card:hover .style-card-img {
    transform: scale(1.06);
}

.style-card.selected {
    border-color: var(--ocean-deep);
    background: #FFFFFF;
    box-shadow: 0 0 0 3px rgba(169, 211, 245, 0.62),
                0 14px 32px rgba(78, 134, 184, 0.24);
}

.style-card-media {
    position: relative;
    width: 100%;
    height: 98px;
    overflow: hidden;
    flex-shrink: 0;
    background: linear-gradient(135deg, #DCEEFF 0%, #E5E6FA 100%);
}

.style-card-img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform 0.4s ease;
}

.style-selected-pill {
    position: absolute;
    top: 8px;
    right: 8px;
    padding: 0.18rem 0.54rem;
    border-radius: 999px;
    background: var(--ocean-deep);
    color: #FFFFFF;
    font-family: var(--font-mono);
    font-size: 0.6rem;
    font-weight: 600;
    letter-spacing: 0.05em;
    box-shadow: 0 4px 12px rgba(30, 51, 72, 0.26);
    animation: badgePop 0.22s ease-out;
}

.style-card-body {
    padding: 0.54rem 0.72rem 0.6rem 0.72rem;
    display: flex;
    flex-direction: column;
    flex: 1;
    justify-content: center;
}

.style-name {
    font-weight: 700;
    font-size: 0.88rem;
    color: var(--ink-strong);
    line-height: 1.2;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}

.style-desc {
    font-size: 0.72rem;
    color: var(--slate-soft);
    margin-top: 0.14rem;
    line-height: 1.28;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}

.style-row-spacer {
    height: 0.5rem;
}

/* Active summary chips near Generate */
.active-summary-bar {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.42rem;
}

.summary-chip {
    display: inline-flex;
    align-items: center;
    padding: 0.24rem 0.66rem;
    border-radius: 999px;
    background: rgba(220, 238, 255, 0.9);
    border: 1px solid rgba(111, 168, 214, 0.34);
    font-family: var(--font-mono);
    font-size: 0.68rem;
    font-weight: 600;
    color: var(--ink-strong);
}

.summary-chip.lavender {
    background: rgba(229, 230, 250, 0.94);
    border-color: rgba(138, 145, 206, 0.42);
}

/* =========================================================
   INPUTS, TABS, EXPANDERS & BUTTONS
   ========================================================= */
.stTextArea textarea,
.stTextInput input,
.stNumberInput input {
    background: rgba(255, 255, 255, 0.96) !important;
    border: 1.5px solid rgba(139, 190, 232, 0.68) !important;
    border-radius: 16px !important;
    color: var(--ink-strong) !important;
    font-family: var(--font-ui) !important;
    font-size: 0.96rem !important;
    line-height: 1.56 !important;
    padding: 0.8rem 1rem !important;
    transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
}

.stTextArea textarea::placeholder,
.stTextInput input::placeholder {
    color: #6B839B !important;
}

.stTextArea textarea:focus,
.stTextInput input:focus {
    background: #FFFFFF !important;
    border-color: var(--ocean-deep) !important;
    box-shadow: 0 0 0 3.5px rgba(169, 211, 245, 0.48) !important;
}

.stSelectbox > div > div {
    background: rgba(255, 255, 255, 0.95) !important;
    border: 1.5px solid rgba(169, 211, 245, 0.65) !important;
    border-radius: 12px !important;
    color: var(--ink-strong) !important;
}

div[data-testid="stExpander"] {
    border-radius: 16px !important;
    border: 1px solid rgba(169, 211, 245, 0.5) !important;
    background: rgba(255, 255, 255, 0.78) !important;
}

div[data-testid="stTabs"] button[role="tab"] {
    font-family: var(--font-ui) !important;
    font-weight: 600 !important;
    font-size: 0.92rem !important;
    color: var(--slate-soft) !important;
    padding: 0.55rem 1.25rem !important;
    border-radius: 999px !important;
}

div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
    color: var(--ink-strong) !important;
    background: rgba(220, 238, 255, 0.85) !important;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 999px !important;
    font-family: var(--font-ui) !important;
    font-weight: 600 !important;
    font-size: 0.83rem !important;
    min-height: 2.38rem !important;
    padding: 0.4rem 0.96rem !important;
    border: 1.5px solid rgba(139, 190, 232, 0.72) !important;
    background: rgba(255, 255, 255, 0.92) !important;
    color: var(--ink-strong) !important;
    box-shadow: 0 4px 14px rgba(45, 72, 99, 0.06) !important;
    transition: transform 0.16s ease, background 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease !important;
}

.stButton > button p,
.stDownloadButton > button p {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    margin: 0;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    transform: translateY(-1px);
    background: #FFFFFF !important;
    border-color: var(--ocean-deep) !important;
    box-shadow: 0 9px 22px rgba(78, 134, 184, 0.18) !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #528FC2 0%, #447EB0 58%, #778AD0 100%) !important;
    border: none !important;
    color: #FFFFFF !important;
    box-shadow: 0 8px 24px rgba(68, 126, 176, 0.36) !important;
}

.stButton > button[kind="primary"]:hover {
    box-shadow: 0 13px 30px rgba(68, 126, 176, 0.48) !important;
    filter: brightness(1.04);
}

/* =========================================================
   LOADING STATE (LUMINOUS BLUE GLOW)
   ========================================================= */
.lumora-loader {
    position: relative;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 2.8rem 1.5rem;
    border-radius: 24px;
    background:
        radial-gradient(circle at 50% 42%, rgba(220, 238, 255, 0.9) 0%, rgba(255, 255, 255, 0.95) 62%),
        linear-gradient(135deg, #EFF7FF, #E5E6FA);
    border: 1.5px solid rgba(139, 190, 232, 0.72);
    box-shadow: 0 0 0 6px rgba(220, 238, 255, 0.45),
                0 18px 46px rgba(78, 134, 184, 0.22);
    text-align: center;
    margin: 0.5rem 0 0.85rem 0;
}

.lumora-loader::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(105deg, transparent 32%, rgba(255, 255, 255, 0.7) 50%, transparent 68%);
    animation: mistShimmer 2.2s infinite;
    pointer-events: none;
}

.loader-aura {
    position: relative;
    width: 66px;
    height: 66px;
    margin-bottom: 1rem;
}

.loader-ring-outer {
    position: absolute;
    inset: 0;
    border-radius: 999px;
    border: 2.5px solid rgba(169, 211, 245, 0.45);
    border-top-color: var(--ocean-deep);
    border-right-color: #8896D6;
    animation: auraSpin 1.15s linear infinite;
}

.loader-core-glow {
    position: absolute;
    inset: 14px;
    border-radius: 999px;
    background: radial-gradient(circle, #FFFFFF 0%, #A9D3F5 55%, #5C98CA 100%);
    animation: glowBreath 2s ease-in-out infinite;
}

.loader-title {
    font-family: var(--font-display);
    font-size: 1.32rem;
    font-weight: 600;
    color: var(--ink-strong);
    margin-bottom: 0.26rem;
}

.loader-sub {
    font-size: 0.88rem;
    color: var(--slate-soft);
}

/* =========================================================
   PREVIEW SHOWCASE & PROMPT CARDS
   ========================================================= */
.badge-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.42rem;
    margin-bottom: 0.75rem;
}

.status-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.34rem;
    padding: 0.26rem 0.68rem;
    border-radius: 999px;
    font-family: var(--font-mono);
    font-size: 0.66rem;
    font-weight: 600;
    background: rgba(220, 238, 255, 0.88);
    border: 1px solid rgba(111, 168, 214, 0.42);
    color: var(--ink-strong);
}

.status-pill.lavender {
    background: rgba(229, 230, 250, 0.92);
    border-color: rgba(138, 145, 206, 0.45);
}

.prompt-glass-card {
    border-radius: 16px;
    padding: 0.88rem 1.05rem;
    background: rgba(239, 247, 255, 0.84);
    border: 1px solid rgba(169, 211, 245, 0.55);
    margin-bottom: 0.62rem;
}

.prompt-glass-label {
    font-family: var(--font-mono);
    font-size: 0.62rem;
    font-weight: 600;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--ocean-deep);
    margin-bottom: 0.28rem;
}

.prompt-glass-text {
    font-size: 0.89rem;
    line-height: 1.56;
    color: var(--ink-strong);
}

.meta-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.46rem;
    margin-bottom: 0.78rem;
}

.meta-tile {
    padding: 0.5rem 0.74rem;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid rgba(196, 224, 248, 0.88);
}

.meta-tile-label {
    font-family: var(--font-mono);
    font-size: 0.6rem;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--slate-muted);
}

.meta-tile-value {
    font-size: 0.82rem;
    font-weight: 700;
    color: var(--ink-strong);
    margin-top: 0.1rem;
    word-break: break-word;
}

.empty-canvas-alpine {
    border-radius: 22px;
    padding: 2.2rem 1.5rem;
    text-align: center;
    background:
        radial-gradient(circle at 50% 0%, rgba(220, 238, 255, 0.72), transparent 58%),
        rgba(255, 255, 255, 0.76);
    border: 1.5px dashed rgba(139, 190, 232, 0.75);
}

.empty-icon-alpine { font-size: 1.65rem; color: var(--ocean-deep); margin-bottom: 0.4rem; }
.empty-title-alpine { font-family: var(--font-display); font-size: 1.24rem; font-weight: 600; color: var(--ink-strong); margin-bottom: 0.24rem; }
.empty-text-alpine { color: var(--slate-soft); font-size: 0.88rem; max-width: 460px; margin: 0 auto; line-height: 1.55; }

div[data-testid="stImage"] img {
    border-radius: 18px !important;
    border: 1px solid rgba(255, 255, 255, 0.95) !important;
    box-shadow: 0 14px 36px rgba(45, 72, 99, 0.13) !important;
}

/* =========================================================
   GALLERY & HISTORY CARDS
   ========================================================= */
.gallery-card-frame {
    position: relative;
    border-radius: 18px;
    overflow: hidden;
    background: #FFFFFF;
    border: 1px solid rgba(196, 224, 248, 0.9);
    box-shadow: 0 10px 26px rgba(45, 72, 99, 0.08);
    transition: transform 0.24s ease, box-shadow 0.24s ease;
}

.gallery-card-frame:hover {
    transform: translateY(-3px);
    box-shadow: 0 18px 40px rgba(78, 134, 184, 0.2);
}

.gallery-card-frame img {
    width: 100%;
    display: block;
    transition: transform 0.4s ease;
}

.gallery-card-frame:hover img {
    transform: scale(1.035);
}

.gallery-card-overlay { padding: 0.7rem 0.86rem; background: #FFFFFF; }
.gallery-meta-top { display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; margin-bottom: 0.26rem; }
.gallery-style-pill { font-family: var(--font-mono); font-size: 0.62rem; font-weight: 600; letter-spacing: 0.05em; text-transform: uppercase; padding: 0.16rem 0.52rem; border-radius: 999px; background: var(--glacier-blue); color: var(--ink-strong); }
.gallery-fav-badge { color: #C95B81; font-size: 0.85rem; }
.gallery-time { font-family: var(--font-mono); font-size: 0.62rem; color: var(--slate-muted); }
.gallery-prompt-excerpt { font-size: 0.78rem; color: var(--slate-soft); line-height: 1.4; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }

.history-row-meta { display: flex; align-items: center; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.35rem; }
.history-idea-title { font-weight: 700; font-size: 0.94rem; color: var(--ink-strong); margin-bottom: 0.22rem; }
.history-prompt-body { font-size: 0.83rem; color: var(--slate-soft); line-height: 1.48; }

.lumora-footer {
    text-align: center;
    color: var(--slate-muted);
    font-size: 0.78rem;
    margin-top: 2.8rem;
    padding-top: 1.15rem;
    border-top: 1px solid rgba(169, 211, 245, 0.42);
}

/* =========================================================
   QUOTA & RATE-LIMIT NOTIFICATION CARD
   ========================================================= */
.quota-notice-card {
    border-radius: 22px;
    padding: 1.25rem 1.4rem;
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.94) 0%, rgba(239, 247, 255, 0.92) 60%, rgba(229, 230, 250, 0.85) 100%);
    border: 1.5px solid rgba(169, 211, 245, 0.82);
    box-shadow: 0 12px 32px rgba(45, 72, 99, 0.10);
    margin: 0.4rem 0 1rem 0;
}

.quota-notice-card.zero_quota,
.quota-notice-card.billing {
    border-color: rgba(209, 146, 168, 0.65);
    background: linear-gradient(145deg, rgba(255, 255, 255, 0.96) 0%, rgba(253, 245, 248, 0.92) 55%, rgba(239, 247, 255, 0.9) 100%);
}

.quota-notice-card.rate_limit,
.quota-notice-card.daily_limit,
.quota-notice-card.unavailable {
    border-color: rgba(111, 168, 214, 0.78);
}

.quota-notice-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 0.55rem;
}

.quota-badge-group {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.4rem;
}

.quota-cat-badge {
    font-family: var(--font-mono);
    font-size: 0.65rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.24rem 0.66rem;
    border-radius: 999px;
    background: rgba(220, 238, 255, 0.92);
    color: var(--ocean-deep);
    border: 1px solid rgba(111, 168, 214, 0.4);
}

.quota-cat-badge.warn {
    background: rgba(250, 230, 238, 0.95);
    color: #8F3D5E;
    border-color: rgba(209, 146, 168, 0.55);
}

.quota-countdown-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.36rem;
    padding: 0.28rem 0.78rem;
    border-radius: 999px;
    background: #FFFFFF;
    border: 1px solid rgba(111, 168, 214, 0.58);
    font-family: var(--font-mono);
    font-size: 0.72rem;
    font-weight: 600;
    color: var(--ink-strong);
    box-shadow: 0 4px 12px rgba(45, 72, 99, 0.08);
}

.quota-title {
    font-family: var(--font-display);
    font-size: 1.2rem;
    font-weight: 600;
    color: var(--ink-strong);
    margin: 0 0 0.28rem 0;
}

.quota-summary {
    font-size: 0.9rem;
    line-height: 1.54;
    color: var(--slate-blue);
    margin: 0 0 0.55rem 0;
}

.quota-guidance {
    font-size: 0.84rem;
    line-height: 1.5;
    color: var(--slate-soft);
    padding: 0.6rem 0.85rem;
    border-radius: 12px;
    background: rgba(255, 255, 255, 0.76);
    border: 1px solid rgba(196, 224, 248, 0.72);
    margin-bottom: 0.6rem;
}

.quota-metrics-list {
    display: grid;
    grid-template-columns: 1fr;
    gap: 0.34rem;
    margin: 0.45rem 0 0.65rem 0;
}

.quota-metric-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.4rem;
    padding: 0.4rem 0.7rem;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.84);
    border: 1px solid rgba(208, 227, 245, 0.78);
    font-family: var(--font-mono);
    font-size: 0.68rem;
    color: var(--ink-strong);
}

.quota-metric-limit {
    padding: 0.12rem 0.48rem;
    border-radius: 999px;
    background: rgba(220, 238, 255, 0.85);
    color: var(--ocean-deep);
    font-weight: 600;
}

.quota-metric-limit.zero {
    background: rgba(250, 230, 238, 0.96);
    color: #8F3D5E;
}

.quota-links {
    display: flex;
    flex-wrap: wrap;
    gap: 0.55rem;
    margin-top: 0.35rem;
}

.quota-link-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.32rem;
    padding: 0.3rem 0.8rem;
    border-radius: 999px;
    background: #FFFFFF;
    border: 1px solid rgba(139, 190, 232, 0.72);
    color: var(--ocean-deep) !important;
    text-decoration: none !important;
    font-size: 0.78rem;
    font-weight: 600;
}

.quota-link-pill:hover {
    border-color: var(--ocean-deep);
    background: var(--ice-blue);
}

/* Reduced motion accessibility */
@media (prefers-reduced-motion: reduce) {
    .lumora-hero-bg,
    .hero-cloud,
    .hero-spark,
    .lumora-scroll-cue,
    .loader-ring-outer,
    .loader-core-glow,
    .lumora-loader::after {
        animation: none !important;
    }
    html { scroll-behavior: auto; }
}

/* Responsive breakpoints */
@media (max-width: 1024px) {
    .block-container { padding: 0 1.2rem 3rem 1.2rem; }
    .style-card { height: 164px; }
    .style-card-media { height: 90px; }
}

@media (max-width: 768px) {
    .block-container { padding: 0 0.85rem 2.4rem 0.85rem; }
    .lumora-hero-full { min-height: 94svh; padding: 5.2rem 1rem 1.8rem 1rem; }
    .lumora-nav { width: calc(100vw - 1.1rem); padding: 0.38rem 0.5rem 0.38rem 0.7rem; gap: 0.4rem; }
    .lumora-brand-name { font-size: 0.92rem; }
    .lumora-nav-links { gap: 0.16rem; padding: 0.15rem; }
    .lumora-nav-btn { font-size: 0.78rem; padding: 0.34rem 0.72rem; }
    .lumora-nav-badge { display: none; }
    .lumora-hero-title { font-size: 2.25rem; }
    .lumora-back-top { right: 0.9rem; bottom: 0.9rem; padding: 0.48rem 0.82rem; font-size: 0.76rem; }
    .style-card { height: 158px; }
    .style-card-media { height: 86px; }
    .meta-grid { grid-template-columns: 1fr; }
}
</style>
"""


def _logo_svg(size: int = 28) -> str:
    """Return a clean inline SVG mountain-spark logo mark for LUMORA AI."""
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 36 36" fill="none" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<rect width="36" height="36" rx="11" fill="url(#lumoraGrad)"/>'
        '<path d="M8 25L15.2 13.8L19.6 20.4L22.8 16L28 25H8Z" '
        'fill="rgba(255,255,255,0.95)"/>'
        '<path d="M24.8 9.2L25.6 11.4L27.8 12.2L25.6 13L24.8 15.2L24 13L21.8 12.2L24 11.4L24.8 9.2Z" '
        'fill="rgba(255,255,255,0.98)"/>'
        '<defs><linearGradient id="lumoraGrad" x1="0" y1="0" x2="36" y2="36">'
        '<stop offset="0%" stop-color="#528FC2"/>'
        '<stop offset="55%" stop-color="#8BBCE8"/>'
        '<stop offset="100%" stop-color="#A8B1E4"/>'
        '</linearGradient></defs></svg>'
    )


def compact_html(markup: str) -> str:
    """Collapse indentation and blank lines so HTML renders cleanly without whitespace quirks."""
    return "".join(line.strip() for line in markup.splitlines() if line.strip())


def render_html_block(markup: str) -> None:
    """Render raw HTML safely inside Streamlit without Markdown parsing bugs."""
    st.html(compact_html(markup))


SCROLL_NAV_SCRIPT = """
<script>
(function () {
    const NAV_OFFSET_FALLBACK = 96;
    const SECTIONS = ['create-workspace', 'visual-styles', 'gallery-section'];

    function getScrollContainer() {
        const candidates = [
            document.querySelector('section[data-testid="stMain"]'),
            document.querySelector('div[data-testid="stAppViewContainer"]'),
            document.querySelector('section.main'),
            document.scrollingElement,
            document.documentElement
        ];
        for (const el of candidates) {
            if (el && el.scrollHeight > el.clientHeight + 20) {
                return el;
            }
        }
        return window;
    }

    function getScrollTop(container) {
        if (!container || container === window) {
            return window.scrollY || document.documentElement.scrollTop || 0;
        }
        return container.scrollTop || 0;
    }

    function getNavHeight() {
        const nav = document.querySelector('.lumora-nav');
        if (!nav) return NAV_OFFSET_FALLBACK;
        const rect = nav.getBoundingClientRect();
        return Math.ceil(Math.max(rect.bottom, 64) + 20);
    }

    function setActiveNav(targetId) {
        document.querySelectorAll('.lumora-nav-btn[data-scroll-target]').forEach((btn) => {
            const isMatch = btn.getAttribute('data-scroll-target') === targetId;
            btn.classList.toggle('is-active', isMatch);
            btn.setAttribute('aria-current', isMatch ? 'true' : 'false');
        });
    }

    function openGalleryTabIfNeeded() {
        const tabs = document.querySelectorAll('div[data-testid="stTabs"] button[role="tab"]');
        for (const tab of tabs) {
            const label = (tab.textContent || '').trim();
            if (label.startsWith('Gallery')) {
                if (tab.getAttribute('aria-selected') !== 'true') {
                    tab.click();
                }
                break;
            }
        }
    }

    function scrollToSection(targetId) {
        const prefersReduced = window.matchMedia &&
            window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const behavior = prefersReduced ? 'auto' : 'smooth';

        if (targetId === 'top') {
            const container = getScrollContainer();
            if (container === window) {
                window.scrollTo({ top: 0, behavior });
            } else {
                container.scrollTo({ top: 0, behavior });
            }
            window.scrollTo({ top: 0, behavior });
            setActiveNav('');
            return;
        }

        if (targetId === 'gallery-section') {
            openGalleryTabIfNeeded();
        }

        const el = document.getElementById(targetId);
        if (!el) return;

        // Primary: native scrollIntoView respecting scroll-margin-top
        el.scrollIntoView({ behavior, block: 'start' });

        // Fine-tune offset against the fixed frosted nav bar once scroll settles
        window.setTimeout(() => {
            const navBottom = getNavHeight();
            const rect = el.getBoundingClientRect();
            const delta = rect.top - navBottom;
            if (Math.abs(delta) > 8) {
                const container = getScrollContainer();
                if (container === window) {
                    window.scrollBy({ top: delta, behavior });
                } else {
                    container.scrollBy({ top: delta, behavior });
                }
            }
        }, prefersReduced ? 0 : 320);

        setActiveNav(targetId);

        if (targetId === 'create-workspace') {
            window.setTimeout(() => {
                const promptBox = document.querySelector('textarea[placeholder*="Describe the world"]');
                if (promptBox) {
                    try { promptBox.focus({ preventScroll: true }); } catch (_) {}
                }
            }, prefersReduced ? 0 : 520);
        }
    }

    // Expose globally so any inline handler or rerun hook can invoke safely.
    window.__lumoraScrollTo = scrollToSection;

    function updateScrollSpy() {
        const container = getScrollContainer();
        const scrollTop = Math.max(
            getScrollTop(container),
            window.scrollY || document.documentElement.scrollTop || 0
        );

        const nav = document.querySelector('.lumora-nav');
        if (nav) {
            nav.classList.toggle('is-scrolled', scrollTop > 40);
        }

        const backTop = document.getElementById('lumora-back-top');
        if (backTop) {
            backTop.classList.toggle('is-visible', scrollTop > 320);
        }

        const triggerLine = getNavHeight() + 70;
        let current = '';
        for (const id of SECTIONS) {
            const el = document.getElementById(id);
            if (!el) continue;
            const rect = el.getBoundingClientRect();
            if (rect.top <= triggerLine) {
                current = id;
            }
        }
        setActiveNav(current);
    }

    function bindNavButtons() {
        document.querySelectorAll('[data-scroll-target]').forEach((el) => {
            if (el.dataset.lumoraBound === '1') return;
            el.dataset.lumoraBound = '1';
            el.addEventListener('click', (event) => {
                event.preventDefault();
                event.stopPropagation();
                const targetId = el.getAttribute('data-scroll-target');
                if (targetId) scrollToSection(targetId);
            });
        });
    }

    if (!window.__lumoraNavBound) {
        window.__lumoraNavBound = true;

        document.addEventListener('click', (event) => {
            const trigger = event.target && event.target.closest
                ? event.target.closest('[data-scroll-target]')
                : null;
            if (!trigger) return;
            const targetId = trigger.getAttribute('data-scroll-target');
            if (!targetId) return;
            event.preventDefault();
            scrollToSection(targetId);
        }, true);

        let ticking = false;
        const onScroll = () => {
            if (ticking) return;
            ticking = true;
            window.requestAnimationFrame(() => {
                updateScrollSpy();
                ticking = false;
            });
        };

        window.addEventListener('scroll', onScroll, { passive: true });
        document.addEventListener('scroll', onScroll, { passive: true, capture: true });
        window.addEventListener('resize', onScroll, { passive: true });
    }

    function promoteFixedChrome() {
        // Escape any Streamlit ancestor stacking context so fixed nav & back-top always receive clicks.
        const navs = Array.from(document.querySelectorAll('.lumora-nav'));
        if (navs.length > 0) {
            const latestNav = navs[navs.length - 1];
            document.querySelectorAll('body > .lumora-nav').forEach((old) => {
                if (old !== latestNav) old.remove();
            });
            if (latestNav.parentElement !== document.body) {
                document.body.appendChild(latestNav);
            }
        }
        const tops = Array.from(document.querySelectorAll('#lumora-back-top'));
        if (tops.length > 0) {
            const latestTop = tops[tops.length - 1];
            document.querySelectorAll('body > #lumora-back-top').forEach((old) => {
                if (old !== latestTop) old.remove();
            });
            if (latestTop.parentElement !== document.body) {
                document.body.appendChild(latestTop);
            }
        }
    }

    // Re-bind and promote after every Streamlit render / rerun.
    promoteFixedChrome();
    bindNavButtons();
    window.setTimeout(() => { promoteFixedChrome(); bindNavButtons(); updateScrollSpy(); }, 120);
    window.setTimeout(() => { promoteFixedChrome(); bindNavButtons(); updateScrollSpy(); }, 500);
})();
</script>
"""


def inject_studio_theme() -> None:
    """Inject LUMORA AI Alpine frosted-glass CSS and smooth-scroll navigation JS."""
    st.html(STUDIO_CSS)
    st.html(SCROLL_NAV_SCRIPT, unsafe_allow_javascript=True)


def render_hero(
    active_mode: str,
    hero_data_uri: str | None = None,
) -> None:
    """Render fixed frosted scroll-navigation bar, full-screen Alpine hero, and Back-to-Top."""
    bg_style = (
        f'background-image: url(\'{hero_data_uri}\');'
        if hero_data_uri
        else "background-image: linear-gradient(180deg, #A9D3F5 0%, #DCEEFF 55%, #E5E6FA 100%);"
    )
    render_html_block(
        f"""
        <nav class="lumora-nav" aria-label="Primary navigation">
            <a role="button" href="#top" class="lumora-brand-btn" data-scroll-target="top" aria-label="LUMORA AI back to top" style="text-decoration:none;">
                {_logo_svg(26)}
                <span class="lumora-brand-name">LUMORA AI</span>
            </a>
            <div class="lumora-nav-links" role="group" aria-label="Section navigation">
                <a role="button" href="#create-workspace" class="lumora-nav-btn" data-scroll-target="create-workspace">Create</a>
                <a role="button" href="#visual-styles" class="lumora-nav-btn" data-scroll-target="visual-styles">Styles</a>
                <a role="button" href="#gallery-section" class="lumora-nav-btn" data-scroll-target="gallery-section">Gallery</a>
            </div>
            <div class="lumora-nav-badge">
                <span class="status-dot-alpine"></span>
                <span>{html.escape(active_mode)} Studio</span>
            </div>
        </nav>
        <a role="button" href="#top" id="lumora-back-top" class="lumora-back-top" data-scroll-target="top" aria-label="Back to top" style="text-decoration:none;">
            ↑ Top
        </a>
        <section class="lumora-hero-full" id="top" aria-label="LUMORA AI landing hero">
            <div class="lumora-hero-bg" style="{bg_style}"></div>
            <div class="lumora-hero-veil"></div>
            <div class="hero-cloud c1" aria-hidden="true"></div>
            <div class="hero-cloud c2" aria-hidden="true"></div>
            <div class="hero-cloud c3" aria-hidden="true"></div>
            <div class="hero-spark s1" aria-hidden="true">✦</div>
            <div class="hero-spark s2" aria-hidden="true">✧</div>
            <div class="hero-spark s3" aria-hidden="true">✦</div>
            <div class="lumora-hero-center">
                <div class="lumora-tagline-pill">✦ Where imagination meets infinite horizons.</div>
                <h1 class="lumora-hero-title">Create Beyond Imagination.</h1>
                <p class="lumora-hero-subtitle">
                    Transform your simplest ideas into extraordinary visual experiences with AI.
                </p>
                <a role="button" href="#create-workspace" class="lumora-cta-hero" data-scroll-target="create-workspace">Start Creating ↓</a>
            </div>
            <a role="button" href="#create-workspace" class="lumora-scroll-cue" data-scroll-target="create-workspace" aria-label="Swipe up to create">
                <span>Swipe up to create</span>
                <span class="scroll-cue-arrow" aria-hidden="true">↓</span>
            </a>
        </section>
        """
    )


def render_section_header(
    step_label: str,
    title: str,
    caption: str = "",
    anchor_id: str | None = None,
    centered: bool = False,
) -> None:
    """Render an airy Alpine section heading."""
    id_attr = f' id="{html.escape(anchor_id)}"' if anchor_id else ""
    align_cls = " centered" if centered else ""
    caption_html = (
        f'<p class="lumora-section-desc">{html.escape(caption)}</p>' if caption else ""
    )
    render_html_block(
        f"""
        <div class="lumora-section-head{align_cls}"{id_attr}>
            <span class="lumora-eyebrow">{html.escape(step_label)}</span>
            <h2 class="lumora-section-title">{html.escape(title)}</h2>
            {caption_html}
        </div>
        """
    )


def render_step_heading(number: str, label: str, anchor_id: str | None = None) -> None:
    """Render a clean numbered step label inside the creative workspace."""
    id_attr = f' id="{html.escape(anchor_id)}"' if anchor_id else ""
    render_html_block(
        f"""
        <div class="workspace-step-label"{id_attr}>
            <span class="step-num-pill">{html.escape(number)}</span>
            <span class="step-name-text">{html.escape(label)}</span>
        </div>
        """
    )


def render_active_summary(
    style_name: str,
    width: int,
    height: int,
    num_images: int,
    image_provider: str,
) -> None:
    """Show the currently selected style and key settings beside Generate."""
    short_engine = (
        "HF FLUX.1"
        if "hugging face" in image_provider.lower()
        else image_provider
    )
    count_label = "1 image" if num_images == 1 else f"{num_images} images"
    render_html_block(
        f"""
        <div class="active-summary-bar" aria-label="Active generation settings">
            <span class="summary-chip lavender">✦ {html.escape(style_name)}</span>
            <span class="summary-chip">{width} × {height} px</span>
            <span class="summary-chip">{count_label}</span>
            <span class="summary-chip">{html.escape(short_engine)}</span>
        </div>
        """
    )


def render_style_card(
    style: VisualStyle,
    selected: bool,
    thumbnail_uri: str | None = None,
) -> None:
    """Render a balanced image-based style card with hover zoom & active indicator."""
    selected_cls = "selected" if selected else ""
    selected_pill = (
        '<span class="style-selected-pill">✓ SELECTED</span>' if selected else ""
    )
    safe_name = html.escape(style.name)
    safe_tagline = html.escape(style.tagline)

    if thumbnail_uri:
        media_inner = (
            f'<img class="style-card-img" src="{thumbnail_uri}" alt="{safe_name} visual style" />'
        )
    else:
        media_inner = (
            f'<div class="style-card-img" style="background: {style.gradient};"></div>'
        )

    render_html_block(
        f"""
        <div class="style-card {selected_cls}">
            <div class="style-card-media">
                {media_inner}
                {selected_pill}
            </div>
            <div class="style-card-body">
                <div class="style-name">{safe_name}</div>
                <div class="style-desc">{safe_tagline}</div>
            </div>
        </div>
        """
    )


def render_loading_panel(title: str, subtitle: str) -> str:
    """Return compacted HTML markup for the luminous blue loading state."""
    return compact_html(
        f"""
        <div class="lumora-loader" role="status" aria-live="polite">
            <div class="loader-aura">
                <div class="loader-ring-outer"></div>
                <div class="loader-core-glow"></div>
            </div>
            <div class="loader-title">{html.escape(title)}</div>
            <div class="loader-sub">{html.escape(subtitle)}</div>
        </div>
        """
    )


def render_preview_details(
    status_text: str,
    style_name: str,
    enhanced_prompt: str,
    original_idea: str,
    dimensions: str,
    seed: int,
    elapsed_seconds: float,
    provider: str,
) -> None:
    """Render status pills, original idea, enhanced prompt, and metadata."""
    render_html_block(
        f"""
        <div class="badge-row">
            <span class="status-pill">● {html.escape(status_text)}</span>
            <span class="status-pill lavender">✦ {html.escape(style_name)}</span>
        </div>
        <div class="prompt-glass-card">
            <div class="prompt-glass-label">Original Idea</div>
            <div class="prompt-glass-text">{html.escape(original_idea or "Custom prompt")}</div>
        </div>
        <div class="prompt-glass-card" style="background: rgba(255, 255, 255, 0.94);">
            <div class="prompt-glass-label">AI-Enhanced Prompt</div>
            <div class="prompt-glass-text">{html.escape(enhanced_prompt)}</div>
        </div>
        <div class="meta-grid">
            <div class="meta-tile">
                <div class="meta-tile-label">Resolution</div>
                <div class="meta-tile-value">{html.escape(dimensions)} px</div>
            </div>
            <div class="meta-tile">
                <div class="meta-tile-label">Render Time</div>
                <div class="meta-tile-value">{elapsed_seconds:.1f}s</div>
            </div>
            <div class="meta-tile">
                <div class="meta-tile-label">Seed</div>
                <div class="meta-tile-value">{seed}</div>
            </div>
            <div class="meta-tile">
                <div class="meta-tile-label">Engine</div>
                <div class="meta-tile-value">{html.escape(provider)}</div>
            </div>
        </div>
        """
    )


def render_empty_preview() -> None:
    """Render a calm empty state before the first artwork is generated."""
    render_html_block(
        """
        <div class="empty-canvas-alpine">
            <div class="empty-icon-alpine">✦</div>
            <div class="empty-title-alpine">Your horizon awaits</div>
            <p class="empty-text-alpine">
                Describe an idea, choose a visual style, and click <strong>Generate Artwork</strong>
                to watch your creation appear here.
            </p>
        </div>
        """
    )


def render_gallery_card(
    image_uri: str,
    style_name: str,
    created_at: str,
    enhanced_prompt: str,
    is_favourite: bool,
) -> None:
    """Render a Pinterest-inspired masonry gallery image card."""
    fav_html = '<span class="gallery-fav-badge" aria-label="Favourite">♥</span>' if is_favourite else ""
    render_html_block(
        f"""
        <div class="gallery-card-frame">
            <img src="{image_uri}" alt="{html.escape(style_name)} generated artwork" />
            <div class="gallery-card-overlay">
                <div class="gallery-meta-top">
                    <span class="gallery-style-pill">{html.escape(style_name)}</span>
                    <span>{fav_html} <span class="gallery-time">{html.escape(created_at)}</span></span>
                </div>
                <div class="gallery-prompt-excerpt">{html.escape(enhanced_prompt)}</div>
            </div>
        </div>
        """
    )


def render_history_card_meta(
    style_name: str,
    created_at: str,
    original_idea: str,
    enhanced_prompt: str,
    dimensions: str,
    seed: int,
    elapsed_seconds: float,
) -> None:
    """Render structured metadata details for a session history row."""
    render_html_block(
        f"""
        <div class="history-row-meta">
            <span class="gallery-style-pill">{html.escape(style_name)}</span>
            <span class="status-pill">{html.escape(dimensions)} px</span>
            <span class="status-pill lavender">Seed {seed}</span>
            <span class="gallery-time">{elapsed_seconds:.1f}s · {html.escape(created_at)}</span>
        </div>
        <div class="history-idea-title">{html.escape(original_idea)}</div>
        <div class="history-prompt-body">{html.escape(enhanced_prompt)}</div>
        """
    )


def render_quota_error_card(info: object, remaining_seconds: int | None = None) -> None:
    """Render a clean Alpine diagnostic card for image-generation & quota errors.

    Shows exact HTTP status, category badge, model name, extracted quota metrics,
    actionable guidance, and a live ticking countdown for temporary rate limits.
    Never displays a raw traceback.
    """
    category = str(getattr(info, "category", "unknown"))
    title = str(getattr(info, "title", "Image Generation Error"))
    summary = str(getattr(info, "summary", "Could not generate image."))
    guidance = str(getattr(info, "guidance", "Your enhanced prompt has been preserved."))
    model = str(getattr(info, "model", "black-forest-labs/FLUX.1-schnell"))
    http_code = getattr(info, "http_code", None)
    status = getattr(info, "status", None)
    retry_display = getattr(info, "retry_display", None)
    violations = getattr(info, "violations", ()) or ()
    usage_url = str(getattr(info, "usage_url", "https://huggingface.co/settings/billing"))
    help_url = str(getattr(info, "help_url", "https://huggingface.co/docs/inference-providers"))

    badge_labels = {
        "zero_quota": "ZERO QUOTA",
        "billing": "BILLING REQUIRED",
        "daily_limit": "DAILY LIMIT",
        "rate_limit": "RATE LIMIT",
        "auth": "AUTH ERROR",
        "safety": "SAFETY FILTER",
        "bad_request": "INVALID REQUEST",
        "unavailable": "TEMPORARILY BUSY",
        "not_found": "MODEL UNAVAILABLE",
    }
    badge_text = badge_labels.get(category, "API NOTICE")
    warn_cls = " warn" if category in ("zero_quota", "billing", "auth") else ""

    meta_badges = [f'<span class="quota-cat-badge{warn_cls}">{html.escape(badge_text)}</span>']
    if http_code:
        code_txt = f"HTTP {http_code}" + (f" · {status}" if status else "")
        meta_badges.append(f'<span class="status-pill">{html.escape(code_txt)}</span>')
    meta_badges.append(f'<span class="status-pill lavender">{html.escape(model)}</span>')

    # Countdown / retry badge
    countdown_html = ""
    show_live_timer = category in ("rate_limit", "unavailable") and remaining_seconds is not None and remaining_seconds > 0
    if show_live_timer:
        secs = int(remaining_seconds)
        countdown_html = (
            f'<span class="quota-countdown-pill" id="lumora-retry-countdown" data-seconds="{secs}">'
            f'Retry in {secs}s</span>'
        )
    elif retry_display:
        label = "Resets in" if category in ("daily_limit", "zero_quota") else "Retry after"
        countdown_html = f'<span class="quota-countdown-pill">{label} {html.escape(retry_display)}</span>'

    # Quota metrics rows
    metrics_html = ""
    if violations:
        rows: list[str] = []
        for v in violations[:4]:
            v_metric = html.escape(str(getattr(v, "quota_id", None) or getattr(v, "metric", "unknown")))
            v_full_metric = html.escape(str(getattr(v, "metric", "")))
            v_limit = getattr(v, "limit", None)
            if v_limit is not None:
                lim_cls = " zero" if v_limit == 0 else ""
                lim_badge = f'<span class="quota-metric-limit{lim_cls}">limit: {v_limit}</span>'
            else:
                lim_badge = ""
            label_title = f' title="{v_full_metric}"' if v_full_metric else ""
            rows.append(f'<div class="quota-metric-row"{label_title}><span>{v_metric}</span>{lim_badge}</div>')
        metrics_html = f'<div class="quota-metrics-list">{"".join(rows)}</div>'

    auto_retry_note = (
        '<span class="status-pill">Auto-retry disabled (zero quota)</span>'
        if category == "zero_quota"
        else ""
    )

    render_html_block(
        f"""
        <div class="quota-notice-card {html.escape(category)}" role="alert" aria-live="polite">
            <div class="quota-notice-top">
                <div class="quota-badge-group">{"".join(meta_badges)}{auto_retry_note}</div>
                {countdown_html}
            </div>
            <h3 class="quota-title">{html.escape(title)}</h3>
            <p class="quota-summary">{html.escape(summary)}</p>
            {metrics_html}
            <div class="quota-guidance">{html.escape(guidance)}</div>
            <div class="quota-links">
                <a class="quota-link-pill" href="{html.escape(usage_url)}" target="_blank" rel="noopener noreferrer">Billing &amp; Usage ↗</a>
                <a class="quota-link-pill" href="{html.escape(help_url)}" target="_blank" rel="noopener noreferrer">Provider Docs ↗</a>
            </div>
        </div>
        """
    )

    if show_live_timer:
        st.html(
            compact_html(
                """
                <script>
                (function () {
                    const el = document.getElementById('lumora-retry-countdown');
                    if (!el || el.dataset.ticking === '1') return;
                    el.dataset.ticking = '1';
                    let rem = parseInt(el.getAttribute('data-seconds') || '0', 10);
                    function fmt(s) {
                        const m = Math.floor(s / 60);
                        const r = s % 60;
                        return m > 0 ? (m + 'm ' + r + 's') : (r + 's');
                    }
                    const timer = window.setInterval(() => {
                        rem -= 1;
                        if (rem <= 0) {
                            el.textContent = 'Ready to retry';
                            window.clearInterval(timer);
                        } else {
                            el.textContent = 'Retry in ' + fmt(rem);
                        }
                    }, 1000);
                })();
                </script>
                """
            ),
            unsafe_allow_javascript=True,
        )
