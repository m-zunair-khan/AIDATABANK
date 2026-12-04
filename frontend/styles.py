"""
NEXUS AI — Enterprise Design System & Styling Engine (ui/styles.py)
==================================================================
Cohesive "Cosmic Obsidian + Neon Aurora" dark-glass theme:
- Background: Deep Obsidian Navy (#070A12) + neon aurora mesh backdrop
- Surface/Cards: Frosted glass rgba(15, 20, 32, 0.80) with subtle borders
- Primary Accent: Electric Cyan (#38BDF8) / Aqua (#22D3EE)
- Supporting Accents: Electric Violet (#A78BFA), Mint Teal (#2DD4BF), Coral Pink (#F472B6)
- Text: Ice White (#F1F5F9), Secondary (#A9B4C7), Muted (#6E7B91)
- Severity only: High (#FF6B6B), Medium (#F5B94A), Low/OK cyan-slate
- Fonts: Inter (UI), JetBrains Mono (numbers, tokens, prices)
- Focus ring: #38BDF8 with 2px glow
- Consistent 16-24px spacing, max-width ~1200px
"""

import base64
from pathlib import Path
from typing import Any
import streamlit as st
import altair as alt


def _load_bg_data_uri() -> str:
    """Loads the compressed WebP backdrop artwork as an inline base64 CSS url()."""
    bg_path = Path(__file__).resolve().parent / "assets" / "nexus_bg.webp"
    if not bg_path.exists():
        return ""
    try:
        encoded = base64.b64encode(bg_path.read_bytes()).decode("ascii")
        return f'url("data:image/webp;base64,{encoded}")'
    except Exception:
        return ""


_BG_IMAGE_URL = _load_bg_data_uri()
_BG_LAYER = f", {_BG_IMAGE_URL} center center / cover no-repeat fixed" if _BG_IMAGE_URL else ""

THEME_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

    /* Global Root Variables */
    :root {
        --bg-main: #070A12;
        --bg-surface: rgba(13, 17, 28, 0.84);
        --bg-card: rgba(15, 20, 32, 0.78);
        --bg-card-hover: rgba(20, 27, 44, 0.90);
        --border-subtle: rgba(148, 163, 184, 0.16);
        --border-hover: rgba(56, 189, 248, 0.55);
        --accent-lime: #22D3EE;
        --accent-cyan: #38BDF8;
        --accent-violet: #A78BFA;
        --accent-emerald: #2DD4BF;
        --accent-pink: #F472B6;
        --accent-amber: #F5B94A;
        --accent-rose: #FF6B6B;
        --text-primary: #F1F5F9;
        --text-secondary: #A9B4C7;
        --text-muted: #6E7B91;
        --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        --font-mono: 'JetBrains Mono', monospace;
    }

    /* Streamlit Global Container */
    html, body {
        font-family: var(--font-sans);
        color: var(--text-primary);
        background-color: var(--bg-main);
        font-size: 14.5px;
    }

    .stApp,
    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(950px 520px at 88% -6%, rgba(56, 189, 248, 0.24), transparent 62%),
            radial-gradient(820px 520px at -6% 12%, rgba(167, 139, 250, 0.20), transparent 62%),
            radial-gradient(760px 480px at 92% 96%, rgba(244, 114, 182, 0.18), transparent 62%),
            radial-gradient(700px 460px at 8% 92%, rgba(45, 212, 191, 0.16), transparent 62%),
            linear-gradient(180deg, rgba(7, 10, 18, 0.40) 0%, rgba(9, 13, 24, 0.54) 100%)__BG_LAYER__ !important;
        background-color: #070A12 !important;
        background-size: cover !important;
        background-position: center center !important;
        background-repeat: no-repeat !important;
        background-attachment: fixed !important;
        color: var(--text-primary);
    }

    /* Keep inner main section transparent so backdrop artwork shines cleanly */
    [data-testid="stMain"],
    section.main {
        background: transparent !important;
    }

    /* Modern Top Navigation & Header */
    [data-testid="stHeader"] {
        background: rgba(8, 12, 22, 0.80) !important;
        backdrop-filter: blur(14px) !important;
        -webkit-backdrop-filter: blur(14px) !important;
        border-bottom: 1px solid rgba(56, 189, 248, 0.24) !important;
        box-shadow: 0 4px 24px rgba(0, 0, 0, 0.45), 0 1px 0 rgba(167, 139, 250, 0.18) !important;
    }

    [data-testid="stHeader"] nav a,
    [data-testid="stHeader"] button {
        color: #A9B4C7 !important;
        font-family: var(--font-sans) !important;
        font-size: 0.86rem !important;
        font-weight: 500 !important;
        border-radius: 7px !important;
        transition: all 0.18s ease !important;
    }

    [data-testid="stHeader"] nav a:hover,
    [data-testid="stHeader"] button:hover {
        color: #F8FAFC !important;
        background: rgba(56, 189, 248, 0.12) !important;
    }

    [data-testid="stHeader"] nav a[aria-current="page"],
    [data-testid="stHeader"] nav a[data-active="true"] {
        color: #7DD3FC !important;
        background: linear-gradient(90deg, rgba(56, 189, 248, 0.18), rgba(167, 139, 250, 0.16)) !important;
        border: 1px solid rgba(56, 189, 248, 0.34) !important;
        font-weight: 600 !important;
    }

    .block-container {
        padding-top: 4.4rem !important;
        padding-bottom: 3.5rem !important;
        max-width: 1180px !important;
        margin-left: auto !important;
        margin-right: auto !important;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(9, 13, 24, 0.90) 0%, rgba(12, 16, 30, 0.88) 100%) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        border-right: 1px solid rgba(56, 189, 248, 0.20) !important;
    }

    /* Modern Keyframe Animations (GPU-accelerated, zero layout shift) */
    @keyframes nexusFadeSlideUp {
        0% {
            opacity: 0;
            transform: translateY(10px);
        }
        100% {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @keyframes nexusFadeIn {
        0% { opacity: 0; }
        100% { opacity: 1; }
    }

    @keyframes nexusDiamondPulse {
        0%, 100% {
            color: #22D3EE;
            text-shadow: 0 0 10px rgba(34, 211, 238, 0.60), 0 0 22px rgba(167, 139, 250, 0.40);
            transform: scale(1) rotate(0deg);
        }
        50% {
            color: #A78BFA;
            text-shadow: 0 0 14px rgba(167, 139, 250, 0.85), 0 0 26px rgba(244, 114, 182, 0.55);
            transform: scale(1.12) rotate(12deg);
        }
    }

    @keyframes nexusBarGrow {
        0% { transform: scaleX(0); }
        100% { transform: scaleX(1); }
    }

    @keyframes nexusAmbientGlow {
        0%, 100% {
            background-position: 0% 50%;
        }
        50% {
            background-position: 100% 50%;
        }
    }

    .nexus-brand-diamond {
        display: inline-block;
        color: #22D3EE;
        font-size: 1.32rem;
        font-weight: 800;
        animation: nexusDiamondPulse 3.8s ease-in-out infinite;
    }

    .nexus-brand-wordmark {
        background: linear-gradient(90deg, #22D3EE 0%, #38BDF8 26%, #A78BFA 54%, #F472B6 80%, #22D3EE 100%);
        background-size: 240% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 1.26rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        animation: nexusAmbientGlow 6.5s ease-in-out infinite;
    }

    /* Onboarding Welcome Screen */
    .nexus-onboard-hero {
        background: linear-gradient(145deg, rgba(16, 23, 42, 0.86) 0%, rgba(11, 15, 28, 0.90) 100%);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(56, 189, 248, 0.28);
        border-radius: 14px;
        padding: 24px 26px;
        margin-bottom: 16px;
        box-shadow: 0 12px 34px rgba(0, 0, 0, 0.45), 0 0 24px rgba(56, 189, 248, 0.08);
        animation: nexusFadeSlideUp 0.42s cubic-bezier(0.16, 1, 0.3, 1) backwards;
    }

    .nexus-hero-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: linear-gradient(90deg, rgba(34, 211, 238, 0.16), rgba(167, 139, 250, 0.16));
        border: 1px solid rgba(56, 189, 248, 0.35);
        color: #BAE6FD;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        padding: 4px 10px;
        border-radius: 20px;
        margin-bottom: 12px;
    }

    .nexus-hero-title {
        font-size: 1.95rem;
        font-weight: 800;
        line-height: 1.18;
        letter-spacing: -0.025em;
        background: linear-gradient(95deg, #F8FAFC 0%, #BAE6FD 48%, #DDD6FE 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 10px;
    }

    .nexus-hero-sub {
        font-size: 0.96rem;
        color: #CBD5E1;
        line-height: 1.6;
        margin: 0;
    }

    .nexus-onboard-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
        margin-bottom: 16px;
    }

    @media (max-width: 780px) {
        .nexus-onboard-grid {
            grid-template-columns: 1fr;
        }
    }

    .nexus-onboard-card {
        background: linear-gradient(160deg, rgba(18, 25, 42, 0.84) 0%, rgba(12, 16, 28, 0.88) 100%);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 2.5px solid #38BDF8;
        border-radius: 12px;
        padding: 15px 16px;
        animation: nexusFadeSlideUp 0.46s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    }

    .nexus-onboard-card:hover {
        transform: translateY(-2px);
        border-color: rgba(56, 189, 248, 0.60);
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.5), 0 0 16px rgba(56, 189, 248, 0.16);
    }

    .nexus-onboard-card-hdr {
        display: flex;
        align-items: center;
        gap: 9px;
        margin-bottom: 6px;
    }

    .nexus-onboard-icon {
        width: 28px;
        height: 28px;
        border-radius: 7px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 0.95rem;
        background: rgba(56, 189, 248, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.32);
    }

    .nexus-onboard-card-title {
        font-size: 0.94rem;
        font-weight: 700;
        color: #F8FAFC;
    }

    .nexus-onboard-card-desc {
        font-size: 0.82rem;
        color: #B4C0D3;
        line-height: 1.48;
    }

    .nexus-steps-strip {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        align-items: center;
        background: rgba(13, 18, 30, 0.78);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 10px;
        padding: 10px 12px;
    }

    .nexus-step-pill {
        font-size: 0.73rem;
        font-weight: 600;
        color: #E2E8F0;
        background: rgba(56, 189, 248, 0.10);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-radius: 6px;
        padding: 3px 8px;
        white-space: nowrap;
    }

    .nexus-auth-banner {
        background: linear-gradient(145deg, rgba(56, 189, 248, 0.12) 0%, rgba(167, 139, 250, 0.10) 55%, rgba(15, 20, 32, 0.90) 100%);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(56, 189, 248, 0.30);
        border-top: 3px solid #38BDF8;
        border-radius: 12px;
        padding: 18px 20px;
        margin-bottom: 14px;
        animation: nexusFadeSlideUp 0.40s cubic-bezier(0.16, 1, 0.3, 1) backwards;
    }

    /* Page Titles */
    .nexus-page-title {
        font-size: 26px;
        font-weight: 700;
        background: linear-gradient(90deg, #F8FAFC 0%, #BAE6FD 50%, #DDD6FE 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        letter-spacing: -0.02em;
        margin: 0;
        line-height: 1.25;
        animation: nexusFadeSlideUp 0.38s cubic-bezier(0.16, 1, 0.3, 1) backwards;
    }

    .nexus-page-desc {
        font-size: 14px;
        color: #B4C0D3;
        margin-top: 4px;
        margin-bottom: 16px;
        line-height: 1.45;
        animation: nexusFadeSlideUp 0.44s cubic-bezier(0.16, 1, 0.3, 1) backwards;
    }

    /* Dismissible Info Box */
    .nexus-help-box {
        background: linear-gradient(90deg, rgba(56, 189, 248, 0.12) 0%, rgba(167, 139, 250, 0.08) 45%, rgba(15, 20, 32, 0.80) 100%);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(56, 189, 248, 0.25);
        border-left: 3.5px solid #38BDF8;
        border-radius: 10px;
        padding: 12px 16px;
        margin-bottom: 18px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.35);
        animation: nexusFadeSlideUp 0.42s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.22s ease, box-shadow 0.22s ease;
    }

    .nexus-help-box:hover {
        border-color: rgba(167, 139, 250, 0.55);
        box-shadow: 0 8px 26px rgba(0, 0, 0, 0.5), 0 0 18px rgba(56, 189, 248, 0.16);
    }

    .nexus-help-title {
        font-size: 0.88rem;
        font-weight: 600;
        color: #F1F5F9;
        margin-bottom: 2px;
    }

    .nexus-help-desc {
        font-size: 0.80rem;
        color: #B4C0D3;
        line-height: 1.4;
    }

    /* Inputs, Selectboxes & Textareas with Vibrant Cyan-Lime Focus Ring */
    input[type="text"], input[type="number"], textarea, .stSelectbox [data-baseweb="select"] {
        background-color: rgba(15, 20, 32, 0.84) !important;
        border: 1px solid rgba(148, 163, 184, 0.22) !important;
        border-radius: 8px !important;
        color: var(--text-primary) !important;
        font-family: var(--font-sans) !important;
        font-size: 0.88rem !important;
        transition: border-color 0.18s, box-shadow 0.18s;
    }

    input[type="text"]:focus, input[type="number"]:focus, textarea:focus,
    .stSelectbox [data-baseweb="select"]:focus-within {
        border-color: #38BDF8 !important;
        outline: none !important;
        box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.32) !important;
    }

    /* Buttons */
    button[kind="primary"], .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #22D3EE 0%, #38BDF8 52%, #818CF8 100%) !important;
        border: 1px solid rgba(103, 232, 249, 0.7) !important;
        border-radius: 8px !important;
        color: #050914 !important;
        font-weight: 700 !important;
        font-size: 0.85rem !important;
        padding: 0.42rem 0.65rem !important;
        white-space: nowrap !important;
        box-shadow: 0 4px 16px rgba(56, 189, 248, 0.25) !important;
        transition: all 0.18s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }

    button[kind="primary"]:hover, .stButton > button[kind="primary"]:hover {
        background: linear-gradient(135deg, #67E8F9 0%, #7DD3FC 52%, #A5B4FC 100%) !important;
        border-color: #BAE6FD !important;
        color: #050914 !important;
        transform: translateY(-1.5px) !important;
        box-shadow: 0 8px 24px rgba(56, 189, 248, 0.38), 0 0 18px rgba(129, 140, 248, 0.30) !important;
    }

    button[kind="primary"]:active, .stButton > button:active {
        transform: translateY(0) scale(0.985) !important;
    }

    button[kind="secondary"], .stButton > button {
        background: rgba(17, 23, 38, 0.82) !important;
        backdrop-filter: blur(8px) !important;
        border: 1px solid rgba(148, 163, 184, 0.20) !important;
        border-radius: 8px !important;
        color: #E2E8F0 !important;
        font-weight: 500 !important;
        font-size: 0.82rem !important;
        padding: 0.42rem 0.50rem !important;
        white-space: nowrap !important;
        transition: all 0.18s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }

    button[kind="secondary"]:hover, .stButton > button:hover {
        background: rgba(25, 34, 56, 0.92) !important;
        border-color: rgba(56, 189, 248, 0.55) !important;
        color: #F8FAFC !important;
        transform: translateY(-1.5px) !important;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.45), 0 0 12px rgba(56, 189, 248, 0.18) !important;
    }

    /* Streamlit Tabs: Colorful Active Pill & Gradient Accent */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: transparent;
        border-bottom: 1px solid rgba(148, 163, 184, 0.18);
        padding-bottom: 2px;
        margin-bottom: 16px;
    }

    .stTabs [data-baseweb="tab"] {
        background: rgba(15, 20, 32, 0.45) !important;
        color: #A9B4C7 !important;
        font-weight: 500 !important;
        font-size: 0.88rem !important;
        padding: 8px 16px !important;
        border-radius: 8px 8px 4px 4px !important;
        border: 1px solid transparent !important;
        border-bottom: 2px solid transparent !important;
        transition: all 0.18s ease !important;
    }

    .stTabs [data-baseweb="tab"]:hover {
        color: #F8FAFC !important;
        background: rgba(56, 189, 248, 0.10) !important;
    }

    .stTabs [aria-selected="true"] {
        background: linear-gradient(90deg, rgba(56, 189, 248, 0.18), rgba(167, 139, 250, 0.14)) !important;
        border-bottom: 2.5px solid #38BDF8 !important;
        color: #BAE6FD !important;
        font-weight: 600 !important;
    }

    .stTabs [data-baseweb="tab-panel"] {
        animation: nexusFadeIn 0.28s ease-out;
    }

    /* Native Metrics & Expanders Polished Glass Cards */
    [data-testid="stMetric"] {
        background: linear-gradient(160deg, rgba(18, 25, 42, 0.82) 0%, rgba(12, 16, 28, 0.84) 100%);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 2px solid rgba(56, 189, 248, 0.45);
        border-radius: 10px;
        padding: 12px 14px;
        transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
        animation: nexusFadeSlideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) backwards;
    }

    [data-testid="stMetric"]:hover {
        border-color: rgba(56, 189, 248, 0.6);
        transform: translateY(-2px);
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.55), 0 0 14px rgba(56, 189, 248, 0.16);
    }

    [data-testid="stExpander"] {
        border: 1px solid rgba(148, 163, 184, 0.18) !important;
        border-radius: 10px !important;
        background: rgba(14, 19, 31, 0.78) !important;
        backdrop-filter: blur(10px) !important;
        transition: border-color 0.2s ease !important;
    }

    [data-testid="stExpander"]:hover {
        border-color: rgba(167, 139, 250, 0.45) !important;
    }

    /* Slider track */
    .stSlider [data-baseweb="slider"] {
        color: #38BDF8 !important;
    }

    /* Code blocks */
    code, pre {
        font-family: var(--font-mono) !important;
        background-color: rgba(8, 11, 20, 0.90) !important;
        border: 1px solid rgba(56, 189, 248, 0.20) !important;
        border-radius: 8px !important;
        color: #E2E8F0 !important;
    }

    /* Stat Cards: One Row, Equal Height, Colorful Signature Accents */
    .nexus-kpi-card {
        background: linear-gradient(160deg, rgba(18, 24, 39, 0.82) 0%, rgba(12, 16, 27, 0.86) 100%);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 2.5px solid #38BDF8;
        border-radius: 10px;
        padding: 14px 16px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        min-height: 82px;
        position: relative;
        cursor: default;
        animation: nexusFadeSlideUp 0.42s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.22s ease, box-shadow 0.22s ease, background 0.22s ease, transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .nexus-kpi-card:hover {
        border-color: rgba(56, 189, 248, 0.70) !important;
        background: rgba(22, 30, 48, 0.92) !important;
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.7), 0 0 16px rgba(56, 189, 248, 0.24) !important;
        transform: translateY(-2.5px);
    }

    /* Multi-color per-card palette hooks (0..5) for KPI & Insight cards */
    .nexus-accent-0 { border-top-color: #22D3EE !important; background: linear-gradient(160deg, rgba(34, 211, 238, 0.09) 0%, rgba(13, 17, 29, 0.84) 65%) !important; }
    .nexus-accent-1 { border-top-color: #2DD4BF !important; background: linear-gradient(160deg, rgba(45, 212, 191, 0.09) 0%, rgba(13, 17, 29, 0.84) 65%) !important; }
    .nexus-accent-2 { border-top-color: #38BDF8 !important; background: linear-gradient(160deg, rgba(56, 189, 248, 0.09) 0%, rgba(13, 17, 29, 0.84) 65%) !important; }
    .nexus-accent-3 { border-top-color: #F5B94A !important; background: linear-gradient(160deg, rgba(245, 185, 74, 0.09) 0%, rgba(13, 17, 29, 0.84) 65%) !important; }
    .nexus-accent-4 { border-top-color: #A78BFA !important; background: linear-gradient(160deg, rgba(167, 139, 250, 0.09) 0%, rgba(13, 17, 29, 0.84) 65%) !important; }
    .nexus-accent-5 { border-top-color: #F472B6 !important; background: linear-gradient(160deg, rgba(244, 114, 182, 0.09) 0%, rgba(13, 17, 29, 0.84) 65%) !important; }

    .nexus-accent-0:hover { border-color: rgba(34, 211, 238, 0.75) !important; box-shadow: 0 10px 26px rgba(0,0,0,0.7), 0 0 18px rgba(34, 211, 238, 0.25) !important; }
    .nexus-accent-1:hover { border-color: rgba(45, 212, 191, 0.75) !important; box-shadow: 0 10px 26px rgba(0,0,0,0.7), 0 0 18px rgba(45, 212, 191, 0.25) !important; }
    .nexus-accent-2:hover { border-color: rgba(56, 189, 248, 0.75) !important; box-shadow: 0 10px 26px rgba(0,0,0,0.7), 0 0 18px rgba(56, 189, 248, 0.26) !important; }
    .nexus-accent-3:hover { border-color: rgba(245, 185, 74, 0.75) !important; box-shadow: 0 10px 26px rgba(0,0,0,0.7), 0 0 18px rgba(245, 185, 74, 0.24) !important; }
    .nexus-accent-4:hover { border-color: rgba(167, 139, 250, 0.75) !important; box-shadow: 0 10px 26px rgba(0,0,0,0.7), 0 0 18px rgba(167, 139, 250, 0.26) !important; }
    .nexus-accent-5:hover { border-color: rgba(244, 114, 182, 0.75) !important; box-shadow: 0 10px 26px rgba(0,0,0,0.7), 0 0 18px rgba(244, 114, 182, 0.26) !important; }

    .nexus-accent-0 .nexus-kpi-val, .nexus-accent-0 .nexus-insight-val { color: #A5F3FC; }
    .nexus-accent-1 .nexus-kpi-val, .nexus-accent-1 .nexus-insight-val { color: #99F6E4; }
    .nexus-accent-2 .nexus-kpi-val, .nexus-accent-2 .nexus-insight-val { color: #BAE6FD; }
    .nexus-accent-3 .nexus-kpi-val, .nexus-accent-3 .nexus-insight-val { color: #FDE68A; }
    .nexus-accent-4 .nexus-kpi-val, .nexus-accent-4 .nexus-insight-val { color: #DDD6FE; }
    .nexus-accent-5 .nexus-kpi-val, .nexus-accent-5 .nexus-insight-val { color: #FBCFE8; }

    .nexus-kpi-label-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 3px;
    }

    .nexus-kpi-label {
        font-size: 0.72rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #A3A89C;
    }

    .nexus-kpi-icon {
        font-size: 0.72rem;
        color: #6B6E66;
        cursor: help;
        transition: color 0.15s;
    }

    .nexus-kpi-icon:hover {
        color: #A3A89C;
    }

    .nexus-kpi-val {
        font-family: var(--font-mono);
        font-size: 1.45rem;
        font-weight: 700;
        color: #EDEFE9;
        letter-spacing: -0.02em;
        line-height: 1.1;
    }

    /* Preset Filter Pills */
    .nexus-preset-btn {
        background: #1C1F1A;
        border: 1px solid #242722;
        border-radius: 20px;
        padding: 4px 12px;
        font-size: 0.78rem;
        color: #A3A89C;
        cursor: pointer;
        transition: all 0.15s;
    }

    .nexus-preset-btn.active {
        border-color: #38BDF8;
        color: #7DD3FC;
        background: rgba(56, 189, 248, 0.12);
    }

    /* Badges & Chips */
    .nexus-badge {
        display: inline-flex;
        align-items: center;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.74rem;
        font-weight: 500;
        line-height: 1.3;
    }

    .badge-neutral {
        background: rgba(30, 41, 59, 0.72);
        border: 1px solid rgba(148, 163, 184, 0.24);
        color: #E2E8F0;
    }

    .badge-lime {
        background: rgba(34, 211, 238, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.45);
        color: #7DD3FC;
        font-weight: 600;
    }

    .badge-high {
        background: rgba(255, 107, 107, 0.14);
        border: 1px solid rgba(255, 107, 107, 0.45);
        color: #FF8787;
        font-weight: 600;
    }

    .badge-med {
        background: rgba(245, 185, 74, 0.14);
        border: 1px solid rgba(245, 185, 74, 0.45);
        color: #FCD34D;
        font-weight: 600;
    }

    .badge-low {
        background: rgba(56, 189, 248, 0.10);
        border: 1px solid rgba(56, 189, 248, 0.25);
        color: #BAE6FD;
    }

    /* Tooltip styles — beginner-friendly hover explanations */
    .nexus-term {
        border-bottom: 1px dotted #38BDF8;
        cursor: help;
        position: relative;
        display: inline-block;
    }

    .nexus-tip {
        cursor: help;
        position: relative;
    }

    .nexus-term:hover::after,
    .nexus-tip:hover::after {
        content: attr(data-tooltip);
        position: absolute;
        bottom: calc(100% + 6px);
        left: 50%;
        transform: translateX(-50%);
        width: max-content;
        max-width: 280px;
        background: rgba(12, 17, 30, 0.97);
        border: 1px solid rgba(56, 189, 248, 0.55);
        color: #F1F5F9;
        padding: 8px 11px;
        border-radius: 8px;
        font-size: 0.76rem;
        font-family: var(--font-sans);
        font-weight: 400;
        line-height: 1.42;
        white-space: normal;
        text-align: left;
        z-index: 9999;
        pointer-events: none;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.75);
    }

    /* Cards view in directory */
    .nexus-model-card {
        background: linear-gradient(160deg, rgba(18, 25, 42, 0.80) 0%, rgba(12, 16, 28, 0.86) 100%);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-left: 3px solid rgba(56, 189, 248, 0.55);
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 14px;
        animation: nexusFadeSlideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.22s ease, box-shadow 0.22s ease, transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .nexus-model-card:hover {
        border-color: rgba(56, 189, 248, 0.65);
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.6), 0 0 18px rgba(56, 189, 248, 0.18);
        transform: translateY(-3px);
    }

    /* Hide unnecessary column menu dropdowns on dataframe headers and floating toolbars */
    [data-testid="stDataFrame"] .dvn-header-cell-menu,
    [data-testid="stDataFrame"] button[aria-label="Column menu"],
    [data-testid="stDataFrame"] [data-testid="stDataFrameColumnMenu"],
    [data-testid="stDataFrame"] [data-testid="StyledColumnMenuButton"],
    [data-testid="stDataFrame"] [aria-haspopup="menu"],
    [data-testid="stElementToolbar"] {
        display: none !important;
    }

    /* Checkbox styling inside Streamlit Dataframe */
    [data-testid="stDataFrame"] input[type="checkbox"] {
        accent-color: #38BDF8 !important;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid rgba(56, 189, 248, 0.20) !important;
        border-radius: 10px !important;
        background: rgba(13, 18, 30, 0.84) !important;
        backdrop-filter: blur(10px) !important;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45) !important;
        transition: border-color 0.2s ease, box-shadow 0.2s ease !important;
    }

    [data-testid="stDataFrame"]:hover {
        border-color: rgba(56, 189, 248, 0.45) !important;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.6), 0 0 16px rgba(56, 189, 248, 0.12) !important;
    }

    /* Nexus Styled Matrix & Leaderboard Table */
    .nexus-table-container {
        width: 100%;
        overflow-x: auto;
        border: 1px solid rgba(56, 189, 248, 0.22);
        border-radius: 10px;
        background: rgba(13, 18, 30, 0.84);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        margin-bottom: 20px;
        box-shadow: 0 6px 24px rgba(0, 0, 0, 0.45);
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }

    .nexus-table-container:hover {
        border-color: rgba(56, 189, 248, 0.45);
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.6), 0 0 16px rgba(56, 189, 248, 0.12);
    }

    .nexus-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.88rem;
        text-align: left;
    }

    .nexus-table th {
        background: linear-gradient(90deg, rgba(22, 31, 52, 0.96), rgba(18, 25, 42, 0.96));
        color: #BAE6FD;
        font-weight: 600;
        font-size: 0.74rem;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        padding: 13px 16px;
        border-bottom: 1px solid rgba(56, 189, 248, 0.25);
        position: sticky;
        top: 0;
        z-index: 2;
    }

    .nexus-table th.num {
        text-align: right;
    }

    .nexus-table td {
        padding: 13px 16px;
        border-bottom: 1px solid rgba(148, 163, 184, 0.10);
        color: #F1F5F9;
        font-size: 0.88rem;
        vertical-align: middle;
        transition: background 0.15s ease;
    }

    .nexus-table td.num {
        font-family: var(--font-mono);
        text-align: right;
        color: #F1F5F9;
    }

    .nexus-table tr:last-child td {
        border-bottom: none;
    }

    .nexus-table tbody tr {
        transition: background 0.15s ease;
    }

    .nexus-table tbody tr:hover td {
        background: rgba(56, 189, 248, 0.09);
    }

    .nexus-table tbody tr:hover td:first-child {
        box-shadow: inset 3.5px 0 0 #38BDF8;
    }

    .nexus-table td.winner-cell {
        color: #67E8F9;
        font-weight: 600;
        background: rgba(56, 189, 248, 0.10);
    }

    /* Rank Pills */
    .nexus-rank-pill {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        padding: 2px 8px;
        border-radius: 4px;
        font-family: var(--font-mono);
        font-size: 0.76rem;
        font-weight: 700;
    }

    .nexus-rank-pill.gold {
        background: rgba(245, 185, 74, 0.16);
        border: 1px solid rgba(245, 185, 74, 0.5);
        color: #F5B94A;
    }

    .nexus-rank-pill.silver {
        background: rgba(205, 214, 224, 0.14);
        border: 1px solid rgba(205, 214, 224, 0.4);
        color: #CDD6E0;
    }

    .nexus-rank-pill.bronze {
        background: rgba(217, 131, 84, 0.15);
        border: 1px solid rgba(217, 131, 84, 0.4);
        color: #D98354;
    }

    .nexus-rank-pill.plain {
        background: #1C1F1A;
        border: 1px solid #242722;
        color: #A3A89C;
    }

    /* Suite Info Dossier Card */
    .nexus-suite-banner {
        background: linear-gradient(90deg, rgba(167, 139, 250, 0.12) 0%, rgba(15, 20, 32, 0.84) 65%);
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid rgba(167, 139, 250, 0.25);
        border-left: 3.5px solid #A78BFA;
        border-radius: 10px;
        padding: 16px 20px;
        margin-bottom: 18px;
    }

    .nexus-bar-track {
        background: rgba(20, 27, 44, 0.85);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 6px;
        height: 7px;
        width: 100%;
        overflow: hidden;
    }

    .nexus-bar-fill {
        background: linear-gradient(90deg, #38BDF8 0%, #818CF8 52%, #F472B6 100%);
        height: 7px;
        border-radius: 6px;
        transform-origin: left center;
        animation: nexusBarGrow 0.65s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .winner-badge {
        display: inline-flex;
        align-items: center;
        background: rgba(34, 211, 238, 0.16);
        color: #67E8F9;
        border: 1px solid rgba(56, 189, 248, 0.40);
        border-radius: 5px;
        padding: 1px 7px;
        font-size: 0.72rem;
        font-weight: 600;
        margin-left: 6px;
    }

    /* Executive Verdict & Strategic Recommendation Box */
    .nexus-verdict-box {
        background: linear-gradient(125deg, rgba(56, 189, 248, 0.12) 0%, rgba(167, 139, 250, 0.08) 45%, rgba(15, 20, 32, 0.86) 100%);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(56, 189, 248, 0.28);
        border-left: 4px solid #38BDF8;
        border-radius: 10px;
        padding: 18px 22px;
        margin-top: 20px;
        margin-bottom: 24px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
    }

    .nexus-verdict-header {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 8px;
    }

    .nexus-verdict-tag {
        background: linear-gradient(90deg, rgba(34, 211, 238, 0.22), rgba(167, 139, 250, 0.20));
        border: 1px solid rgba(56, 189, 248, 0.45);
        color: #BAE6FD;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        padding: 2px 9px;
        border-radius: 5px;
    }

    .nexus-verdict-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: #F8FAFC;
    }

    .nexus-verdict-body {
        font-size: 0.88rem;
        color: #CBD5E1;
        line-height: 1.55;
    }

    /* Column-per-model Comparison Cards */
    .nexus-winner-strip {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 12px;
        margin-bottom: 20px;
    }

    .nexus-winner-item {
        background: linear-gradient(160deg, rgba(56, 189, 248, 0.08) 0%, rgba(14, 19, 32, 0.84) 70%);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 3px solid #38BDF8;
        border-radius: 10px;
        padding: 14px 16px;
        animation: nexusFadeSlideUp 0.42s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    }

    .nexus-winner-item:nth-child(2) { border-top-color: #2DD4BF; }
    .nexus-winner-item:nth-child(3) { border-top-color: #A78BFA; }
    .nexus-winner-item:nth-child(4) { border-top-color: #F472B6; }

    .nexus-winner-item:hover {
        border-color: rgba(56, 189, 248, 0.55);
        transform: translateY(-2.5px);
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.55), 0 0 16px rgba(56, 189, 248, 0.16);
    }

    .nexus-winner-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94A3B8;
        margin-bottom: 4px;
    }

    .nexus-winner-name {
        font-size: 1.05rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.01em;
    }

    .nexus-winner-sub {
        font-size: 0.78rem;
        color: #BAE6FD;
        margin-top: 2px;
        font-family: var(--font-mono);
    }

    .nexus-compare-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
        gap: 16px;
        margin-bottom: 24px;
    }

    .nexus-compare-card {
        background: linear-gradient(165deg, rgba(18, 25, 42, 0.84) 0%, rgba(12, 16, 28, 0.88) 100%);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 2.5px solid #A78BFA;
        border-radius: 10px;
        padding: 20px;
        display: flex;
        flex-direction: column;
        animation: nexusFadeSlideUp 0.42s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    }

    .nexus-compare-card:nth-child(1) { border-top-color: #22D3EE; }
    .nexus-compare-card:nth-child(2) { border-top-color: #38BDF8; }
    .nexus-compare-card:nth-child(3) { border-top-color: #A78BFA; }
    .nexus-compare-card:nth-child(4) { border-top-color: #F472B6; }

    .nexus-compare-card:hover {
        border-color: rgba(56, 189, 248, 0.55);
        transform: translateY(-2.5px);
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.55), 0 0 18px rgba(56, 189, 248, 0.14);
    }

    .nexus-compare-header {
        border-bottom: 1px solid rgba(148, 163, 184, 0.16);
        padding-bottom: 14px;
        margin-bottom: 14px;
    }

    .nexus-compare-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.02em;
        margin-bottom: 4px;
    }

    .nexus-compare-meta {
        font-size: 0.80rem;
        color: #A9B4C7;
    }

    .nexus-compare-section-title {
        font-size: 0.70rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #7DD3FC;
        margin-top: 10px;
        margin-bottom: 6px;
    }

    .nexus-compare-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 7px 0;
        border-bottom: 1px solid rgba(148, 163, 184, 0.10);
        font-size: 0.86rem;
    }

    .nexus-compare-row:last-child {
        border-bottom: none;
    }

    .nexus-compare-label {
        color: #A9B4C7;
    }

    .nexus-compare-val {
        font-family: var(--font-mono);
        color: #F1F5F9;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 6px;
    }

    /* Cost Matcher Result Cards */
    .nexus-match-grid {
        display: flex;
        flex-direction: column;
        gap: 12px;
        margin-top: 16px;
        margin-bottom: 24px;
    }

    .nexus-match-card {
        background: linear-gradient(160deg, rgba(18, 25, 42, 0.82) 0%, rgba(12, 16, 28, 0.86) 100%);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 10px;
        padding: 18px 20px;
        animation: nexusFadeSlideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    }

    .nexus-match-card:hover {
        border-color: rgba(56, 189, 248, 0.55);
        transform: translateY(-2px);
        box-shadow: 0 10px 26px rgba(0, 0, 0, 0.55), 0 0 16px rgba(56, 189, 248, 0.14);
    }

    .nexus-match-card.best-card {
        border-left: 4px solid #22D3EE;
        background: linear-gradient(90deg, rgba(34, 211, 238, 0.12) 0%, rgba(167, 139, 250, 0.08) 45%, rgba(14, 19, 32, 0.86) 100%);
    }

    .nexus-match-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        flex-wrap: wrap;
        gap: 10px;
        margin-bottom: 12px;
    }

    .nexus-match-title {
        font-size: 1.1rem;
        font-weight: 700;
        color: #F8FAFC;
        display: flex;
        align-items: center;
        gap: 8px;
    }

    .nexus-match-cost {
        font-family: var(--font-mono);
        font-size: 1.35rem;
        font-weight: 700;
        color: #67E8F9;
    }

    .nexus-savings-badge {
        display: inline-flex;
        align-items: center;
        background: rgba(52, 211, 153, 0.15);
        border: 1px solid rgba(52, 211, 153, 0.45);
        color: #6EE7B7;
        padding: 2px 8px;
        border-radius: 5px;
        font-size: 0.74rem;
        font-weight: 600;
        font-family: var(--font-mono);
    }

    /* Profile Spec Grid */
    .nexus-spec-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 12px;
        margin-bottom: 16px;
    }

    .nexus-spec-card {
        background: linear-gradient(160deg, rgba(18, 25, 42, 0.80) 0%, rgba(12, 16, 28, 0.85) 100%);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 2px solid rgba(56, 189, 248, 0.45);
        border-radius: 10px;
        padding: 14px 16px;
        animation: nexusFadeSlideUp 0.38s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    }

    .nexus-spec-card:nth-child(4n+2) { border-top-color: rgba(45, 212, 191, 0.65); }
    .nexus-spec-card:nth-child(4n+3) { border-top-color: rgba(167, 139, 250, 0.65); }
    .nexus-spec-card:nth-child(4n+4) { border-top-color: rgba(244, 114, 182, 0.65); }

    .nexus-spec-card:hover {
        border-color: rgba(56, 189, 248, 0.60);
        transform: translateY(-2px);
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.5), 0 0 14px rgba(56, 189, 248, 0.14);
    }

    .nexus-spec-card-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94A3B8;
        margin-bottom: 4px;
    }

    .nexus-spec-card-val {
        font-size: 1.05rem;
        font-weight: 600;
        color: #F8FAFC;
    }

    /* Analytics Insight Cards */
    .nexus-insight-card {
        background: linear-gradient(160deg, rgba(18, 24, 39, 0.82) 0%, rgba(12, 16, 27, 0.86) 100%);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-top: 2.5px solid #38BDF8;
        border-radius: 10px;
        padding: 16px 18px;
        min-height: 84px;
        position: relative;
        cursor: default;
        animation: nexusFadeSlideUp 0.42s cubic-bezier(0.16, 1, 0.3, 1) backwards;
        transition: border-color 0.22s ease, box-shadow 0.22s ease, background 0.22s ease, transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .nexus-insight-card:hover {
        border-color: rgba(56, 189, 248, 0.65) !important;
        background: rgba(22, 30, 48, 0.92) !important;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.7), 0 0 18px rgba(56, 189, 248, 0.22) !important;
        transform: translateY(-2.5px);
    }

    .nexus-insight-label-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 4px;
    }

    .nexus-insight-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #A9B4C7;
        margin-bottom: 0;
    }

    .nexus-card-info-badge {
        font-size: 0.70rem;
        color: #94A3B8;
        background: rgba(30, 41, 59, 0.8);
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: 50%;
        width: 17px;
        height: 17px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        transition: all 0.2s ease;
    }

    .nexus-insight-card:hover .nexus-card-info-badge,
    .nexus-kpi-card:hover .nexus-card-info-badge {
        color: #060911 !important;
        background: #38BDF8 !important;
        border-color: #38BDF8 !important;
        font-weight: 700 !important;
    }

    .nexus-insight-val {
        font-family: var(--font-mono);
        font-size: 1.4rem;
        font-weight: 700;
        color: #F8FAFC;
        letter-spacing: -0.02em;
    }

    .nexus-insight-desc {
        font-size: 0.76rem;
        color: #94A3B8;
        margin-top: 3px;
    }

    /* Stacking Context Elevation: Hover tooltips are NEVER covered by adjacent cards, boxes or tabs */
    [data-testid="stHorizontalBlock"]:has(.nexus-insight-card:hover),
    [data-testid="stHorizontalBlock"]:has(.nexus-kpi-card:hover),
    [data-testid="stHorizontalBlock"]:has(.nexus-spec-card:hover) {
        z-index: 999999 !important;
        position: relative !important;
    }

    div[data-testid="column"]:has(.nexus-insight-card:hover),
    div[data-testid="column"]:has(.nexus-kpi-card:hover),
    div[data-testid="column"]:has(.nexus-spec-card:hover) {
        z-index: 9999999 !important;
        position: relative !important;
    }

    [data-testid="stHorizontalBlock"] {
        overflow: visible !important;
        position: relative !important;
    }

    div[data-testid="column"] {
        overflow: visible !important;
    }

    /* Floating Hover Tooltip Box */
    .nexus-card-tooltip {
        position: absolute;
        bottom: calc(100% + 10px);
        left: 50%;
        transform: translateX(-50%) translateY(4px);
        min-width: 220px;
        max-width: 280px;
        background: rgba(11, 16, 28, 0.96);
        backdrop-filter: blur(12px);
        border: 1px solid #38BDF8;
        border-radius: 10px;
        padding: 10px 14px;
        box-shadow: 0 16px 36px rgba(0, 0, 0, 0.95), 0 0 18px rgba(56, 189, 248, 0.24);
        z-index: 99999999 !important;
        pointer-events: none;
        opacity: 0;
        visibility: hidden;
        transition: opacity 0.2s cubic-bezier(0.16, 1, 0.3, 1), transform 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }

    .nexus-card-tooltip::after {
        content: "";
        position: absolute;
        top: 100%;
        left: 50%;
        transform: translateX(-50%);
        border-width: 6px;
        border-style: solid;
        border-color: #38BDF8 transparent transparent transparent;
    }

    /* Alignment adjustments for outer columns to prevent viewport clipping */
    .nexus-card-pos-first .nexus-card-tooltip {
        left: 0 !important;
        transform: translateY(4px) !important;
    }
    .nexus-card-pos-first .nexus-card-tooltip::after {
        left: 28px !important;
        transform: none !important;
    }

    .nexus-card-pos-last .nexus-card-tooltip {
        left: auto !important;
        right: 0 !important;
        transform: translateY(4px) !important;
    }
    .nexus-card-pos-last .nexus-card-tooltip::after {
        left: auto !important;
        right: 28px !important;
        transform: none !important;
    }

    /* Reveal on hover */
    .nexus-insight-card:hover .nexus-card-tooltip,
    .nexus-kpi-card:hover .nexus-card-tooltip {
        opacity: 1 !important;
        visibility: visible !important;
        transform: translateX(-50%) translateY(0) !important;
    }
    .nexus-card-pos-first:hover .nexus-card-tooltip {
        transform: translateY(0) !important;
    }
    .nexus-card-pos-last:hover .nexus-card-tooltip {
        transform: translateY(0) !important;
    }

    .nexus-tooltip-hdr {
        font-size: 0.68rem;
        font-weight: 700;
        color: #38BDF8;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 2px;
    }

    .nexus-tooltip-title {
        font-size: 0.84rem;
        font-weight: 600;
        color: #F8FAFC;
        margin-bottom: 4px;
    }

    .nexus-tooltip-body {
        font-size: 0.76rem;
        color: #CBD5E1;
        line-height: 1.45;
    }

    /* Streamlit Dataframe modern overrides */
    [data-testid="stDataFrame"] div[role="columnheader"] {
        background: rgba(18, 26, 44, 0.94) !important;
        font-size: 0.75rem !important;
        text-transform: uppercase !important;
        letter-spacing: 0.05em !important;
        color: #BAE6FD !important;
        font-weight: 600 !important;
        border-bottom: 1px solid rgba(56, 189, 248, 0.25) !important;
    }

    [data-testid="stDataFrame"] div[role="row"]:hover {
        background: rgba(56, 189, 248, 0.10) !important;
    }

    /* Respect reduced-motion accessibility preference */
    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
        }
    }

    /* Hide Streamlit default branding */
    #MainMenu, footer { visibility: hidden; }
</style>
""".replace("__BG_LAYER__", _BG_LAYER)

# Series palette on dark (vibrant, colorblind-distinct) matching UI neon-aurora theme
CHART_PALETTE = ["#38BDF8", "#A78BFA", "#F472B6", "#2DD4BF", "#F5B94A", "#818CF8"]

ISO_COUNTRY_MAP = {
    "United States": "US", "United Kingdom": "GB", "France": "FR",
    "China": "CN", "Canada": "CA", "Germany": "DE", "Japan": "JP",
    "India": "IN", "Switzerland": "CH", "Israel": "IL", "Singapore": "SG"
}


def format_country(country_name: str) -> str:
    """Formats full country names to standard 2-letter ISO country codes."""
    if not country_name:
        return "GL"
    return ISO_COUNTRY_MAP.get(country_name, country_name[:2].upper())


def format_context(tokens: Any) -> str:
    """Formats integer token contexts into standard 128k / 2M representations."""
    if not tokens:
        return "0"
    try:
        t = int(tokens)
    except (ValueError, TypeError):
        return str(tokens)

    if t >= 1_000_000:
        m = t / 1_000_000
        return f"{int(m)}M" if m.is_integer() else f"{m:.1f}M"
    elif t >= 1_000:
        k = t / 1_000
        return f"{int(k)}k" if k.is_integer() else f"{k:.1f}k"
    return str(t)


def apply_theme():
    """Injects the complete dark-first SaaS styling system into the Streamlit session."""
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def apply_altair_dark_theme(chart: alt.Chart) -> alt.Chart:
    """Configures Altair charts to match the dark-glass colorful design system with minimum 12px text."""
    return chart.configure(
        background="transparent"
    ).configure_view(
        stroke="transparent"
    ).configure_axis(
        domainColor="rgba(148, 163, 184, 0.25)",
        gridColor="rgba(56, 189, 248, 0.12)",
        gridDash=[2, 4],
        labelColor="#A9B4C7",
        labelFont="Inter, sans-serif",
        labelFontSize=12,
        labelLimit=350,
        titleColor="#F1F5F9",
        titleFont="Inter, sans-serif",
        titleFontSize=13,
        titleFontWeight=500,
        tickColor="rgba(148, 163, 184, 0.25)"
    ).configure_legend(
        labelColor="#A9B4C7",
        labelFont="Inter, sans-serif",
        labelFontSize=12,
        labelLimit=350,
        titleColor="#F1F5F9",
        titleFont="Inter, sans-serif",
        titleFontSize=13
    )
