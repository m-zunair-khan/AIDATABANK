"""
NEXUS AI — Design System & Styling Engine (frontend/styles.py)
==============================================================
Light, minimal, Apple.com-inspired theme:
- Background: #ffffff / #fbfbfd, alternate band #f5f5f7
- Text: #1d1d1f (primary), #6e6e73 (secondary), #86868b (tertiary)
- Single accent: #0071e3 (links #0066cc)
- Status only: green #1a7f37, amber #b25000, red #d70015
- Font: Inter / SF system stack; numbers in tabular figures
- Soft cards (radius 20px, hairline + soft shadow), pill buttons,
  large display headings, generous section spacing (64-96px)
"""

from typing import Any
import streamlit as st
import altair as alt


THEME_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    :root {
        /*__LIGHT_VARS__*/
        --nx-radius: 20px;
        --nx-radius-sm: 12px;
        --font-ui: "Inter", -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif;
        --font-mono: "Inter", -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif;
        --font-code: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
        /* Short aliases (same values) */
        --bg: var(--nx-bg); --surface: var(--nx-surface); --surface-2: var(--nx-surface-2);
        --text: var(--nx-ink); --text-2: var(--nx-muted); --accent: var(--nx-accent);
        --border: var(--nx-line); --shadow: var(--nx-shadow);
        /* Per-use-case tints: illustrations, chips and glows only */
        --uc-coding: #2f7bf6; --uc-writing: #ff6b5b; --uc-research: #8e5cf7; --uc-data: #1fae78;
        --uc-support: #f2a20c; --uc-images: #ef4f97; --uc-automation: #12b3aa;
    }

    @media (prefers-reduced-motion: reduce) {
        *, *::before, *::after {
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
        }
    }

    /* ---------- Base canvas ---------- */
    html, body, [data-testid="stAppViewContainer"], .stApp {
        background: var(--nx-bg) !important;
        color: var(--nx-ink);
        font-family: var(--font-ui);
        -webkit-font-smoothing: antialiased;
        font-feature-settings: "tnum" 1, "cv11" 1;
    }
    p, li, label, span, div { font-family: var(--font-ui); }
    p, li { color: var(--nx-ink-2); line-height: 1.55; }
    a { color: var(--nx-link); text-decoration: none; }
    a:hover { text-decoration: underline; }
    code, pre, kbd { font-family: var(--font-code) !important; }
    code { background: var(--nx-bg-alt) !important; color: var(--nx-ink) !important; border-radius: 6px; padding: 1px 6px; }
    pre { background: var(--nx-bg-alt) !important; border-radius: var(--nx-radius-sm) !important; border: none !important; }

    h1, h2, h3, h4, h5, h6, [data-testid="stHeading"] * {
        color: var(--nx-ink) !important;
        font-family: var(--font-ui) !important;
        letter-spacing: -0.022em;
    }
    h1 { font-size: clamp(2.4rem, 5vw, 3.5rem) !important; font-weight: 700 !important; line-height: 1.07 !important; }
    h2 { font-size: clamp(1.8rem, 3.4vw, 2.5rem) !important; font-weight: 700 !important; line-height: 1.1 !important; }
    h3 { font-size: 1.6rem !important; font-weight: 600 !important; margin-top: 1.2rem !important; }
    h4 { font-size: 1.25rem !important; font-weight: 600 !important; margin-top: 1rem !important; }
    [data-testid="stHeaderActionElements"], .stMarkdown a.anchor-link { display: none !important; }

    /* ---------- Streamlit chrome ---------- */
    #MainMenu, footer, [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
    [data-testid="stDecoration"], .stDeployButton,
    [data-testid="stToolbarActions"], [data-testid="manage-app-button"] {
        display: none !important;
        visibility: hidden !important;
    }
    [data-testid="stHeader"] {
        background: transparent !important;
        backdrop-filter: none !important;
        -webkit-backdrop-filter: none !important;
        border-bottom: none !important;
        z-index: 999990 !important;
        pointer-events: none !important;
    }
    [data-testid="stHeader"] button,
    [data-testid="stHeader"] a { color: var(--nx-ink) !important; pointer-events: auto !important; }
    [data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapseButton"] button,
    [data-testid="stSidebarCollapsedControl"] button {
        background: var(--nx-accent) !important;
        border: 1px solid var(--nx-accent) !important;
        color: var(--nx-on-accent) !important;
        border-radius: 10px !important;
        min-width: 34px !important;
        min-height: 34px !important;
        display: inline-flex !important;
        align-items: center !important;
        justify-content: center !important;
        box-shadow: 0 2px 8px color-mix(in srgb, var(--nx-accent) 35%, transparent) !important;
        transition: background 0.16s ease, border-color 0.16s ease, transform 0.12s ease !important;
        z-index: 999995 !important;
    }
    [data-testid="stExpandSidebarButton"]:hover,
    [data-testid="stSidebarCollapseButton"] button:hover,
    [data-testid="stSidebarCollapsedControl"] button:hover {
        background: var(--nx-accent-hover) !important;
        border-color: var(--nx-accent-hover) !important;
    }
    [data-testid="stExpandSidebarButton"] *,
    [data-testid="stSidebarCollapseButton"] *,
    [data-testid="stSidebarCollapsedControl"] * {
        color: var(--nx-on-accent) !important;
        fill: var(--nx-on-accent) !important;
    }

    .block-container, [data-testid="stMainBlockContainer"] {
        max-width: 1180px !important;
        padding-top: 1.0rem !important;
        padding-bottom: 4rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
    }
    [data-testid="stVerticalBlock"] { gap: 0.9rem; }

    /* ---------- Sidebar navigation ---------- */
    [data-testid="stSidebar"] {
        background: var(--nx-bg-soft) !important;
        border-right: 1px solid var(--nx-line) !important;
    }
    [data-testid="stSidebar"] * { color: var(--nx-ink); }
    [data-testid="stSidebarNavSeparator"] { border-color: var(--nx-line) !important; }
    [data-testid="stNavSectionHeader"], [data-testid="stSidebarNav"] header, [data-testid="stSidebarNav"] [data-testid="stNavSectionHeader"] {
        color: var(--nx-faint) !important;
        font-size: 0.72rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }
    [data-testid="stSidebarNavLink"] {
        border-radius: 10px !important;
        padding: 6px 10px !important;
    }
    [data-testid="stSidebarNavLink"]:hover { background: var(--nx-hover) !important; }
    [data-testid="stSidebarNavLink"][aria-current="page"], [data-testid="stSidebarNavLink"][data-active="true"] {
        background: var(--nx-accent-soft) !important;
        box-shadow: inset 3px 0 0 var(--nx-accent) !important;
    }
    [data-testid="stSidebarNavLink"][aria-current="page"] span { color: var(--nx-accent) !important; font-weight: 600 !important; }

    /* ---------- Brand ---------- */
    .nexus-brand-diamond { color: var(--nx-ink); font-size: 1.1rem; margin-right: 6px; }
    .nexus-brand-wordmark { color: var(--nx-ink); font-weight: 700; letter-spacing: -0.02em; font-size: 1.15rem; }

    /* ---------- Hero ---------- */
    .nx-hero {
        text-align: center;
        padding: 4px 8px 6px 8px;
        max-width: 860px;
        margin: 0 auto;
    }
    .nx-hero-eyebrow, .nexus-hero-eyebrow {
        display: inline-block;
        font-size: 0.85rem;
        font-weight: 600;
        color: var(--nx-amber);
        letter-spacing: 0.01em;
        margin-bottom: 14px;
    }
    .nx-hero-title, .nexus-hero-title {
        font-size: clamp(3rem, 7.5vw, 5.4rem);
        font-weight: 700;
        line-height: 1.03;
        letter-spacing: -0.035em;
        color: var(--nx-ink);
        margin: 0 0 16px 0;
    }
    .nx-hero-sub, .nexus-hero-sub {
        font-size: clamp(1.1rem, 2vw, 1.45rem);
        line-height: 1.4;
        color: var(--nx-muted);
        font-weight: 400;
        margin: 0 auto 8px auto;
        max-width: 680px;
    }
    .nx-statline {
        text-align: center;
        font-size: 0.92rem;
        color: var(--nx-muted);
        margin: 6px 0 0 0;
    }
    .nx-statline b { color: var(--nx-ink); font-weight: 600; }
    .nx-section { margin-top: 80px; }
    .nx-section-title {
        font-size: clamp(1.8rem, 3.4vw, 2.5rem);
        font-weight: 700;
        letter-spacing: -0.025em;
        color: var(--nx-ink);
        line-height: 1.1;
        margin: 0 0 6px 0;
    }
    .nx-section-sub { font-size: 1.05rem; color: var(--nx-muted); margin: 0 0 22px 0; }
    .nx-spacer-lg { height: 72px; }
    .nx-spacer { height: 32px; }

    /* ---------- Logos ---------- */
    .nx-logo {
        display: inline-flex; align-items: center; justify-content: center;
        background: var(--nx-logo-tile); border-radius: 12px;
        box-shadow: 0 0 0 1px var(--nx-hairline), 0 2px 6px rgba(0, 0, 0, 0.04);
        flex-shrink: 0; vertical-align: middle;
    }
    .nx-logo img { display: block; object-fit: contain; }
    .nx-logo-strip {
        display: flex; flex-wrap: wrap; justify-content: center; gap: 14px 28px;
        padding: 20px 0 4px 0;
    }
    .nx-logo-strip-item { display: flex; align-items: center; gap: 10px; font-size: 0.92rem; color: var(--nx-ink-2); font-weight: 500; }

    /* ---------- Matchup cards ---------- */
    .nx-matchup {
        background: var(--nx-bg-alt);
        border-radius: var(--nx-radius);
        padding: 26px 22px 20px 22px;
        text-align: center;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .nx-matchup:hover { transform: translateY(-2px); box-shadow: var(--nx-shadow); }
    .nx-matchup-logos { display: flex; justify-content: center; align-items: center; gap: 14px; margin-bottom: 14px; }
    .nx-vs { font-size: 0.8rem; font-weight: 600; color: var(--nx-faint); text-transform: lowercase; }
    .nx-matchup-title { font-size: 1.05rem; font-weight: 600; color: var(--nx-ink); line-height: 1.3; }
    .nx-matchup-sub { font-size: 0.85rem; color: var(--nx-muted); margin-top: 4px; }

    /* ---------- Compare hero ---------- */
    .nx-vs-hero {
        display: flex; flex-wrap: wrap; justify-content: center; align-items: center;
        gap: 18px 28px; padding: 36px 16px 30px 16px; margin: 8px 0 12px 0;
        background: var(--nx-bg-alt); border-radius: 28px;
    }
    .nx-vs-model { display: flex; flex-direction: column; align-items: center; gap: 10px; min-width: 150px; max-width: 240px; text-align: center; }
    .nx-vs-name { font-size: clamp(1.15rem, 2.2vw, 1.6rem); font-weight: 700; letter-spacing: -0.02em; color: var(--nx-ink); line-height: 1.15; }
    .nx-vs-prov { font-size: 0.85rem; color: var(--nx-muted); }
    .nx-vs-sep { font-size: 1.1rem; font-weight: 600; color: var(--nx-faint); }

    /* ---------- Comparison table ---------- */
    .nx-ctable-wrap { overflow-x: auto; border-radius: var(--nx-radius); box-shadow: var(--nx-shadow); background: var(--nx-surface); }
    table.nx-ctable { width: 100%; border-collapse: collapse; font-size: 0.95rem; }
    table.nx-ctable th, table.nx-ctable td { padding: 14px 18px; text-align: left; border-bottom: 1px solid var(--nx-line); vertical-align: middle; }
    table.nx-ctable thead th { font-weight: 600; color: var(--nx-ink); background: var(--nx-surface); font-size: 0.92rem; }
    table.nx-ctable thead th .nx-th-model { display: flex; align-items: center; gap: 10px; }
    table.nx-ctable tbody th { font-weight: 500; color: var(--nx-muted); width: 24%; white-space: nowrap; }
    table.nx-ctable tbody td { color: var(--nx-ink); font-variant-numeric: tabular-nums; }
    table.nx-ctable tbody tr:last-child th, table.nx-ctable tbody tr:last-child td { border-bottom: none; }
    table.nx-ctable td.nx-best { color: var(--nx-accent); font-weight: 600; }
    table.nx-ctable td.nx-best::after { content: "Best"; margin-left: 8px; font-size: 0.68rem; font-weight: 600; color: var(--nx-accent); background: var(--nx-accent-soft); padding: 2px 8px; border-radius: 999px; vertical-align: 1px; }
    .nx-caption { font-size: 0.82rem; color: var(--nx-faint); margin-top: 8px; }

    /* ---------- Legacy onboarding / welcome blocks ---------- */
    .nexus-onboard-hero { text-align: center; padding: 40px 8px 20px 8px; }
    .nexus-onboard-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin: 20px 0; }
    @media (max-width: 760px) { .nexus-onboard-grid { grid-template-columns: 1fr; } }
    .nexus-onboard-card {
        background: var(--nx-bg-alt); border-radius: var(--nx-radius); padding: 22px 22px;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
    }
    .nexus-onboard-card:hover { transform: translateY(-2px); box-shadow: var(--nx-shadow); }
    .nexus-onboard-card-hdr { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
    .nexus-onboard-icon { font-size: 1.2rem; }
    .nexus-onboard-card-title { font-size: 1.05rem; font-weight: 600; color: var(--nx-ink); }
    .nexus-onboard-card-desc { font-size: 0.92rem; color: var(--nx-muted); line-height: 1.5; }
    .nexus-steps-strip { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 14px 0; color: var(--nx-muted); font-size: 0.9rem; }
    .nexus-step-pill { background: var(--nx-bg-alt); color: var(--nx-ink); border-radius: 999px; padding: 6px 14px; font-size: 0.85rem; font-weight: 500; }
    .nexus-auth-banner {
        background: var(--nx-bg-alt); border-radius: var(--nx-radius); padding: 18px 20px; margin-bottom: 12px;
        color: var(--nx-ink); font-weight: 600; font-size: 1.05rem;
    }

    /* ---------- Page header ---------- */
    .nexus-page-title { font-size: clamp(2.2rem, 4.6vw, 3.2rem); font-weight: 700; letter-spacing: -0.03em; color: var(--nx-ink); line-height: 1.07; margin: 0 0 8px 0; }
    .nexus-page-desc { font-size: 1.15rem; color: var(--nx-muted); line-height: 1.45; margin: 0 0 12px 0; max-width: 760px; }
    .nexus-help-box { background: var(--nx-bg-alt); border-radius: var(--nx-radius); padding: 18px 22px; margin: 8px 0 16px 0; border: none; }
    .nexus-help-title { font-weight: 600; color: var(--nx-ink); font-size: 0.98rem; margin-bottom: 4px; }
    .nexus-help-desc { color: var(--nx-muted); font-size: 0.92rem; line-height: 1.5; }

    /* ---------- Inputs ---------- */
    input[type="text"], input[type="number"], input[type="password"], textarea {
        color: var(--nx-ink) !important;
        font-family: var(--font-ui) !important;
    }
    [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div, .stNumberInput [data-baseweb="input"] {
        background: var(--nx-field) !important;
        border-radius: 12px !important;
    }
    [data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within {
        border-color: var(--nx-accent) !important;
        box-shadow: 0 0 0 4px var(--nx-focus) !important;
    }
    textarea { font-size: 1.02rem !important; line-height: 1.5 !important; }
    [data-baseweb="tag"] { background: var(--nx-accent-soft) !important; border-radius: 999px !important; }
    [data-baseweb="tag"] span { color: var(--nx-accent) !important; }
    [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] { background: var(--nx-surface-2) !important; border-radius: 14px !important; box-shadow: var(--nx-shadow-hover) !important; }
    [data-testid="stWidgetLabel"] p, label p { color: var(--nx-ink) !important; font-weight: 500 !important; font-size: 0.92rem !important; }

    /* ---------- Buttons (pill) ---------- */
    .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, .stLinkButton > a,
    button[data-testid^="stBaseButton"] {
        border-radius: 999px !important;
        font-family: var(--font-ui) !important;
        font-weight: 500 !important;
        font-size: 0.95rem !important;
        padding: 0.55rem 1.25rem !important;
        min-height: 2.6rem;
        box-shadow: none !important;
        transition: background 0.18s ease, color 0.18s ease, transform 0.12s ease !important;
    }
    button[kind="primary"], button[data-testid="stBaseButton-primary"], .stFormSubmitButton > button[kind="primaryFormSubmit"] {
        background: var(--nx-accent) !important;
        border: 1px solid var(--nx-accent) !important;
        color: #ffffff !important;
    }
    button[kind="primary"] *, button[data-testid="stBaseButton-primary"] * { color: #ffffff !important; }
    button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { background: var(--nx-accent-hover) !important; border-color: var(--nx-accent-hover) !important; }
    button[kind="secondary"], button[data-testid="stBaseButton-secondary"], .stDownloadButton > button, button[kind="secondaryFormSubmit"] {
        background: var(--nx-bg-alt) !important;
        border: 1px solid transparent !important;
        color: var(--nx-ink) !important;
    }
    button[kind="secondary"]:hover, button[data-testid="stBaseButton-secondary"]:hover, .stDownloadButton > button:hover {
        background: var(--nx-btn-hover) !important;
        color: var(--nx-ink) !important;
    }
    button[kind="tertiary"], button[data-testid="stBaseButton-tertiary"] { color: var(--nx-link) !important; background: transparent !important; }
    .stButton > button:active { transform: scale(0.98); }
    button:focus-visible { outline: none !important; box-shadow: 0 0 0 4px var(--nx-focus-strong) !important; }

    /* ---------- Tabs ---------- */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px; background: var(--nx-bg-alt); border-radius: 999px; padding: 4px; width: fit-content; max-width: 100%;
        overflow-x: auto; border: none !important;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 999px !important; padding: 8px 18px !important; height: auto !important;
        color: var(--nx-muted) !important; background: transparent !important; border: none !important;
    }
    .stTabs [data-baseweb="tab"] p { font-weight: 500 !important; font-size: 0.92rem !important; color: inherit !important; }
    .stTabs [data-baseweb="tab"]:hover { color: var(--nx-ink) !important; }
    .stTabs [aria-selected="true"] { background: var(--nx-tab-active) !important; color: var(--nx-ink) !important; box-shadow: 0 1px 4px rgba(0,0,0,0.08) !important; }
    .stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none !important; }
    .stTabs [data-baseweb="tab-panel"] { padding-top: 24px !important; }

    /* Tabs (Streamlit >= 1.5x react-aria markup) */
    .stTabs [role="tablist"] {
        display: inline-flex !important; gap: 4px; background: var(--nx-bg-alt); border-radius: 999px;
        padding: 4px; width: fit-content; max-width: 100%; overflow-x: auto; border: none !important; box-shadow: none !important;
    }
    .stTabs [data-testid="stTab"] {
        border-radius: 999px !important; padding: 8px 18px !important; color: var(--nx-muted) !important;
        background: transparent !important; border: none !important; box-shadow: none !important;
    }
    .stTabs [data-testid="stTab"] p { font-weight: 500 !important; font-size: 0.92rem !important; color: inherit !important; }
    .stTabs [data-testid="stTab"]:hover { color: var(--nx-ink) !important; }
    .stTabs [data-testid="stTab"][aria-selected="true"] { background: var(--nx-tab-active) !important; color: var(--nx-ink) !important; box-shadow: 0 1px 4px rgba(0,0,0,0.10) !important; }
    .stTabs [data-testid="stTab"]::after, .stTabs [data-testid="stTab"]::before { display: none !important; }
    .stTabs [role="tabpanel"] { padding-top: 24px !important; }

    /* ---------- Metrics / expanders / alerts ---------- */
    [data-testid="stMetric"] { background: var(--nx-bg-alt); border-radius: var(--nx-radius); padding: 18px 20px; border: none; }
    [data-testid="stMetricLabel"] p { color: var(--nx-muted) !important; font-size: 0.85rem !important; }
    [data-testid="stMetricValue"] { color: var(--nx-ink) !important; font-weight: 700 !important; letter-spacing: -0.02em; }
    [data-testid="stExpander"] details, [data-testid="stExpander"] {
        border-radius: 18px !important; border: 1px solid var(--nx-line) !important; background: var(--nx-surface) !important;
        box-shadow: none !important;
    }
    [data-testid="stExpander"] summary { padding: 14px 18px !important; }
    [data-testid="stExpander"] summary p { font-weight: 600 !important; color: var(--nx-ink) !important; font-size: 1rem !important; }
    [data-testid="stAlert"], [data-testid="stAlertContainer"] { border-radius: 16px !important; border: none !important; }
    [data-testid="stToast"] { border-radius: 16px !important; box-shadow: var(--nx-shadow-hover) !important; background: var(--nx-surface-2) !important; }
    hr { border: none !important; border-top: 1px solid var(--nx-line) !important; margin: 40px 0 !important; }
    [data-testid="stCaptionContainer"] p, .stCaption p { color: var(--nx-faint) !important; }

    /* ---------- Badges ---------- */
    .nexus-badge {
        display: inline-flex; align-items: center; gap: 4px; padding: 3px 10px; border-radius: 999px;
        font-size: 0.74rem; font-weight: 500; background: var(--nx-bg-alt); color: var(--nx-ink-2);
        margin: 2px 4px 2px 0; border: none;
    }
    .badge-neutral { background: var(--nx-bg-alt); color: var(--nx-ink-2); }
    .badge-lime { background: rgba(26, 127, 55, 0.10); color: var(--nx-green); }
    .badge-low { background: var(--nx-accent-soft); color: var(--nx-accent); }
    .badge-med { background: rgba(178, 80, 0, 0.10); color: var(--nx-amber); }
    .badge-high { background: rgba(215, 0, 21, 0.08); color: var(--nx-red); }
    .nexus-best-badge, .winner-badge, .nexus-savings-badge {
        display: inline-block; font-size: 0.68rem; font-weight: 600; color: var(--nx-accent);
        background: var(--nx-accent-soft); padding: 2px 8px; border-radius: 999px; margin-left: 6px;
    }
    .nexus-term { border-bottom: 1px dotted var(--nx-faint); cursor: help; }
    .nexus-tip { position: relative; cursor: help; color: var(--nx-faint); }

    /* ---------- Cards (shared) ---------- */
    .nexus-model-card, .nexus-match-card, .nexus-compare-card, .nexus-kpi-card, .nexus-insight-card, .nexus-spec-card {
        background: var(--nx-surface);
        border-radius: var(--nx-radius);
        box-shadow: var(--nx-shadow);
        border: none !important;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
        position: relative;
    }
    .nexus-model-card:hover, .nexus-match-card:hover, .nexus-compare-card:hover,
    .nexus-kpi-card:hover, .nexus-insight-card:hover, .nexus-spec-card:hover {
        transform: translateY(-2px); box-shadow: var(--nx-shadow-hover);
    }
    .nexus-model-card { padding: 22px 24px; margin-bottom: 16px; }
    .nexus-match-grid { display: grid; gap: 16px; }
    .nexus-match-card { padding: 24px 26px; margin-bottom: 18px; }
    .nexus-match-card.best-card { box-shadow: 0 0 0 2px var(--nx-accent), var(--nx-shadow); }
    .nexus-match-header { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; margin-bottom: 8px; }
    .nexus-match-title { font-size: 1.25rem; font-weight: 600; color: var(--nx-ink); letter-spacing: -0.015em; }
    .nexus-match-cost { font-size: 1.4rem; font-weight: 700; color: var(--nx-ink); white-space: nowrap; }

    .nexus-kpi-card, .nexus-insight-card { padding: 20px 22px; background: var(--nx-bg-alt); box-shadow: none; }
    .nexus-kpi-card:hover, .nexus-insight-card:hover { box-shadow: none; transform: none; }
    .nexus-kpi-label-row, .nexus-insight-label-row { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-bottom: 6px; }
    .nexus-kpi-label, .nexus-insight-label { font-size: 0.82rem; font-weight: 500; color: var(--nx-muted); letter-spacing: 0; text-transform: none; }
    .nexus-kpi-val, .nexus-insight-val { font-size: 1.75rem; font-weight: 700; color: var(--nx-ink); letter-spacing: -0.02em; line-height: 1.15; word-break: break-word; }
    .nexus-insight-desc { font-size: 0.85rem; color: var(--nx-muted); margin-top: 6px; line-height: 1.45; }
    .nexus-kpi-icon, .nexus-card-info-badge {
        display: inline-flex; align-items: center; justify-content: center; width: 18px; height: 18px; border-radius: 50%;
        font-size: 0.7rem; color: var(--nx-faint); border: 1px solid var(--nx-line-2); cursor: help; flex-shrink: 0;
    }
    /* Single-accent: accent variants are all neutral now */
    .nexus-accent-0, .nexus-accent-1, .nexus-accent-2, .nexus-accent-3, .nexus-accent-4, .nexus-accent-5 { border: none !important; }

    /* Tooltips on cards */
    .nexus-card-tooltip {
        position: absolute; bottom: calc(100% + 10px); left: 50%;
        transform: translateX(-50%) translateY(4px);
        min-width: 220px; max-width: 280px;
        background: var(--nx-surface-2);
        border-radius: 14px; padding: 12px 14px;
        box-shadow: 0 0 0 1px var(--nx-hairline), 0 18px 40px rgba(0, 0, 0, 0.14);
        z-index: 99999999 !important; pointer-events: none; opacity: 0; visibility: hidden;
        transition: opacity 0.2s ease, transform 0.2s ease; text-align: left;
    }
    .nexus-card-pos-first .nexus-card-tooltip { left: 0 !important; transform: translateY(4px) !important; }
    .nexus-card-pos-last .nexus-card-tooltip { left: auto !important; right: 0 !important; transform: translateY(4px) !important; }
    .nexus-insight-card:hover .nexus-card-tooltip, .nexus-kpi-card:hover .nexus-card-tooltip {
        opacity: 1 !important; visibility: visible !important; transform: translateX(-50%) translateY(0) !important;
    }
    .nexus-card-pos-first:hover .nexus-card-tooltip, .nexus-card-pos-last:hover .nexus-card-tooltip { transform: translateY(0) !important; }
    .nexus-tooltip-hdr { font-size: 0.68rem; font-weight: 600; color: var(--nx-accent); letter-spacing: 0.04em; text-transform: uppercase; margin-bottom: 2px; }
    .nexus-tooltip-title { font-size: 0.86rem; font-weight: 600; color: var(--nx-ink); margin-bottom: 4px; }
    .nexus-tooltip-body { font-size: 0.8rem; color: var(--nx-muted); line-height: 1.45; }
    [data-testid="stHorizontalBlock"], div[data-testid="column"], [data-testid="stColumn"] { overflow: visible !important; }

    /* ---------- Compare (legacy detail cards) ---------- */
    .nexus-compare-grid { display: grid; gap: 16px; }
    .nexus-compare-card { padding: 22px 22px; margin-bottom: 12px; }
    .nexus-compare-header { margin-bottom: 12px; display: flex; flex-direction: column; gap: 4px; }
    .nexus-compare-title { font-size: 1.2rem; font-weight: 600; color: var(--nx-ink); letter-spacing: -0.015em; }
    .nexus-compare-meta { font-size: 0.82rem; color: var(--nx-muted); }
    .nexus-compare-section-title { font-size: 0.72rem; font-weight: 600; color: var(--nx-faint); letter-spacing: 0.06em; text-transform: uppercase; margin: 14px 0 4px 0; }
    .nexus-compare-row { display: flex; justify-content: space-between; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--nx-line); font-size: 0.88rem; }
    .nexus-compare-row:last-child { border-bottom: none; }
    .nexus-compare-label { color: var(--nx-muted); }
    .nexus-compare-val { color: var(--nx-ink); font-weight: 500; text-align: right; }

    /* ---------- Spec grid ---------- */
    .nexus-spec-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin: 12px 0; }
    .nexus-spec-card { padding: 16px 18px; background: var(--nx-bg-alt); box-shadow: none; }
    .nexus-spec-card:hover { box-shadow: none; transform: none; }
    .nexus-spec-card-label { font-size: 0.8rem; color: var(--nx-muted); margin-bottom: 4px; }
    .nexus-spec-card-val { font-size: 1.05rem; font-weight: 600; color: var(--nx-ink); }

    /* ---------- Verdict ---------- */
    .nexus-verdict-box { background: var(--nx-bg-alt); border-radius: 24px; padding: 28px 30px; margin: 16px 0; border: none !important; }
    .nexus-verdict-header { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: 12px; }
    .nexus-verdict-tag { font-size: 0.72rem; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; color: var(--nx-amber); }
    .nexus-verdict-title { font-size: 1.4rem; font-weight: 700; color: var(--nx-ink); letter-spacing: -0.02em; }
    .nexus-verdict-body { font-size: 0.98rem; color: var(--nx-ink-2); line-height: 1.6; }
    .nexus-verdict-body strong, .nexus-verdict-body b { color: var(--nx-ink); }

    .nexus-winner-strip { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; }
    .nexus-winner-item { background: var(--nx-bg-alt); border-radius: var(--nx-radius); padding: 18px 20px; border: none !important; }
    .nexus-winner-label { font-size: 0.8rem; color: var(--nx-muted); margin-bottom: 4px; }
    .nexus-winner-name { font-size: 1.15rem; font-weight: 600; color: var(--nx-ink); letter-spacing: -0.01em; }
    .nexus-winner-sub { font-size: 0.85rem; color: var(--nx-accent); margin-top: 2px; }
    .nexus-suite-banner { background: var(--nx-bg-alt); border-radius: var(--nx-radius); padding: 16px 20px; color: var(--nx-ink-2); margin: 12px 0; border: none !important; }

    /* ---------- Bars / ranks ---------- */
    .nexus-bar-track { background: var(--nx-btn-hover); border-radius: 999px; height: 6px; overflow: hidden; }
    .nexus-bar-fill { background: var(--nx-accent); height: 100%; border-radius: 999px; }
    .nexus-rank-pill { display: inline-flex; align-items: center; justify-content: center; min-width: 26px; height: 26px; border-radius: 999px; font-size: 0.8rem; font-weight: 600; background: var(--nx-bg-alt); color: var(--nx-ink); }
    .nexus-rank-pill.gold { background: var(--nx-ink); color: var(--nx-bg); }
    .nexus-rank-pill.silver { background: var(--nx-muted); color: var(--nx-bg); }
    .nexus-rank-pill.bronze { background: var(--nx-faint); color: var(--nx-bg); }
    .nexus-rank-pill.plain { background: var(--nx-bg-alt); color: var(--nx-ink); }
    .nexus-preset-btn { border-radius: 999px; }

    /* ---------- Profile hero ---------- */
    .nexus-profile-hero {
        display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
        background: var(--nx-bg-alt); border: 1px solid var(--nx-line);
        border-radius: var(--nx-radius); padding: 20px 24px; margin-bottom: 16px;
    }
    .nexus-avatar {
        width: 52px; height: 52px; border-radius: 50%; flex-shrink: 0;
        background: var(--nx-accent); color: var(--nx-on-accent);
        display: flex; align-items: center; justify-content: center;
        font-weight: 700; font-size: 1.15rem; letter-spacing: 0.02em;
    }

    /* ---------- HTML tables ---------- */
    .nexus-table-container { overflow-x: auto; max-height: 540px; overflow-y: auto; border-radius: var(--nx-radius); background: var(--nx-surface); box-shadow: var(--nx-shadow); border: 1px solid var(--nx-line) !important; }
    .nexus-table { width: 100%; border-collapse: collapse; font-size: 0.9rem; }
    .nexus-table th { position: sticky; top: 0; z-index: 2; text-align: left; font-weight: 600; color: var(--nx-muted); font-size: 0.74rem; letter-spacing: 0.04em; text-transform: uppercase; padding: 12px 14px; border-bottom: 1px solid var(--nx-line); background: var(--nx-bg-alt); white-space: nowrap; }
    .nexus-table th.num, .nexus-table td.num { text-align: right; font-variant-numeric: tabular-nums; }
    .nexus-table td { padding: 12px 14px; border-bottom: 1px solid var(--nx-line); color: var(--nx-ink); }
    .nexus-table tr:last-child td { border-bottom: none; }
    .nexus-table tbody tr:hover td { background: var(--nx-bg-soft); }
    .nexus-table td.winner-cell { color: var(--nx-accent); font-weight: 600; }

    /* ---------- Dataframes ---------- */
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        border-radius: 16px; overflow: hidden; border: 1px solid var(--nx-line);
    }
    [data-testid="stElementToolbar"] { opacity: 0.6; }

    /* Live search (components v2 host) */
    .nexus-live-search-wrap { background: var(--nx-field); }

    /* Sliders / toggles accent */
    .stSlider [role="slider"] { background: #ffffff !important; box-shadow: 0 1px 4px rgba(0,0,0,0.25) !important; border: none !important; }
</style>
"""


# Single-accent palette: Apple blue first, then neutral greys so extra series stay quiet.
CHART_PALETTE = ["#0071e3", "#86868b", "#5ac8fa", "#1d1d1f", "#a1a1a6", "#0040a0", "#c7c7cc", "#34aadc"]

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


THEME_MODES = ["System", "Light", "Dark"]

# Light: Apple.com palette. Dark: Apple dark (system grays, #0a84ff accent).
LIGHT_VARS = """
        --nx-bg: #ffffff; --nx-bg-alt: #f5f5f7; --nx-bg-soft: #fbfbfd;
        --nx-surface: #ffffff; --nx-surface-2: #ffffff; --nx-field: #ffffff; --nx-input: #f5f5f7; --nx-tab-active: #ffffff;
        --nx-ink: #1d1d1f; --nx-ink-2: #424245; --nx-muted: #515154; --nx-faint: #6e6e73;
        --nx-line: #e5e5ea; --nx-line-2: #d2d2d7; --nx-hairline: rgba(0, 0, 0, 0.06);
        --nx-hover: rgba(0, 0, 0, 0.04); --nx-btn-hover: #e8e8ed;
        --nx-accent: #0071e3; --nx-accent-hover: #0077ed; --nx-link: #0066cc;
        --nx-accent-soft: rgba(0, 113, 227, 0.08); --nx-on-accent: #ffffff;
        --nx-focus: rgba(0, 113, 227, 0.15); --nx-focus-strong: rgba(0, 113, 227, 0.30);
        --nx-green: #1a7f37; --nx-amber: #b25000; --nx-red: #d70015;
        --nx-header-bg: rgba(255, 255, 255, 0.82); --nx-logo-tile: #ffffff;
        --nx-logo-filter: none; --nx-grid-filter: none; --nx-glow-alpha: 0.28; --nx-tint-mix: 11%; --nx-glow-mix: 32%;
        --nx-alert-info: rgba(0, 113, 227, 0.08); --nx-alert-ok: rgba(26, 127, 55, 0.09); --nx-alert-warn: rgba(178, 80, 0, 0.09); --nx-alert-err: rgba(215, 0, 21, 0.08);
        --nx-shadow: 0 2px 8px rgba(0, 0, 0, 0.04), 0 12px 32px rgba(0, 0, 0, 0.06);
        --nx-shadow-hover: 0 4px 14px rgba(0, 0, 0, 0.06), 0 20px 44px rgba(0, 0, 0, 0.09);
        color-scheme: light;
"""

DARK_VARS = """
        --nx-bg: #000000; --nx-bg-alt: #1c1c1e; --nx-bg-soft: #0e0e10;
        --nx-surface: #1c1c1e; --nx-surface-2: #2c2c2e; --nx-field: #1c1c1e; --nx-input: #1c1c1e; --nx-tab-active: #3a3a3c;
        --nx-ink: #f5f5f7; --nx-ink-2: #e5e5ea; --nx-muted: #b0b0b6; --nx-faint: #98989d;
        --nx-line: #38383a; --nx-line-2: #48484a; --nx-hairline: rgba(255, 255, 255, 0.08);
        --nx-hover: rgba(255, 255, 255, 0.06); --nx-btn-hover: #3a3a3c;
        --nx-accent: #0a84ff; --nx-accent-hover: #409cff; --nx-link: #2997ff;
        --nx-accent-soft: rgba(10, 132, 255, 0.18); --nx-on-accent: #ffffff;
        --nx-focus: rgba(10, 132, 255, 0.30); --nx-focus-strong: rgba(10, 132, 255, 0.45);
        --nx-green: #30d158; --nx-amber: #ff9f0a; --nx-red: #ff453a;
        --nx-header-bg: rgba(22, 22, 23, 0.80); --nx-logo-tile: #f2f2f7;
        --nx-logo-filter: none; --nx-grid-filter: invert(0.92) hue-rotate(180deg); --nx-glow-alpha: 0.40; --nx-tint-mix: 20%; --nx-glow-mix: 48%;
        --nx-alert-info: rgba(10, 132, 255, 0.16); --nx-alert-ok: rgba(48, 209, 88, 0.14); --nx-alert-warn: rgba(255, 159, 10, 0.15); --nx-alert-err: rgba(255, 69, 58, 0.15);
        --nx-shadow: 0 2px 8px rgba(0, 0, 0, 0.50), 0 12px 32px rgba(0, 0, 0, 0.40);
        --nx-shadow-hover: 0 4px 14px rgba(0, 0, 0, 0.60), 0 20px 44px rgba(0, 0, 0, 0.50);
        color-scheme: dark;
"""

THEME_CSS = THEME_CSS.replace("/*__LIGHT_VARS__*/", LIGHT_VARS)

# Streamlit widgets: route their surfaces and ink through the variables so they
# stay readable in dark mode (Streamlit's own theme stays "light" in config.toml).
WIDGET_CSS = """
<style>
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stBottomBlockContainer"] { background: var(--nx-bg) !important; color: var(--nx-ink) !important; }
    [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] strong, [data-testid="stText"] { color: var(--nx-ink); }
    [data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { color: var(--nx-ink-2); }
    [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p, .stCaption { color: var(--nx-muted) !important; }
    [data-testid="stSidebarCollapseButton"] svg, [data-testid="stSidebarCollapseButton"] span,
    [data-testid="stExpandSidebarButton"] svg, [data-testid="stExpandSidebarButton"] span,
    [data-testid="stSidebarCollapsedControl"] svg, [data-testid="stSidebarCollapsedControl"] span,
    [data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"],
    [data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"] { color: var(--nx-on-accent) !important; fill: var(--nx-on-accent) !important; }
    [data-testid="stSidebarNavLink"] span, [data-testid="stSidebarNavLink"] svg { color: var(--nx-ink-2); }

    /* Text fields, selects, number inputs (Streamlit 1.5x+ react-aria markup + legacy baseweb) */
    [data-testid="stTextInputRootElement"], [data-testid="stTextAreaRootElement"], [data-testid="stNumberInputContainer"],
    [data-testid="stSelectbox"] [role="group"], [data-testid="stMultiSelect"] [role="group"], [data-testid="stDateInput"] [role="group"],
    [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
        background: var(--nx-input) !important; border-color: var(--nx-line) !important; color: var(--nx-ink) !important;
        transition: border-color 0.18s ease, box-shadow 0.18s ease;
    }
    [data-testid="stTextInputRootElement"]:focus-within, [data-testid="stTextAreaRootElement"]:focus-within, [data-testid="stNumberInputContainer"]:focus-within,
    [data-testid="stSelectbox"] [role="group"]:focus-within, [data-testid="stMultiSelect"] [role="group"]:focus-within {
        border-color: var(--nx-accent) !important; box-shadow: 0 0 0 4px var(--nx-focus) !important;
    }
    input, textarea { background: transparent !important; color: var(--nx-ink) !important; caret-color: var(--nx-accent); }
    input::placeholder, textarea::placeholder { color: var(--nx-faint) !important; opacity: 1; }
    [data-testid="stSelectbox"] [role="group"] *, [data-testid="stMultiSelect"] [role="group"] span,
    [data-testid="stMultiSelect"] [role="group"] div { color: var(--nx-ink); }
    [data-testid="stSelectbox"] svg, [data-testid="stMultiSelect"] svg, [data-testid="stTextInputRootElement"] svg { color: var(--nx-muted) !important; }
    [data-testid="stNumberInputStepUp"], [data-testid="stNumberInputStepDown"] { background: transparent !important; color: var(--nx-ink) !important; }
    [data-testid="stNumberInputStepUp"]:hover, [data-testid="stNumberInputStepDown"]:hover { background: var(--nx-btn-hover) !important; }
    [data-testid="stNumberInputStepUp"] svg, [data-testid="stNumberInputStepDown"] svg { color: var(--nx-ink) !important; }

    /* Dropdown menus / popovers / tooltips */
    [role="listbox"], [data-baseweb="popover"] > div, [data-baseweb="menu"], [data-testid="stSelectboxVirtualDropdown"],
    #portal [role="dialog"], #portal [role="menu"] { background: var(--nx-surface-2) !important; color: var(--nx-ink) !important; }
    [role="option"], [role="option"] *, [role="menuitem"], [role="menuitem"] * { color: var(--nx-ink) !important; }
    [role="option"]:hover, [role="option"][data-focused="true"], [role="option"][data-hovered="true"],
    [role="option"][aria-selected="true"], [role="menuitem"]:hover { background: var(--nx-hover) !important; }
    [data-baseweb="tooltip"] > div, [data-testid="stTooltipContent"] { background: var(--nx-surface-2) !important; color: var(--nx-ink) !important; }
    [data-testid="stTooltipContent"] * { color: var(--nx-ink) !important; }
    [data-testid="stTooltipHoverTarget"] svg, [data-testid="stTooltipIcon"] svg { color: var(--nx-faint) !important; }

    /* Radio, checkbox, toggle, slider labels */
    [data-testid="stRadioOption"]:not(:has(input:checked)) > div > div:first-child,
    [data-testid="stCheckbox"] label:not(:has(input:checked)) > div:first-of-type {
        background: var(--nx-input) !important; border-color: var(--nx-line-2) !important;
    }
    [data-testid="stRadioOption"] p, [data-testid="stCheckbox"] p { color: var(--nx-ink) !important; }
    [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"], [data-testid="stSliderTickBar"] * { color: var(--nx-muted) !important; }
    [data-testid="stSliderThumbValue"], [data-testid="stSliderThumbValue"] * { color: var(--nx-ink) !important; }

    /* Expanders, forms, alerts, code, dialogs */
    [data-testid="stExpander"] summary, [data-testid="stExpander"] summary:hover { color: var(--nx-ink) !important; background: transparent !important; }
    [data-testid="stExpander"] summary svg { color: var(--nx-muted) !important; }
    [data-testid="stExpanderDetails"] { background: transparent !important; }
    [data-testid="stForm"] { border-color: var(--nx-line) !important; background: transparent !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentInfo"]) { background: var(--nx-alert-info) !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentSuccess"]) { background: var(--nx-alert-ok) !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]) { background: var(--nx-alert-warn) !important; }
    [data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]) { background: var(--nx-alert-err) !important; }
    [data-testid="stAlertContainer"] p, [data-testid="stAlertContainer"] li, [data-testid="stAlertContainer"] strong,
    [data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"] { color: var(--nx-ink) !important; }
    [data-testid="stCode"] pre, [data-testid="stCodeBlock"] pre, .stCode pre { background: var(--nx-bg-alt) !important; }
    [role="dialog"] { background: var(--nx-surface) !important; color: var(--nx-ink) !important; }

    /* Tables & dataframes: the grid draws on canvas, so dark mode inverts it as a whole */
    [data-testid="stDataFrame"] { border-color: var(--nx-line) !important; }
    [data-testid="stDataFrame"] > * { filter: var(--nx-grid-filter); }
    [data-testid="stTable"] table, [data-testid="stTable"] th, [data-testid="stTable"] td { color: var(--nx-ink) !important; border-color: var(--nx-line) !important; background: var(--nx-surface) !important; }
    [data-testid="stMarkdownContainer"] table th, [data-testid="stMarkdownContainer"] table td { color: var(--nx-ink); border-color: var(--nx-line); }

    /* Charts sit on the page background */
    [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"], .vega-embed { background: transparent !important; }

    /* Provider logos: monochrome marks follow the ink colour */
    .nx-logo img.nx-mono { filter: var(--nx-logo-filter); }

    /* Button labels follow their button's colour (primary = white on accent) */
    button [data-testid="stMarkdownContainer"] p, button p { color: inherit !important; }
    button[data-testid^="stBaseButton-primary"] {
        background: var(--nx-accent) !important; border-color: var(--nx-accent) !important; color: var(--nx-on-accent) !important;
    }
    button[data-testid^="stBaseButton-primary"]:hover { background: var(--nx-accent-hover) !important; border-color: var(--nx-accent-hover) !important; }
    button[data-testid^="stBaseButton-primary"] * { color: var(--nx-on-accent) !important; }
    button[data-testid^="stBaseButton-secondary"] { color: var(--nx-ink) !important; }

    /* Theme switch (segmented control) */
    .st-key-ui_theme_sidebar, .st-key-ui_theme_welcome { margin-bottom: 4px; }
    .st-key-ui_theme_welcome { display: flex; justify-content: flex-end; }
    [data-testid="stButtonGroup"] button[data-variant="segmented_control"] {
        padding: 0.3rem 0.6rem !important; min-height: 2rem !important; font-size: 0.8rem !important; white-space: nowrap;
        background: var(--nx-bg-alt) !important; border-color: var(--nx-line) !important; color: var(--nx-muted) !important;
        transition: background 0.18s ease, color 0.18s ease, transform 0.12s ease !important;
    }
    [data-testid="stButtonGroup"] button[data-variant="segmented_control"] * { color: inherit !important; }
    .st-key-ui_theme_sidebar [role="radiogroup"] { flex-wrap: nowrap !important; width: 100%; }
    .st-key-ui_theme_sidebar button[data-variant="segmented_control"] { flex: 1 1 auto; min-width: 0; padding: 0.3rem 0.25rem !important; font-size: 0.74rem !important; letter-spacing: -0.01em; }
    .st-key-ui_theme_sidebar button[data-variant="segmented_control"] [data-testid="stIconMaterial"] { font-size: 0.9rem !important; margin-right: 1px; }
    [data-testid="stButtonGroup"] button[data-variant="segmented_control"]:hover { background: var(--nx-btn-hover) !important; color: var(--nx-ink) !important; }
    [data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] {
        background: var(--nx-tab-active) !important; color: var(--nx-accent) !important; font-weight: 600 !important;
        box-shadow: inset 0 0 0 1px var(--nx-accent) !important;
    }
</style>
"""


# Illustrations, interactive cards, scroll reveal and micro-interactions.
# Pure CSS (no JS): :hover / :active / :focus-within for touch, transitions 150-300 ms,
# @keyframes, and scroll-driven animation inside @supports. All motion sits inside
# prefers-reduced-motion: no-preference, so reduced-motion users get static content.
FX_CSS = """
<style>
    /* ---------- Hero with illustration ---------- */
    .nx-hero.nx-hero-art {
        display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 0.7fr); align-items: center;
        gap: 8px 28px; max-width: 1080px; text-align: left; padding-top: 0;
    }
    .nx-hero-art .nx-hero-sub { margin-left: 0; }
    .nx-hero-visual { position: relative; display: flex; justify-content: center; }
    .nx-hero-visual::before {
        content: ""; position: absolute; inset: 12% 10%; border-radius: 50%;
        background: radial-gradient(closest-side, color-mix(in srgb, var(--nx-accent) var(--nx-glow-mix), transparent), transparent 70%);
        filter: blur(18px); z-index: 0;
    }
    .nx-hero-img { position: relative; z-index: 1; width: 100%; max-width: 260px; height: auto; display: block; }
    @media (max-width: 820px) {
        .nx-hero.nx-hero-art { grid-template-columns: 1fr; text-align: center; }
        .nx-hero-art .nx-hero-sub { margin-left: auto; }
        .nx-hero-visual { order: -1; }
        .nx-hero-img { max-width: 190px; }
    }
    /* One gradient word per hero heading */
    .nx-grad {
        background: linear-gradient(100deg, var(--nx-accent) 0%, var(--uc-research) 55%, var(--uc-images) 100%);
        -webkit-background-clip: text; background-clip: text; color: transparent; -webkit-text-fill-color: transparent;
        padding-right: 0.04em;
    }

    /* ---------- Goal picker (Find a Model) ---------- */
    .nx-goal-head { font-size: 0.82rem; font-weight: 600; color: var(--nx-muted); margin: 4px 0 -4px 2px; }
    [class*="st-key-nxgoal_"] { position: relative; gap: 0 !important; }
    [class*="st-key-nxgoal_"] [data-testid="stElementContainer"]:has(.stButton) {
        position: absolute !important; inset: 0; z-index: 3; margin: 0 !important; width: 100% !important;
    }
    [class*="st-key-nxgoal_"] [data-testid="stElementContainer"]:has(.stButton) :is(div, span, button) { height: 100% !important; width: 100% !important; }
    [class*="st-key-nxgoal_"] .stButton, [class*="st-key-nxgoal_"] .stButton > button {
        width: 100% !important; height: 100% !important; min-height: 0 !important;
        opacity: 0 !important; cursor: pointer; padding: 0 !important;
    }
    .nx-goal {
        --uc: var(--nx-accent);
        background: var(--nx-surface); border-radius: 20px; padding: 10px 8px 12px 8px; text-align: center;
        box-shadow: 0 0 0 1px var(--nx-hairline), 0 1px 3px rgba(0, 0, 0, 0.04);
        transition: transform 0.22s ease, box-shadow 0.22s ease, background-color 0.22s ease;
    }
    .nx-goal-art {
        aspect-ratio: 1 / 1; border-radius: 16px; display: grid; place-items: center; overflow: hidden;
        background: color-mix(in srgb, var(--uc) var(--nx-tint-mix), transparent);
        max-width: 150px; margin: 0 auto;
    }
    .nx-goal-art img { width: 86%; height: auto; transition: transform 0.25s ease; }
    .nx-goal-label { margin-top: 8px; font-size: 0.86rem; font-weight: 600; color: var(--nx-ink); line-height: 1.2; transition: color 0.2s ease; }
    [class*="st-key-nxgoal_"]:hover .nx-goal, [class*="st-key-nxgoal_"]:focus-within .nx-goal {
        transform: translateY(-4px);
        box-shadow: 0 0 0 1px color-mix(in srgb, var(--uc) 35%, transparent), 0 14px 32px color-mix(in srgb, var(--uc) var(--nx-glow-mix), transparent);
    }
    [class*="st-key-nxgoal_"]:hover .nx-goal-art img, [class*="st-key-nxgoal_"]:focus-within .nx-goal-art img { transform: scale(1.08) rotate(-4deg); }
    [class*="st-key-nxgoal_"]:hover .nx-goal-label { color: var(--uc); }
    [class*="st-key-nxgoal_"]:active .nx-goal { transform: translateY(-1px) scale(0.97); }
    [class*="st-key-nxgoal_"]:has(button:focus-visible) .nx-goal { box-shadow: 0 0 0 3px var(--uc), 0 14px 32px color-mix(in srgb, var(--uc) var(--nx-glow-mix), transparent); }
    .nx-goal.is-selected { box-shadow: 0 0 0 2px var(--uc), 0 10px 26px color-mix(in srgb, var(--uc) 26%, transparent); }
    .nx-goal.is-selected .nx-goal-label { color: var(--uc); }

    /* Use-case tints (illustrations, chips and highlights only) */
    .nx-uc-coding { --uc: var(--uc-coding); } .nx-uc-writing { --uc: var(--uc-writing); }
    .nx-uc-research { --uc: var(--uc-research); } .nx-uc-data { --uc: var(--uc-data); }
    .nx-uc-support { --uc: var(--uc-support); } .nx-uc-images { --uc: var(--uc-images); }
    .nx-uc-automation { --uc: var(--uc-automation); }
    .nx-uc-chip {
        display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px 3px 4px; border-radius: 999px;
        font-size: 0.78rem; font-weight: 600; color: var(--uc);
        background: color-mix(in srgb, var(--uc) var(--nx-tint-mix), transparent);
        transition: background-color 0.18s ease;
    }
    .nx-uc-chip img { width: 22px; height: 22px; }
    .nx-uc-chip:hover { background: color-mix(in srgb, var(--uc) 22%, transparent); }

    /* Example prompt chips: hover tint in their use-case colour */
    [class*="_ex_prompt_"] button { transition: background-color 0.18s ease, color 0.18s ease, transform 0.12s ease !important; }
    [class*="_ex_prompt_0"] button:hover { background: color-mix(in srgb, var(--uc-coding) 14%, var(--nx-bg-alt)) !important; color: var(--uc-coding) !important; }
    [class*="_ex_prompt_1"] button:hover { background: color-mix(in srgb, var(--uc-support) 16%, var(--nx-bg-alt)) !important; color: var(--nx-ink) !important; }
    [class*="_ex_prompt_2"] button:hover { background: color-mix(in srgb, var(--uc-research) 14%, var(--nx-bg-alt)) !important; color: var(--uc-research) !important; }
    [class*="_ex_prompt_3"] button:hover { background: color-mix(in srgb, var(--uc-automation) 14%, var(--nx-bg-alt)) !important; color: var(--nx-ink) !important; }
    [class*="_ex_prompt_4"] button:hover { background: color-mix(in srgb, var(--uc-writing) 14%, var(--nx-bg-alt)) !important; color: var(--uc-writing) !important; }
    [class*="_ex_prompt_"] button:hover * { color: inherit !important; }
    .nexus-badge { transition: background-color 0.18s ease, color 0.18s ease; }
    .nexus-badge.badge-neutral:hover { background: var(--nx-accent-soft); }

    /* ---------- Provider logo strip: hover / tap card ---------- */
    .nx-logo-strip-item { position: relative; padding: 6px 10px; border-radius: 14px; cursor: default; outline: none;
        transition: background-color 0.18s ease; }
    .nx-logo-strip-item:hover, .nx-logo-strip-item:focus, .nx-logo-strip-item:focus-within { background: var(--nx-hover); }
    .nx-logo-strip-item:focus-visible { box-shadow: 0 0 0 3px var(--nx-focus-strong); }
    .nx-logo-strip-item .nx-logo { transition: transform 0.22s ease; }
    .nx-logo-strip-item:hover .nx-logo, .nx-logo-strip-item:focus .nx-logo { transform: translateY(-2px) scale(1.06); }
    .nx-pop {
        position: absolute; top: calc(100% + 8px); left: 50%; z-index: 50; min-width: 190px; max-width: 240px;
        transform: translate(-50%, 4px); opacity: 0; visibility: hidden; pointer-events: none;
        background: var(--nx-surface-2); color: var(--nx-ink); border-radius: 14px; padding: 10px 12px; text-align: left;
        box-shadow: 0 0 0 1px var(--nx-hairline), 0 16px 36px rgba(0, 0, 0, 0.16);
        transition: opacity 0.2s ease, transform 0.2s ease, visibility 0.2s;
    }
    .nx-logo-strip-item:hover .nx-pop, .nx-logo-strip-item:focus .nx-pop, .nx-logo-strip-item:focus-within .nx-pop {
        opacity: 1; visibility: visible; transform: translate(-50%, 0);
    }
    .nx-pop-count { display: block; font-size: 0.95rem; font-weight: 700; color: var(--nx-ink); letter-spacing: -0.01em; }
    .nx-pop-line { display: block; font-size: 0.78rem; color: var(--nx-muted); margin-top: 3px; line-height: 1.35; }
    .nx-pop-line b { color: var(--nx-ink); font-weight: 600; }

    /* ---------- Matchup cards: logos slide toward "vs", card lifts ---------- */
    .nx-matchup-logos .nx-logo, .nx-vs { transition: transform 0.25s ease, color 0.2s ease; }
    [class*="st-key-nxmu_"]:hover .nx-matchup, [class*="st-key-nxmu_"]:focus-within .nx-matchup, .nx-matchup:hover {
        transform: translateY(-3px); box-shadow: var(--nx-shadow-hover);
    }
    [class*="st-key-nxmu_"]:hover .nx-matchup-logos .nx-logo:first-child, .nx-matchup:hover .nx-matchup-logos .nx-logo:first-child,
    [class*="st-key-nxmu_"]:active .nx-matchup-logos .nx-logo:first-child { transform: translateX(9px) rotate(-5deg); }
    [class*="st-key-nxmu_"]:hover .nx-matchup-logos .nx-logo:last-child, .nx-matchup:hover .nx-matchup-logos .nx-logo:last-child,
    [class*="st-key-nxmu_"]:active .nx-matchup-logos .nx-logo:last-child { transform: translateX(-9px) rotate(5deg); }
    [class*="st-key-nxmu_"]:hover .nx-vs, .nx-matchup:hover .nx-vs { transform: scale(1.2); color: var(--nx-accent); }

    /* ---------- Empty state ---------- */
    .nx-empty { text-align: center; padding: 18px 12px 6px 12px; }
    .nx-empty-art { width: 132px; height: auto; display: inline-block; }
    .nx-empty-title { font-size: 1.05rem; font-weight: 600; color: var(--nx-ink); margin-top: 4px; }
    .nx-empty-sub { font-size: 0.88rem; color: var(--nx-muted); margin-top: 2px; }

    /* ---------- Micro-interactions ---------- */
    button[data-testid^="stBaseButton"]:active, .stButton > button:active, .stDownloadButton > button:active,
    .stFormSubmitButton > button:active, [data-testid="stButtonGroup"] button:active { transform: scale(0.97); }
    a:focus-visible, [tabindex]:focus-visible, summary:focus-visible { outline: 2px solid var(--nx-accent); outline-offset: 2px; border-radius: 8px; }
    [data-testid="stButtonGroup"] button:focus-visible { box-shadow: 0 0 0 3px var(--nx-focus-strong) !important; }
    .nexus-winner-item, .nexus-model-card, .nexus-match-card, .nexus-verdict-box {
        transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.24s ease;
    }
    .nexus-winner-item:hover { transform: translateY(-2px); box-shadow: var(--nx-shadow); }

    @media (prefers-reduced-motion: no-preference) {
        @keyframes nx-float { 0%, 100% { transform: translateY(0) rotate(0deg); } 50% { transform: translateY(-10px) rotate(-1.5deg); } }
        @keyframes nx-enter {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        .nx-hero-text, .nexus-page-title { animation: nx-enter 0.55s cubic-bezier(0.22, 1, 0.36, 1) both; }
        .nexus-page-desc, .nx-statline { animation: nx-enter 0.6s cubic-bezier(0.22, 1, 0.36, 1) 0.08s both; }
        .nx-hero-img { animation: nx-enter 0.6s cubic-bezier(0.22, 1, 0.36, 1) 0.1s both, nx-float 6.5s ease-in-out 0.6s infinite; }
        .nx-empty-art { animation: nx-float 7s ease-in-out infinite; }

        @supports (animation-timeline: view()) {
            @keyframes nx-reveal {
                from { opacity: 0; transform: translateY(38px) scale(0.97); }
                to { opacity: 1; transform: translateY(0) scale(1); }
            }
            @keyframes nx-parallax { from { translate: 0 0; opacity: 1; } to { translate: 0 -70px; opacity: 0.35; } }
            .nx-section, .nx-section-title, .nx-section-sub, .nx-matchup, .nexus-onboard-card,
            .nx-logo-strip, .nx-goal, .nexus-steps-strip, .nexus-winner-item, .nexus-verdict-box,
            .nexus-model-card, .nexus-match-card, .nexus-table-container, .nx-footer, [data-testid="stExpander"] {
                animation: nx-reveal cubic-bezier(0.22, 1, 0.36, 1) both;
                animation-timeline: view();
                animation-range: entry 0% cover 30%;
            }
            .nx-hero-visual {
                animation: nx-parallax linear both;
                animation-timeline: view();
                animation-range: exit 0% exit 100%;
            }
        }
        html { scroll-behavior: smooth; }
    }
</style>
"""


# Equal-height card rows, brand marks, auth card and footer.
LAYOUT_CSS = """
<style>
    /* ---------- Equal-height card rows (card fills the column, button pinned to the bottom) ---------- */
    [class*="st-key-nxeq_"] [data-testid="stHorizontalBlock"] { align-items: stretch !important; }
    [class*="st-key-nxeq_"] [data-testid="stColumn"] { display: flex !important; flex-direction: column !important; }
    [class*="st-key-nxeq_"] [data-testid="stColumn"] > div,
    [class*="st-key-nxeq_"] [data-testid="stColumn"] [data-testid="stLayoutWrapper"],
    [class*="st-key-nxeq_"] [data-testid="stColumn"] [data-testid="stVerticalBlock"] {
        flex: 1 1 auto !important; display: flex !important; flex-direction: column !important;
    }
    [class*="st-key-nxeq_"] [data-testid="stElementContainer"]:has(.nx-eq-card) { flex: 1 1 auto !important; display: flex !important; flex-direction: column; }
    [class*="st-key-nxeq_"] [data-testid="stElementContainer"]:has(.nx-eq-card) > *,
    [class*="st-key-nxeq_"] [data-testid="stHtml"]:has(.nx-eq-card) { flex: 1 1 auto; display: flex; flex-direction: column; }
    [class*="st-key-nxeq_"] .nx-eq-card { flex: 1 1 auto; height: 100%; box-sizing: border-box; }
    [class*="st-key-nxeq_"] [data-testid="stElementContainer"]:has(.stButton) { margin-top: auto !important; flex: 0 0 auto !important; }

    /* ---------- Brand ---------- */
    .nx-brandbar { display: flex; align-items: center; gap: 10px; color: var(--nx-ink); line-height: 0; }
    .nx-brandbar > span { line-height: normal; }
    .nx-brand-mark { flex-shrink: 0; display: block; border-radius: 23%; }
    .nx-wordmark { display: inline-flex; align-items: center; color: var(--nx-ink); line-height: 1; }
    .nx-wordmark-text { color: currentColor; font-weight: 700; letter-spacing: -0.02em; white-space: nowrap; }
    .nx-wordmark-text span { font-weight: 500; margin-left: 0.28em; }
    .nx-hero-eyebrow.nx-brand-eyebrow {
        display: inline-flex; align-items: center; gap: 8px; flex-wrap: wrap;
        color: var(--nx-muted); font-weight: 500;
    }
    .nx-brand-eyebrow b { color: var(--nx-ink); font-weight: 700; letter-spacing: -0.01em; }
    .nx-eyebrow-dot { color: var(--nx-faint); }
    @media (max-width: 820px) { .nx-hero-eyebrow.nx-brand-eyebrow { justify-content: center; } }

    /* ---------- Footer ---------- */
    .nx-footer {
        margin-top: 88px; padding: 22px 2px 4px 2px; border-top: 1px solid var(--nx-line);
        display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px 24px;
        font-size: 0.85rem; color: var(--nx-muted);
    }
    .nx-footer-brand { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
    .nx-footer-brand b { color: var(--nx-ink); font-weight: 700; letter-spacing: -0.01em; }
    .nx-footer-tag { color: var(--nx-muted); }
    .nx-footer-note { color: var(--nx-faint); }

    /* ---------- Auth card (Welcome) ---------- */
    .st-key-nxauth {
        width: 100%; max-width: 460px; margin-left: auto; margin-right: auto; box-sizing: border-box;
        background: var(--nx-surface); border: 1px solid var(--nx-line); border-radius: 26px;
        box-shadow: var(--nx-shadow); padding: 30px 30px 22px 30px; gap: 14px !important;
    }
    .nx-auth-head { text-align: center; padding: 2px 0 4px 0; }
    .nx-auth-logo { display: flex; justify-content: center; margin-bottom: 14px; }
    .nx-auth-logo img { border-radius: 11px; box-shadow: 0 6px 18px color-mix(in srgb, #8e5cf7 28%, transparent); }
    .nx-auth-title { font-size: 1.6rem; font-weight: 700; letter-spacing: -0.025em; color: var(--nx-ink); line-height: 1.15; }
    .nx-auth-sub { font-size: 0.92rem; color: var(--nx-muted); line-height: 1.45; margin-top: 6px; }
    .st-key-welcome_auth_mode, .st-key-welcome_auth_mode [data-testid="stButtonGroup"], .st-key-welcome_auth_mode [data-testid="stButtonGroup"] > div { width: 100% !important; }
    .st-key-welcome_auth_mode [role="radiogroup"] {
        display: flex !important; flex-wrap: nowrap !important; width: 100% !important; max-width: none !important;
        background: var(--nx-bg-alt); border-radius: 999px; padding: 3px; gap: 3px; box-sizing: border-box;
        box-shadow: inset 0 0 0 1px var(--nx-line);
    }
    .st-key-welcome_auth_mode button[data-variant="segmented_control"] {
        flex: 1 1 0 !important; min-width: 0 !important; justify-content: center;
        border: none !important; border-radius: 999px !important; background: transparent !important;
        min-height: 2.25rem !important; font-size: 0.9rem !important; font-weight: 500 !important;
    }
    .st-key-welcome_auth_mode button[data-variant="segmented_control"][aria-checked="true"] {
        background: var(--nx-tab-active) !important; color: var(--nx-ink) !important; font-weight: 600 !important;
        box-shadow: 0 1px 4px rgba(0,0,0,0.14) !important;
    }
    .st-key-nxauth [data-testid="stForm"] { border: none !important; padding: 0 !important; background: transparent !important; }
    .st-key-nxauth [data-testid="stForm"] [data-testid="stVerticalBlock"] { gap: 14px; }
    .st-key-nxauth [data-testid="stWidgetLabel"] p { font-size: 0.86rem !important; font-weight: 600 !important; color: var(--nx-ink) !important; white-space: normal; }
    .st-key-nxauth [data-testid="stFormSubmitButton"] button { min-height: 2.9rem !important; margin-top: 6px; font-size: 0.98rem !important; }
    .nx-auth-hint { text-align: center; font-size: 0.8rem; color: var(--nx-muted); margin-top: -4px; }
    .nx-auth-foot { display: flex; justify-content: center; padding-top: 6px; border-top: 1px solid var(--nx-hairline); margin-top: 2px; }
    .nx-status-pill {
        display: inline-flex; align-items: center; gap: 7px; margin-top: 10px;
        font-size: 0.76rem; font-weight: 500; color: var(--nx-muted);
        background: var(--nx-bg-alt); border: 1px solid var(--nx-line); border-radius: 999px; padding: 4px 11px;
    }
    .nx-status-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--nx-amber); flex-shrink: 0; }
    @media (max-width: 640px) { .st-key-nxauth { padding: 24px 18px 18px 18px; } }
</style>
"""


def resolve_theme_mode(mode=None) -> str:
    """'Light', 'Dark' or 'System' (from st.session_state['ui_theme'] when not given)."""
    if mode is None:
        try:
            mode = st.session_state.get("ui_theme", "System")
        except Exception:
            mode = "System"
    return mode if mode in THEME_MODES else "System"


def theme_mode_css(mode: str) -> str:
    """Variable block that forces or follows the colour scheme."""
    mode = resolve_theme_mode(mode)
    if mode == "Dark":
        return f"<style>:root {{{DARK_VARS}}}</style>"
    if mode == "Light":
        return f"<style>:root {{{LIGHT_VARS}}}</style>"
    return f"<style>@media (prefers-color-scheme: dark) {{ :root {{{DARK_VARS}}} }}</style>"


def apply_theme(mode=None):
    """Injects the Apple-style design system plus the light/dark variable block."""
    st.markdown(THEME_CSS, unsafe_allow_html=True)
    st.markdown(WIDGET_CSS, unsafe_allow_html=True)
    st.markdown(FX_CSS, unsafe_allow_html=True)
    st.markdown(LAYOUT_CSS, unsafe_allow_html=True)
    st.markdown(theme_mode_css(mode), unsafe_allow_html=True)


_CHART_COLORS = {
    # Light: ink on white
    "Light": dict(domain="#d2d2d7", grid="#ececf0", label="#6e6e73", title="#1d1d1f", legend="#424245", tick="#d2d2d7"),
    # Dark: Apple dark grays
    "Dark": dict(domain="#48484a", grid="#2c2c2e", label="#a1a1a6", title="#f5f5f7", legend="#d1d1d6", tick="#48484a"),
    # System: mid greys that read on both white and black, transparent background
    "System": dict(domain="#8e8e93", grid="rgba(142,142,147,0.22)", label="#8e8e93", title="#8e8e93", legend="#8e8e93", tick="#8e8e93"),
}


_CHART_PALETTES = {
    "Light": CHART_PALETTE,
    "Dark": ["#0a84ff", "#8e8e93", "#64d2ff", "#e5e5ea", "#636366", "#409cff", "#aeaeb2", "#5ac8fa"],
    "System": ["#0a84ff", "#8e8e93", "#5ac8fa", "#636366", "#aeaeb2", "#2f6fd6", "#c7c7cc", "#34aadc"],
}


def chart_palette(mode=None) -> list:
    """Series colours that stay visible on the resolved background."""
    return list(_CHART_PALETTES[resolve_theme_mode(mode)])


def chart_colors(mode=None) -> dict:
    return _CHART_COLORS[resolve_theme_mode(mode)]


def apply_light_chart_theme(chart: alt.Chart, mode=None) -> alt.Chart:
    """Minimal Altair styling for the resolved colour mode: no border, faint grid, Inter labels (>=12px)."""
    c = chart_colors(mode)
    return chart.configure(
        background="transparent",
        font="Inter, -apple-system, BlinkMacSystemFont, sans-serif",
    ).configure_view(
        stroke="transparent"
    ).configure_axis(
        domainColor=c["domain"],
        gridColor=c["grid"],
        labelColor=c["label"],
        labelFontSize=12,
        labelLimit=350,
        titleColor=c["title"],
        titleFontSize=13,
        titleFontWeight=500,
        tickColor=c["tick"],
    ).configure_legend(
        labelColor=c["legend"],
        labelFontSize=12,
        labelLimit=350,
        titleColor=c["title"],
        titleFontSize=13,
        symbolType="circle",
    ).configure_title(
        color=c["title"], fontSize=15, fontWeight=600, anchor="start"
    )


def apply_altair_dark_theme(chart: alt.Chart) -> alt.Chart:
    """Backward-compatible name used across app_ui.py; applies the chart theme for the active mode."""
    return apply_light_chart_theme(chart)
