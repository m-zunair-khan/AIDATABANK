"""
NEXUS AI — Frontier Model Intelligence & Enterprise Registry
============================================================
Commercial-grade AI intelligence platform and model analytics engine.
Unified with pure-Python DSA algorithms and backed by a 19-table relational schema.
Design System: Cosmic Obsidian + Neon Aurora (Frosted Glass, Electric Cyan & Violet).
Data Access: Exclusively through data.py layer.
"""

import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import html
import base64
import importlib
import inspect
import time
import re

# Centralized Data Layer & Styling
import backend.data_layer as data
import backend.auth as auth
from backend.currencies import CURRENCIES
from backend.services.requirement_interpreter import (
    interpret_natural_language,
    USE_CASE_LABELS,
    VALID_USE_CASES,
    VALID_CAPABILITIES,
    VALID_PRIORITIES,
)
from frontend.styles import (
    apply_theme, apply_altair_dark_theme, THEME_MODES, chart_palette,
    format_country, format_context,
    CHART_PALETTE
)
from frontend.ui_kit import (
    provider_logo, logo_img, logo_strip,
    illustration_img, empty_state_html, USE_CASE_ART,
    brand_mark, brand_wordmark, BRAND_MARK_PATH, BRAND_MARK_PNG, BRAND_TAGLINE,
)

# Refresh cached backend modules automatically after Streamlit Cloud hot-deploys
import backend.services.requirement_interpreter as _ri_mod
if (
    "required_capabilities" not in inspect.signature(data.get_recommendations).parameters
    or not hasattr(data, "discover_models")
    or "suggested_model_names" not in inspect.signature(data.discover_models).parameters
    or not hasattr(data, "get_value_rankings")
    or "suggested_model_names" not in getattr(_ri_mod.InterpretedRequirements, "model_fields", {})
    or not hasattr(auth, "request_password_reset")
    or not hasattr(auth, "complete_password_reset")
):
    import config as _cfg_mod
    import backend.services.backend_service as _bs_mod
    import backend.services as _services_mod
    importlib.reload(_cfg_mod)
    importlib.reload(_bs_mod)
    importlib.reload(_ri_mod)
    importlib.reload(_services_mod)
    importlib.reload(data)
    importlib.reload(auth)
    interpret_natural_language = _ri_mod.interpret_natural_language


def render_html(html_str: str):
    """Safely renders HTML in Streamlit."""
    if hasattr(st, "html"):
        st.html(html_str)
    else:
        clean_lines = [line.strip() for line in html_str.strip().splitlines() if line.strip()]
        cleaned_html = "".join(clean_lines)
        st.markdown(cleaned_html, unsafe_allow_html=True)


def _md_inline_to_html(text: str) -> str:
    """Escape text and convert **bold** markers to <strong> for HTML-rendered copy."""
    safe = html.escape(str(text))
    parts = safe.split("**")
    if len(parts) == 1:
        return safe
    return "".join(f"<strong>{part}</strong>" if idx % 2 else part for idx, part in enumerate(parts))


# --- Page Configuration ---
st.set_page_config(
    page_title="NEXUS AI — Model Registry",
    page_icon=BRAND_MARK_PNG,
    layout="wide",
    initial_sidebar_state="auto"
)

# Apply the design system in the chosen colour mode (System / Light / Dark)
if st.session_state.get("ui_theme") not in THEME_MODES:
    st.session_state["ui_theme"] = "System"
apply_theme(st.session_state["ui_theme"])
CHART_PALETTE = chart_palette(st.session_state["ui_theme"])

_THEME_ICONS = {"System": ":material/contrast:", "Light": ":material/light_mode:", "Dark": ":material/dark_mode:"}


def _on_theme_change(widget_key: str) -> None:
    val = st.session_state.get(widget_key)
    if val in THEME_MODES:
        st.session_state["ui_theme"] = val
    else:
        # Segmented controls can be deselected; keep the current mode selected.
        st.session_state[widget_key] = st.session_state.get("ui_theme", "System")


def render_theme_control(location: str) -> None:
    """System / Light / Dark switch, stored in st.session_state['ui_theme']."""
    widget_key = f"ui_theme_{location}"
    if st.session_state.get(widget_key) != st.session_state["ui_theme"]:
        st.session_state[widget_key] = st.session_state["ui_theme"]
    st.segmented_control(
        "Appearance",
        THEME_MODES,
        key=widget_key,
        format_func=lambda m: f"{_THEME_ICONS[m]} {m}",
        on_change=_on_theme_change,
        args=(widget_key,),
        label_visibility="collapsed" if location == "welcome" else "visible",
        help="System follows your device setting. Light and Dark force a mode.",
    )


def _push_flash(message: str, icon: str = "✅") -> None:
    """Persist a toast + success banner across st.rerun()."""
    st.session_state["_flash_msg"] = (message, icon)


if "_flash_msg" in st.session_state and st.session_state["_flash_msg"]:
    _f_msg, _f_icon = st.session_state.pop("_flash_msg")
    st.toast(_f_msg, icon=_f_icon)
    st.success(_f_msg)


@st.cache_resource
def _get_live_search_component():
    """Register a zero-dependency live keyup search bar (Streamlit components.v2)."""
    if not (hasattr(st, "components") and hasattr(st.components, "v2")):
        return None
    html = """
    <div class="nexus-live-search-wrap">
        <span class="nexus-live-search-icon">🔍</span>
        <input
            id="nexus-live-search-input"
            type="text"
            autocomplete="off"
            spellcheck="false"
            placeholder="Search by name, provider, or architecture (e.g. Claude, DeepSeek, GPT-4, Gemini)..."
        />
        <button id="nexus-live-search-clear" type="button" title="Clear search">✕</button>
    </div>
    """
    css = """
    .nexus-live-search-wrap {
        position: relative;
        display: flex;
        align-items: center;
        width: 100%;
        background: var(--nx-surface, #ffffff);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(0, 113, 227, 0.24);
        border-radius: 10px;
        padding: 0 10px 0 12px;
        box-sizing: border-box;
        transition: border-color 0.18s ease, box-shadow 0.18s ease;
    }
    .nexus-live-search-wrap:focus-within {
        border-color: var(--nx-accent, #0071e3);
        box-shadow: 0 0 0 2px rgba(0, 113, 227, 0.30);
    }
    .nexus-live-search-icon {
        font-size: 0.9rem;
        margin-right: 8px;
        opacity: 0.7;
        user-select: none;
    }
    #nexus-live-search-input {
        flex: 1;
        background: transparent;
        border: none;
        outline: none;
        color: var(--nx-ink, #1d1d1f);
        font-size: 0.92rem;
        font-family: inherit;
        padding: 9px 4px;
        width: 100%;
    }
    #nexus-live-search-input::placeholder {
        color: var(--nx-faint, #86868b);
    }
    #nexus-live-search-clear {
        display: none;
        background: transparent;
        border: none;
        color: var(--nx-faint, #86868b);
        cursor: pointer;
        font-size: 0.85rem;
        padding: 4px 6px;
        border-radius: 4px;
    }
    #nexus-live-search-clear:hover {
        color: var(--nx-ink, #1d1d1f);
        background: var(--nx-line, #e5e5ea);
    }
    """
    js = """
    export default function(component) {
        const { data, setStateValue, parentElement } = component;
        const input = parentElement.querySelector('#nexus-live-search-input');
        const clearBtn = parentElement.querySelector('#nexus-live-search-clear');
        if (!input) return;

        const updateClearBtn = () => {
            if (clearBtn) {
                clearBtn.style.display = input.value ? 'inline-block' : 'none';
            }
        };

        const initVal = (data && typeof data.value === 'string') ? data.value : '';
        if (input.value !== initVal && document.activeElement !== input) {
            input.value = initVal;
        }
        updateClearBtn();

        let timer = null;
        input.oninput = () => {
            updateClearBtn();
            if (timer) clearTimeout(timer);
            const val = input.value;
            timer = setTimeout(() => {
                setStateValue('query', val);
            }, 150);
        };
        input.onkeydown = (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                if (timer) clearTimeout(timer);
                setStateValue('query', input.value);
            }
        };
        if (clearBtn) {
            clearBtn.onclick = () => {
                if (timer) clearTimeout(timer);
                input.value = '';
                updateClearBtn();
                setStateValue('query', '');
                input.focus();
            };
        }
    }
    """
    return st.components.v2.component(
        "nexus_live_search",
        html=html,
        css=css,
        js=js,
        isolate_styles=True,
    )


# ==============================================================================
# SHARED SESSION STATE INITIALIZATION (Fixed Keys)
# ==============================================================================
if "session_id" not in st.session_state:
    st.session_state.session_id = f"nexus-{int(time.time())}"

if "currency" not in st.session_state:
    st.session_state.currency = "USD ($)"

if "selected_models" not in st.session_state:
    st.session_state.selected_models = 1

if "compare_list" not in st.session_state:
    st.session_state.compare_list = [1, 2]

if "view_mode" not in st.session_state:
    st.session_state.view_mode = "Table"

if "active_preset" not in st.session_state:
    st.session_state.active_preset = "All"

if "dismissed_help" not in st.session_state:
    st.session_state.dismissed_help = {}

if "matcher_results" not in st.session_state:
    st.session_state.matcher_results = None

if "search_counter" not in st.session_state:
    st.session_state.search_counter = 0

if "form_reset_nonce" not in st.session_state:
    st.session_state.form_reset_nonce = 0

if "filter_counter" not in st.session_state:
    st.session_state.filter_counter = 0

if "dsa_sort_algorithm" not in st.session_state:
    st.session_state.dsa_sort_algorithm = "merge"

if "saved_analytics_presets" not in st.session_state:
    st.session_state.saved_analytics_presets = {}

if "auth_user_id" not in st.session_state:
    st.session_state.auth_user_id = None

if "auth_user" not in st.session_state:
    st.session_state.auth_user = None

if "auth_role" not in st.session_state:
    st.session_state.auth_role = "guest"

if "auth_token" not in st.session_state:
    st.session_state.auth_token = None

# Restore login session across browser refreshes via DB-backed ?sid= token
if not st.session_state.get("auth_user") and "sid" in st.query_params:
    _restored_user = auth.validate_session_token(st.query_params.get("sid", ""))
    if _restored_user:
        st.session_state.auth_user_id = _restored_user["user_id"]
        st.session_state.auth_user = _restored_user["username"]
        st.session_state.auth_role = _restored_user["role"]
        st.session_state.auth_token = st.query_params.get("sid")
    else:
        st.query_params.pop("sid", None)
elif st.session_state.get("auth_user") and st.session_state.get("auth_token"):
    if st.query_params.get("sid") != st.session_state.auth_token:
        st.query_params["sid"] = st.session_state.auth_token


def _set_auth_session(user_info: dict) -> None:
    """Persist authenticated user in session_state and URL query param."""
    token = auth.create_session_token(user_info["user_id"])
    st.session_state.auth_user_id = user_info["user_id"]
    st.session_state.auth_user = user_info["username"]
    st.session_state.auth_role = user_info["role"]
    st.session_state.auth_token = token
    st.query_params["sid"] = token


def _clear_auth_session() -> None:
    """Revoke DB session token and reset session_state to signed-out state."""
    auth.revoke_session_token(st.session_state.get("auth_token"))
    st.session_state.auth_user_id = None
    st.session_state.auth_user = None
    st.session_state.auth_role = "guest"
    st.session_state.auth_token = None
    st.query_params.pop("sid", None)


def is_logged_in() -> bool:
    return bool(st.session_state.get("auth_user"))


def is_admin() -> bool:
    return st.session_state.get("auth_role") == "admin"


def render_guest_gate(action_label: str, key_prefix: str):
    """Show a sign-in prompt if an unauthenticated user reaches a gated action."""
    st.info(f"Please sign in or create a free account to {action_label}.")
    if st.button(f"Sign In / Sign Up to {action_label}", key=f"{key_prefix}_gate_btn", type="primary"):
        _clear_auth_session()
        st.rerun()


def _render_export_bar(records, filename_base: str, key_prefix: str, label: str = "") -> None:
    """Render login-gated Export CSV and Export JSON buttons for any table or chart dataset."""
    if records is None:
        return
    df_exp = records if isinstance(records, pd.DataFrame) else pd.DataFrame(records)
    if df_exp.empty:
        return

    safe_name = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in filename_base.lower()).strip("_") or "nexus_export"
    st.write("")
    if label:
        st.caption(label)
    ec1, ec2, _ = st.columns([1.6, 1.6, 4.0])
    if is_logged_in():
        csv_bytes = df_exp.to_csv(index=False).encode("utf-8")
        json_str = df_exp.to_json(orient="records", indent=2, default_handler=str)
        with ec1:
            st.download_button(
                "Export CSV",
                data=csv_bytes,
                file_name=f"{safe_name}.csv",
                mime="text/csv",
                key=f"{key_prefix}_csv_dl",
                use_container_width=True,
            )
        with ec2:
            st.download_button(
                "Export JSON",
                data=json_str,
                file_name=f"{safe_name}.json",
                mime="application/json",
                key=f"{key_prefix}_json_dl",
                use_container_width=True,
            )
    else:
        with ec1:
            if st.button("Sign In to Export CSV", key=f"{key_prefix}_csv_gate", use_container_width=True):
                st.switch_page(nav_pages["account"])
        with ec2:
            if st.button("Sign In to Export JSON", key=f"{key_prefix}_json_gate", use_container_width=True):
                st.switch_page(nav_pages["account"])

DEFAULT_FILTERS = {
    "q": "",
    "providers": [],
    "countries": [],
    "capabilities": [],
    "max_budget": 0,
    "min_ctx": 0,
    "sort_by": "Cost: Low to High",
}

if "active_filters" not in st.session_state:
    st.session_state.active_filters = dict(DEFAULT_FILTERS)

curr_info = data.get_currency_info(st.session_state.currency)


# ==============================================================================
# GLOBAL UI COMPONENTS (Header, Stat Cards, Sidebar)
# ==============================================================================

def render_header(page_key: str, page_title: str, page_desc: str, help_title: str = "", help_desc: str = "", show_currency: bool = True):
    """Renders page header, user auth badge, currency selector, and dismissible contextual help."""
    if show_currency:
        col_left, col_curr = st.columns([5, 1.6], vertical_alignment="center")
    else:
        col_left = st.columns([1])[0]
        col_curr = None
    with col_left:
        if is_admin():
            auth_badge = f'<span class="nexus-badge badge-lime" style="font-size: 0.68rem; padding: 2px 8px; border-radius: 5px;">ADMIN · @{st.session_state.auth_user}</span>'
        elif is_logged_in():
            auth_badge = f'<span class="nexus-badge badge-lime" style="font-size: 0.68rem; padding: 2px 8px; border-radius: 5px;">@{st.session_state.auth_user}</span>'
        else:
            auth_badge = '<span class="nexus-badge badge-neutral" style="font-size: 0.68rem; padding: 2px 8px; border-radius: 5px;">Sign In Required</span>'

        render_html(f"""
        <div class="nx-brandbar" style="margin-bottom: 6px;">
            {brand_wordmark(26)}
            {auth_badge}
        </div>
        """)
        if page_title or page_desc:
            st.markdown(f'<div class="nexus-page-title">{page_title}</div><div class="nexus-page-desc">{page_desc}</div>', unsafe_allow_html=True)
    if show_currency:
        with col_curr:
            curr_keys = data.get_available_currencies()
            curr_idx = curr_keys.index(st.session_state.currency) if st.session_state.currency in curr_keys else 0
            selected_curr = st.selectbox(
                "Billing Currency",
                curr_keys,
                index=curr_idx,
                help="Select from the available live currencies (open.er-api.com). Converted across all tables and cost simulations.",
                key=f"curr_sel_{page_key}"
            )
            if selected_curr != st.session_state.currency:
                old_info = data.get_currency_info(st.session_state.currency)
                new_info = data.get_currency_info(selected_curr)
                old_rate = old_info.get("rate") or 1.0
                new_rate = new_info.get("rate") or 1.0
                cur_b = float(st.session_state.active_filters.get("max_budget") or 0)
                if cur_b > 0:
                    st.session_state.active_filters["max_budget"] = float(round((cur_b / old_rate) * new_rate, 2))
                st.session_state.currency = selected_curr
                st.session_state.filter_counter += 1
                st.rerun()
            c_meta = data.get_currency_info(st.session_state.currency)
            if c_meta["code"] != "USD":
                rate_tag = "Live" if c_meta.get("is_live") else "Fallback"
                st.caption(f"{rate_tag}: 1 USD = {c_meta['rate']:.2f} {c_meta['code']}")
            elif c_meta.get("is_live"):
                st.caption(f"Live FX: {c_meta.get('live_count', len(data.get_available_currencies()))} currencies")

    # Dismissible "How to use" guidance card on first visit
    if help_title and not st.session_state.dismissed_help.get(page_key, False):
        h_col, b_col = st.columns([11, 1])
        with h_col:
            render_html(f"""
            <div class="nexus-help-box">
                <div>
                    <div class="nexus-help-title">{help_title}</div>
                    <div class="nexus-help-desc">{help_desc}</div>
                </div>
            </div>
            """)
        with b_col:
            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
            if st.button("✕", key=f"dismiss_btn_{page_key}", help="Dismiss this guide"):
                st.session_state.dismissed_help[page_key] = True
                st.rerun()


def render_stat_cards():
    """Renders 4 spacious, plain-English stat cards with hover explanations."""
    kpi_data = data.get_kpis(st.session_state.currency)
    k1, k2, k3, k4 = st.columns(4)
    cards = [
        ("AI Models Available", str(kpi_data['total_models']), "Total AI tools and models you can browse, compare, and test."),
        ("AI Companies", str(kpi_data['total_providers']), "Leading AI makers (OpenAI, Anthropic, Google, Meta, DeepSeek, and more)."),
        ("Avg Price / 1M Words", kpi_data['avg_input_price_str'], f"Average cost to send ~750,000 words (1M tokens) in {st.session_state.currency}."),
        ("Max Reading Size", kpi_data['max_context_str'], "Largest amount of text the biggest model can read at once (~3,000 pages)."),
    ]
    cols = [k1, k2, k3, k4]
    for idx, (col, (label, val, tooltip)) in enumerate(zip(cols, cards)):
        with col:
            pos_cls = "nexus-card-pos-first" if idx == 0 else ("nexus-card-pos-last" if idx == len(cards) - 1 else "nexus-card-pos-mid")
            render_html(f"""
            <div class="nexus-kpi-card nexus-accent-{idx % 6} {pos_cls}">
                <div class="nexus-kpi-label-row">
                    <span class="nexus-kpi-label">{label}</span>
                    <span class="nexus-card-info-badge">ⓘ</span>
                </div>
                <div class="nexus-kpi-val">{val}</div>
                <div class="nexus-card-tooltip">
                    <div class="nexus-tooltip-hdr">QUICK GUIDE</div>
                    <div class="nexus-tooltip-title">{label}: <span style="color:var(--nx-accent);">{val}</span></div>
                    <div class="nexus-tooltip-body">{tooltip}</div>
                </div>
            </div>
            """)
    st.write("")


# ------------------------------------------------------------------------------
# Provider branding — one shared logo mapping (official Simple Icons assets)
# ------------------------------------------------------------------------------
_PROVIDER_ICONS = {
    "OpenAI": "openai",
    "Anthropic": "claude-color",
    "Google": "gemini-color",
    "Meta": "meta-color",
    "DeepSeek": "deepseek-color",
    "Mistral AI": "mistral-color",
    "Alibaba Qwen": "qwen-color",
    "xAI": "xai",
    "Cohere": "cohere-color",
}

# A few official LobeHub marks are monochrome and use ``fill="currentColor"``.
# Loaded through an <img>, ``currentColor`` resolves to black, which disappears on
# our dark theme (especially in the dataframe/canvas renderer). We inline these two
# paths as white SVGs so OpenAI and xAI stay crisp on every dark surface.
_MONO_LOGO_PATHS = {
    "openai": (
        "M9.205 8.658v-2.26c0-.19.072-.333.238-.428l4.543-2.616c.619-.357 1.356-.523 "
        "2.117-.523 2.854 0 4.662 2.212 4.662 4.566 0 .167 0 .357-.024.547l-4.71-2.759a"
        ".797.797 0 00-.856 0l-5.97 3.473zm10.609 8.8V12.06c0-.333-.143-.57-.429-.737l"
        "-5.97-3.473 1.95-1.118a.433.433 0 01.476 0l4.543 2.617c1.309.76 2.189 2.378 "
        "2.189 3.948 0 1.808-1.07 3.473-2.76 4.163zM7.802 12.703l-1.95-1.142c-.167-.095"
        "-.239-.238-.239-.428V5.899c0-2.545 1.95-4.472 4.591-4.472 1 0 1.927.333 2.712"
        ".928L8.23 5.067c-.285.166-.428.404-.428.737v6.898zM12 15.128l-2.795-1.57v-3.33L"
        "12 8.658l2.795 1.57v3.33L12 15.128zm1.796 7.23c-1 0-1.927-.332-2.712-.927l4.686"
        "-2.712c.285-.166.428-.404.428-.737v-6.898l1.974 1.142c.167.095.238.238.238.428"
        "v5.233c0 2.545-1.974 4.472-4.614 4.472zm-5.637-5.303l-4.544-2.617c-1.308-.761"
        "-2.188-2.378-2.188-3.948A4.482 4.482 0 014.21 6.327v5.423c0 .333.143.571.428"
        ".738l5.947 3.449-1.95 1.118a.432.432 0 01-.476 0zm-.262 3.9c-2.688 0-4.662-2.021"
        "-4.662-4.519 0-.19.024-.38.047-.57l4.686 2.71c.286.167.571.167.856 0l5.97-3.448"
        "v2.26c0 .19-.07.333-.237.428l-4.543 2.616c-.619.357-1.356.523-2.117.523zm5.899 "
        "2.83a5.947 5.947 0 005.827-4.756C22.287 18.339 24 15.84 24 13.296c0-1.665-.713"
        "-3.282-1.998-4.448.119-.5.19-.999.19-1.498 0-3.401-2.759-5.947-5.946-5.947-.642 "
        "0-1.26.095-1.88.31A5.962 5.962 0 0010.205 0a5.947 5.947 0 00-5.827 4.757C1.713 "
        "5.447 0 7.945 0 10.49c0 1.666.713 3.283 1.998 4.448-.119.5-.19 1-.19 1.499 0 "
        "3.401 2.759 5.946 5.946 5.946.642 0 1.26-.095 1.88-.309a5.96 5.96 0 004.162 1.713z"
    ),
    "xai": (
        "M6.469 8.776L16.512 23h-4.464L2.005 8.776H6.47zm-.004 7.9l2.233 3.164L6.467 23H2l"
        "4.465-6.324zM22 2.582V23h-3.659V7.764L22 2.582zM22 1l-9.952 14.095-2.233-3.163L17"
        ".533 1H22z"
    ),
}


def _mono_logo_data_uri(slug: str, color: str = "#FFFFFF") -> str:
    """Return an inline white SVG data URI for a monochrome provider mark."""
    path = _MONO_LOGO_PATHS.get(slug)
    if not path:
        return ""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" '
        f'fill="{color}" fill-rule="evenodd"><path d="{path}"/></svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _initials(name: str) -> str:
    """Two-letter monogram for avatars and logo fallbacks."""
    parts = [p for p in str(name or "").replace("-", " ").split() if p]
    if not parts:
        return "AI"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[1][0]).upper()


def provider_logo_html(provider_name: str, size: int = 22) -> str:
    """Return a full-color official provider logo tile with monogram fallback."""
    return logo_img(str(provider_name or "Unknown"), size=size)


def provider_logo_url(provider_name: str) -> str:
    """Return the shared official logo URL for a provider (empty for unknown labs)."""
    name = str(provider_name or "")
    slug = _PROVIDER_ICONS.get(name)
    if not slug:
        return ""
    if slug in _MONO_LOGO_PATHS:
        return _mono_logo_data_uri(slug)
    return f"https://unpkg.com/@lobehub/icons-static-svg@latest/icons/{slug}.svg"


def _ranking_dataframe(rows: list, drop_cols=("version_id", "Rank_Style")) -> pd.DataFrame:
    """Build a ranking table dataframe for exports."""
    df = pd.DataFrame(rows)
    df = df.drop(columns=[c for c in drop_cols if c in df.columns], errors="ignore")
    return df


def _render_styled_data_table(
    df: pd.DataFrame,
    lab_col: str = "Lab",
    model_col: str = "Model",
    rank_col: str = "Rank",
    progress_col: str = "",
    sym: str = "",
    max_rows: int = 120,
) -> None:
    """Render a sleek HTML table with full-color provider logos, rank pills, and score bars."""
    if df is None or df.empty:
        return
    cols = [c for c in df.columns if c not in ("Logo", "Source", "version_id", "Rank_Style")]
    # Put Rank, Model, Lab first if present
    lead = [c for c in (rank_col, model_col, lab_col) if c in cols]
    cols = lead + [c for c in cols if c not in lead]

    th_html = "".join(
        f"<th{' class=\"num\"' if any(k in c.lower() for k in ('score', 'price', 'input', 'output', 'cost', 'context', 'rating', 'value', 'relative')) else ''}>{html.escape(str(c))}</th>"
        for c in cols
    )
    rows_html = []
    for _, row in df.head(max_rows).iterrows():
        lab_val = str(row.get(lab_col) or "")
        tds = []
        for c in cols:
            val = row.get(c)
            if c == rank_col:
                r_txt = str(val or "")
                cls = "gold" if r_txt in ("#1", "1") else ("silver" if r_txt in ("#2", "2") else ("bronze" if r_txt in ("#3", "3") else "plain"))
                tds.append(f'<td><span class="nexus-rank-pill {cls}">{html.escape(r_txt)}</span></td>')
            elif c == model_col:
                logo = logo_img(lab_val, 22) if lab_val else ""
                tds.append(
                    f'<td><div style="display:flex;align-items:center;gap:10px;">{logo}'
                    f'<span style="font-weight:600;color:var(--nx-ink);">{html.escape(str(val or ""))}</span></div></td>'
                )
            elif c == lab_col:
                tds.append(f'<td style="color:var(--nx-muted);font-weight:500;">{html.escape(str(val or ""))}</td>')
            elif progress_col and c == progress_col:
                try:
                    pct = max(0.0, min(100.0, float(val or 0)))
                except (TypeError, ValueError):
                    pct = 0.0
                tds.append(
                    f'<td class="num"><div style="display:flex;align-items:center;gap:8px;justify-content:flex-end;">'
                    f'<div class="nexus-bar-track" style="width:76px;"><div class="nexus-bar-fill" style="width:{pct:.0f}%;"></div></div>'
                    f'<span style="min-width:34px;font-size:0.82rem;color:var(--nx-muted);">{pct:.0f}%</span></div></td>'
                )
            elif c in ("Provenance", "Data Source"):
                s_val = str(val or "")
                b_cls = "badge-lime" if "official" in s_val.lower() else "badge-neutral"
                tds.append(f'<td><span class="nexus-badge {b_cls}">{html.escape(s_val)}</span></td>')
            elif any(k in c.lower() for k in ("price", "input", "output", "cost")) and isinstance(val, (int, float)):
                f_txt = "Free" if float(val) <= 0 else (f"{sym}{float(val):,.2f}" if "monthly" in c.lower() else f"{sym}{float(val):.3f}")
                tds.append(f'<td class="num">{html.escape(f_txt)}</td>')
            elif "context" in c.lower() or "max output" in c.lower():
                try:
                    tds.append(f'<td class="num">{html.escape(format_context(int(val or 0)))}</td>')
                except (TypeError, ValueError):
                    tds.append(f'<td class="num">{html.escape(str(val or ""))}</td>')
            elif c in ("Score", "Benchmark Score", "Value Index", "Rating") and isinstance(val, (int, float)):
                fmt_v = f"★ {float(val):.2f}" if c == "Rating" else f"{float(val):.1f}"
                tds.append(f'<td class="num" style="font-weight:600;">{html.escape(fmt_v)}</td>')
            else:
                is_num = isinstance(val, (int, float))
                tds.append(f'<td{" class=\"num\"" if is_num else ""}>{html.escape(str(val if val is not None else "—"))}</td>')
        rows_html.append(f"<tr>{''.join(tds)}</tr>")

    render_html(
        f'<div class="nexus-table-container"><table class="nexus-table">'
        f'<thead><tr>{th_html}</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody></table></div>'
    )


def render_recent_history_sidebar():
    """Persistent sidebar: signed-in identity, sign out, and recently viewed models."""
    with st.sidebar:
        st.markdown('<div class="nexus-sidebar-section-label">SIGNED IN</div>', unsafe_allow_html=True)
        if is_logged_in():
            role_txt = "Admin" if is_admin() else "Member"
            st.markdown(
                f"<div style='font-size: 0.78rem; color: var(--nx-accent); font-weight: 600; margin-bottom: 6px;'>"
                f"Signed in as @{st.session_state.auth_user} ({role_txt})</div>",
                unsafe_allow_html=True,
            )
            if st.button("Sign Out", key="sidebar_signout_btn", use_container_width=True):
                _clear_auth_session()
                st.rerun()
        else:
            st.caption("Sign in to save activity and export data.")

        recent_items = data.get_recent_views(st.session_state.session_id)
        if recent_items:
            st.markdown("<div style='font-size: 0.72rem; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--nx-faint); margin-bottom: 8px;'>RECENTLY VIEWED</div>", unsafe_allow_html=True)
            seen_vids = set()
            unique_recent = []
            for item in recent_items:
                vid = item.get("version_id") if isinstance(item, dict) else item
                if vid and vid not in seen_vids:
                    seen_vids.add(vid)
                    unique_recent.append(item)
            if unique_recent:
                with st.expander("Recently viewed", expanded=False):
                    for idx, item in enumerate(unique_recent[:6]):
                        vid = item.get("version_id")
                        vname = item.get("version_name", "Model")
                        if st.button(
                            vname,
                            key=f"hist_btn_{vid}_{idx}",
                            icon=":material/arrow_forward:",
                            help=f"Jump to {vname} details",
                            use_container_width=True,
                        ):
                            st.session_state.selected_models = vid
                            st.switch_page(nav_pages["profile"])


# ==============================================================================
# WORKSPACE 1: MODEL DIRECTORY (OpenRouter-style)
# ==============================================================================
def page_directory():
    render_header(
        "directory",
        "Explore AI Models",
        "Browse the full AI model registry in plain English — filter by free tier, budget, or capability, and sort by cost, memory, or rating.",
        help_title="Quick Guide for Beginners",
        help_desc="Click a quick button below (such as Free & Budget or Best Rated) to filter models, or open More Filters to narrow by company and features."
    )

    provider_options, country_options, _ = data.get_filter_options()

    # Search Bar (Live Keystroke Search + Trie DSA & Substring Matching)
    s_col1, s_col2 = st.columns([5.2, 1.3])
    with s_col1:
        current_q = st.session_state.active_filters.get("q", "")
        _live_comp = _get_live_search_component()
        if _live_comp is not None:
            _search_res = _live_comp(
                data={"value": current_q},
                key=f"dir_live_search_{st.session_state.search_counter}",
                on_query_change=lambda: None,
            )
            if _search_res is not None and "query" in _search_res and _search_res["query"] is not None:
                q_val = str(_search_res["query"])
                if q_val != current_q:
                    st.session_state.active_filters["q"] = q_val
        else:
            q_val = st.text_input(
                "Search Catalog",
                value=current_q,
                placeholder="Search AI models by name or company (e.g., Claude, Gemini, DeepSeek, GPT)...",
                label_visibility="collapsed",
                help="Search instantly by model name, AI company, or model family.",
                key=f"dir_search_box_{st.session_state.filter_counter}"
            )
            if q_val != current_q:
                st.session_state.active_filters["q"] = q_val
                st.rerun()

    has_active_filters = (
        bool(st.session_state.active_filters.get("q")) or
        bool(st.session_state.active_filters.get("providers")) or
        bool(st.session_state.active_filters.get("capabilities")) or
        st.session_state.active_filters.get("max_budget", 0) > 0 or
        st.session_state.active_filters.get("min_ctx", 0) > 0 or
        st.session_state.active_preset != "All" or
        st.session_state.active_filters.get("sort_by") not in ("Cost: Low to High", "Input: Low to High")
    )
    with s_col2:
        if has_active_filters:
            if st.button("Reset Filters", key=f"dir_clear_search_btn_{st.session_state.filter_counter}", help="Clear search and return to all models", use_container_width=True):
                st.session_state.active_filters = dict(DEFAULT_FILTERS)
                st.session_state.active_preset = "All"
                st.session_state.search_counter += 1
                st.session_state.filter_counter += 1
                st.rerun()

    # Trie Autocomplete Clickable Pills
    cur_q = st.session_state.active_filters.get("q", "").strip()
    if cur_q:
        auto_suggs = data.autocomplete_suggestions(cur_q, limit=5)
        if auto_suggs:
            st.markdown("<small style='color: var(--nx-muted); font-weight: 500;'>Suggestions (click to fill): </small>", unsafe_allow_html=True)
            sugg_cols = st.columns(min(len(auto_suggs), 5))
            for idx, s in enumerate(auto_suggs[:5]):
                with sugg_cols[idx]:
                    s_name = s.get("name", "")
                    if st.button(s_name, key=f"sugg_pill_{idx}_{st.session_state.filter_counter}", use_container_width=True):
                        st.session_state.active_filters["q"] = s_name
                        st.session_state.search_counter += 1
                        st.session_state.filter_counter += 1
                        st.rerun()
            st.write("")

    # 5 Clean, Non-Technical Quick Filter Buttons (two balanced rows, no truncation)
    p_cols = st.columns(3)
    with p_cols[0]:
        all_active = st.session_state.active_preset == "All"
        if st.button("All Models", key="preset_all", use_container_width=True, type="primary" if all_active else "secondary"):
            st.session_state.active_preset = "All"
            st.session_state.active_filters = dict(DEFAULT_FILTERS)
            st.session_state.search_counter += 1
            st.session_state.filter_counter += 1
            st.rerun()
    with p_cols[1]:
        cheap_active = st.session_state.active_preset == "Cheapest"
        if st.button("Free & Budget", key="preset_cheap", use_container_width=True, type="primary" if cheap_active else "secondary"):
            st.session_state.active_preset = "Cheapest"
            st.session_state.active_filters["sort_by"] = "Cost: Low to High"
            st.session_state.active_filters["max_budget"] = float(round(1.0 * curr_info["rate"], 1))
            st.session_state.filter_counter += 1
            st.rerun()
    with p_cols[2]:
        rate_active = st.session_state.active_preset == "Best rated"
        if st.button("Best Rated", key="preset_rate", use_container_width=True, type="primary" if rate_active else "secondary"):
            st.session_state.active_preset = "Best rated"
            st.session_state.active_filters["sort_by"] = "Rating: High to Low"
            st.session_state.filter_counter += 1
            st.rerun()

    p_cols2 = st.columns(3)
    with p_cols2[0]:
        ctx_active = st.session_state.active_preset == "Largest context"
        if st.button("Long Documents", key="preset_ctx", use_container_width=True, type="primary" if ctx_active else "secondary"):
            st.session_state.active_preset = "Largest context"
            st.session_state.active_filters["sort_by"] = "Context: High to Low"
            st.session_state.active_filters["min_ctx"] = 128000
            st.session_state.filter_counter += 1
            st.rerun()
    with p_cols2[1]:
        tool_active = st.session_state.active_preset == "Tool calling"
        if st.button("Smart Tools", key="preset_tool", use_container_width=True, type="primary" if tool_active else "secondary"):
            st.session_state.active_preset = "Tool calling"
            st.session_state.active_filters["capabilities"] = ["Tool Calling"]
            st.session_state.filter_counter += 1
            st.rerun()

    # Collapsible Advanced Filters so beginners see models right away without clutter
    _adv_active = (
        bool(st.session_state.active_filters.get("providers")) or
        bool(st.session_state.active_filters.get("capabilities")) or
        float(st.session_state.active_filters.get("max_budget") or 0) > 0 or
        int(st.session_state.active_filters.get("min_ctx") or 0) > 0
    )
    with st.expander("More Filters (Company, Features, Max Price, Reading Size)", expanded=_adv_active):
        f1, f2, f3, f4 = st.columns([2.2, 2.2, 2.4, 2.0])
        with f1:
            sel_labs = st.multiselect(
                "AI Company",
                provider_options,
                default=st.session_state.active_filters.get("providers", []),
                placeholder="All Companies",
                help="Filter by AI company such as OpenAI, Anthropic, or Google.",
                key=f"dir_filter_labs_{st.session_state.filter_counter}"
            )
        with f2:
            cap_opts = ["Tool Calling", "Reasoning", "Vision", "Image Gen", "Free"]
            sel_caps = st.multiselect(
                "Special Features",
                cap_opts,
                default=st.session_state.active_filters.get("capabilities", []),
                placeholder="Any Features",
                help="Choose tools, step-by-step reasoning, image viewing, image generation, or free models.",
                key=f"dir_filter_caps_{st.session_state.filter_counter}"
            )
        with f3:
            max_slider_val = float(round(25.0 * curr_info["rate"], 1))
            cur_b = float(st.session_state.active_filters.get("max_budget") or 0)
            cur_pos = max_slider_val if (cur_b <= 0 or cur_b >= max_slider_val) else min(cur_b, max_slider_val)
            slider_label = f"Max Price ({curr_info['symbol']}/1M words) · Any" if cur_pos >= max_slider_val else f"Max Price ({curr_info['symbol']}/1M words)"
            step_val = 0.5 if curr_info["rate"] <= 2.0 else round(0.5 * curr_info["rate"], 1)
            max_price = st.slider(
                slider_label,
                0.0, max_slider_val, cur_pos, step_val,
                help=f"Maximum cost per 1M tokens (~750k words) in {st.session_state.currency}. Slide all the way right for Any Price.",
                key=f"dir_filter_price_slider_{st.session_state.filter_counter}"
            )
        with f4:
            ctx_opts = [0, 8000, 32000, 128000, 200000, 1000000]
            cur_ctx = st.session_state.active_filters.get("min_ctx", 0)
            ctx_idx = ctx_opts.index(cur_ctx) if cur_ctx in ctx_opts else 0
            min_context = st.selectbox(
                "Min Reading Size",
                ctx_opts,
                index=ctx_idx,
                format_func=lambda x: "Any Size" if x == 0 else f"{format_context(x)} Tokens",
                help="Minimum amount of text the AI can read in one prompt.",
                key=f"dir_filter_ctx_sel_{st.session_state.filter_counter}"
            )

        u_c1, u_c2, _ = st.columns([1.4, 1.4, 5.0])
        with u_c1:
            if st.button("Undo Last Filter", key="dir_undo_btn", help="Restore previous filter state", use_container_width=True):
                popped = data.undo_filter_state(st.session_state.session_id)
                if popped:
                    st.session_state.active_filters = popped
                    st.session_state.search_counter += 1
                    st.session_state.filter_counter += 1
                    st.toast("Restored previous filter state.")
                    st.rerun()
                else:
                    st.toast("No previous filter states to undo.")
        with u_c2:
            if st.button("Reset All", key=f"dir_reset_filters_btn_{st.session_state.filter_counter}", help="Reset all filters to defaults", use_container_width=True):
                st.session_state.active_filters = dict(DEFAULT_FILTERS)
                st.session_state.active_preset = "All"
                st.session_state.search_counter += 1
                st.session_state.filter_counter += 1
                st.toast("Filters reset to defaults.")
                st.rerun()

    # Sync filter state (0 means Any Price / uncapped)
    effective_budget = 0 if max_price >= max_slider_val else max_price
    updated_filters = {
        "q": st.session_state.active_filters.get("q", ""),
        "providers": sel_labs,
        "capabilities": sel_caps,
        "max_budget": effective_budget,
        "min_ctx": min_context,
        "sort_by": st.session_state.active_filters.get("sort_by", "Cost: Low to High"),
    }
    if updated_filters != st.session_state.active_filters:
        data.push_filter_state(st.session_state.session_id, dict(st.session_state.active_filters))
        st.session_state.active_filters = updated_filters

    # Fetch models through Data Layer with chosen DSA algorithm
    catalog_models = data.get_models(
        filters=st.session_state.active_filters,
        sort=st.session_state.active_filters.get("sort_by", "Cost: Low to High"),
        currency=st.session_state.currency,
        algorithm=st.session_state.get("dsa_sort_algorithm", "merge")
    )

    # Log search / filter snapshot once per distinct active state
    _log_sig = (
        st.session_state.active_filters.get("q", "").strip(),
        tuple(st.session_state.active_filters.get("providers") or []),
        tuple(st.session_state.active_filters.get("capabilities") or []),
        float(st.session_state.active_filters.get("max_budget") or 0),
        int(st.session_state.active_filters.get("min_ctx") or 0),
    )
    if _log_sig != st.session_state.get("_last_logged_search") and (_log_sig[0] or _log_sig[1] or _log_sig[2] or _log_sig[3] > 0 or _log_sig[4] > 0):
        st.session_state["_last_logged_search"] = _log_sig
        data.log_search_activity(st.session_state.session_id, st.session_state.active_filters, len(catalog_models))

    total_models = data.get_kpis(st.session_state.currency)["total_models"]

    # Clean single toolbar row above models list
    rc1, rc_sort, rc_view = st.columns([2.0, 2.2, 2.8])
    with rc1:
        st.markdown(f"<div style='padding-top: 8px; color: var(--nx-muted); font-size: 0.90rem; font-weight: 500;'>Showing <strong style='color: var(--nx-ink);'>{len(catalog_models)}</strong> of <strong style='color: var(--nx-ink);'>{total_models}</strong> AI models</div>", unsafe_allow_html=True)
    with rc_sort:
        sort_options = [
            "Cost: Low to High",
            "Cost: High to Low",
            "Context: High to Low",
            "Context: Low to High",
            "Rating: High to Low",
            "Output: Low to High",
            "Output: High to Low",
            "Model Name: A to Z",
            "Model Name: Z to A",
            "AI Lab: A to Z",
        ]
        cur_sort = st.session_state.active_filters.get("sort_by", "Cost: Low to High")
        if cur_sort not in sort_options:
            cur_sort = "Cost: Low to High"
        sel_sort = st.selectbox(
            "Sort",
            sort_options,
            index=sort_options.index(cur_sort),
            key=f"dir_sort_sel_{st.session_state.filter_counter}",
            label_visibility="collapsed",
        )
        if sel_sort != st.session_state.active_filters.get("sort_by"):
            st.session_state.active_filters["sort_by"] = sel_sort
            st.session_state.filter_counter += 1
            st.rerun()
    with rc_view:
        _cur_view = "Cards" if st.session_state.view_mode == "Cards" else (
            "Select rows" if st.session_state.get("dir_unified_view_radio") == "Select rows" else "Table"
        )
        _view_opts = ["Table", "Cards", "Select rows"]
        _chosen_view = st.radio(
            "Display Mode",
            _view_opts,
            horizontal=True,
            index=_view_opts.index(_cur_view),
            key="dir_unified_view_radio",
            label_visibility="collapsed",
        )
        if _chosen_view == "Cards":
            st.session_state.view_mode = "Cards"
            dir_t_mode = "Cards"
        elif _chosen_view == "Select rows":
            st.session_state.view_mode = "Table"
            dir_t_mode = "Data Grid (Select)"
        else:
            st.session_state.view_mode = "Table"
            dir_t_mode = "Visual Table"

    # Empty State with working Reset
    if not catalog_models:
        cur_q_str = st.session_state.active_filters.get("q", "").strip()
        empty_title = f'No models match "{cur_q_str}"' if cur_q_str else "No models match these filters"
        btn_label = "Clear search" if cur_q_str else "Reset Filters"
        render_html(empty_state_html("Nothing here yet."))
        render_html(f"""
        <div style="background: var(--nx-surface); backdrop-filter: blur(10px); border: 1px solid rgba(0, 113, 227, 0.22); border-radius: 10px; padding: 24px; text-align: center; margin-top: 14px;">
            <div style="font-size: 1.1rem; font-weight: 600; color: var(--nx-ink); margin-bottom: 6px;">{empty_title}</div>
            <div style="font-size: 0.86rem; color: var(--nx-muted); margin-bottom: 14px;">Try loosening your budget cap, lowering context requirements, or clearing your search prefix.</div>
        </div>
        """)
        if st.button(btn_label, key=f"empty_reset_btn_{st.session_state.filter_counter}", type="primary"):
            st.session_state.active_filters = dict(DEFAULT_FILTERS)
            st.session_state.active_preset = "All"
            st.session_state.search_counter += 1
            st.session_state.filter_counter += 1
            st.rerun()
        return

    sym = curr_info["symbol"]

    # --------------------------------------------------------------------------
    # VIEW MODE A: TABLE VIEW (OpenRouter-style)
    # --------------------------------------------------------------------------
    if st.session_state.view_mode == "Table":
        df_models = pd.DataFrame(catalog_models)

        if dir_t_mode == "Visual Table" or dir_t_mode == "Visual SaaS Table":
            cur_s = st.session_state.active_filters.get("sort_by", "Cost: Low to High")

            def _th_hdr(title: str, asc_name: str, desc_name: str = None, is_num: bool = False):
                arrow = ""
                is_active_col = False
                if cur_s == asc_name or (asc_name == "Cost: Low to High" and cur_s in ("Cost: Low to High", "Input: Low to High")):
                    arrow = " ▲"
                    is_active_col = True
                elif desc_name and (
                    cur_s == desc_name
                    or (desc_name == "Context: High to Low" and cur_s in ("Context: High to Low", "Context Window"))
                    or (desc_name == "Rating: High to Low" and cur_s in ("Rating: High to Low", "Model Rating"))
                    or (desc_name == "Cost: High to Low" and cur_s in ("Cost: High to Low", "Input: High to Low"))
                ):
                    arrow = " ▼"
                    is_active_col = True
                th_cls = ' class="num"' if is_num else ""
                th_color = ' style="color: var(--nx-accent); font-weight: 700;"' if is_active_col else ""
                return f'<th{th_cls}{th_color}>{title}{arrow}</th>'

            th_model_html = _th_hdr("Model", "Model Name: A to Z", "Model Name: Z to A")
            th_lab_html = _th_hdr("Lab", "AI Lab: A to Z", "AI Lab: Z to A")
            th_ctx_html = _th_hdr("Context", "Context: Low to High", "Context: High to Low", is_num=True)
            th_in_html = _th_hdr(f"Input / 1M ({sym})", "Cost: Low to High", "Cost: High to Low", is_num=True)
            th_out_html = _th_hdr(f"Output / 1M ({sym})", "Output: Low to High", "Output: High to Low", is_num=True)
            th_rate_html = _th_hdr("Rating", "Rating: Low to High", "Rating: High to Low", is_num=True)

            # High-polish HTML SaaS table
            table_rows_html = ""
            for idx, m in enumerate(catalog_models):
                in_p = f"{sym}{m['Input / 1M']:.3f}" if m['Input / 1M'] > 0 else "Free"
                out_p = f"{sym}{m['Output / 1M']:.3f}" if m['Output / 1M'] > 0 else "Free"
                rate_str = f"★ {m['Rating']:.2f}" if (m.get('Rating') and m['Rating'] > 0) else '<span style="color: var(--nx-faint);">—</span>'
                caps_html = "".join([f'<span class="nexus-badge badge-neutral" style="margin-right: 4px;">{c.strip()}</span>' for c in m['Capabilities'].split("·") if c.strip() and c.strip() != "—"]) or '<span style="color: var(--nx-faint);">General</span>'
                family_sub = f"<div style='font-size: 0.76rem; color: var(--nx-faint);'>{m.get('family_name', '')}</div>" if m.get('family_name') else ""

                table_rows_html += f"""
                <tr>
                    <td style="width: 50px; color: var(--nx-faint); font-family: var(--font-mono); font-size: 0.78rem;">#{idx+1}</td>
                    <td>
                        <div style="display:flex;align-items:center;gap:10px;">{logo_img(str(m.get('provider_name') or m['Lab']), 18)}<div>
                        <div style="font-weight: 600; color: var(--nx-ink);">{m['Model']}</div>
                        {family_sub}
                        </div></div>
                    </td>
                    <td><span class="nexus-badge badge-neutral">{m['Lab']}</span></td>
                    <td class="num" style="color: var(--nx-muted);">{format_context(m['Context'])}</td>
                    <td class="num" style="color: var(--nx-accent); font-weight: 700;">{in_p}</td>
                    <td class="num" style="color: var(--nx-ink);">{out_p}</td>
                    <td class="num" style="color: var(--nx-amber);">{rate_str}</td>
                    <td>{caps_html}</td>
                </tr>
                """

            render_html(f"""
            <div class="nexus-table-container">
                <table class="nexus-table">
                    <thead>
                        <tr>
                            <th style="width: 50px;">#</th>
                            {th_model_html}
                            {th_lab_html}
                            {th_ctx_html}
                            {th_in_html}
                            {th_out_html}
                            {th_rate_html}
                            <th>Capabilities</th>
                        </tr>
                    </thead>
                    <tbody>
                        {table_rows_html}
                    </tbody>
                </table>
            </div>
            """)

            st.caption("Tip: on narrower screens, scroll sideways inside the table to see every column.")

            # Quick Action bar directly below SaaS table
            q_col1, q_col2, q_col3 = st.columns([3, 1.3, 1.3])
            with q_col1:
                model_names = [m["Model"] for m in catalog_models]
                sel_quick_name = st.selectbox("Quick Select Model to Audit or Compare:", model_names, key="dir_quick_select_box", label_visibility="collapsed")
                sel_m_item = next((m for m in catalog_models if m["Model"] == sel_quick_name), catalog_models[0])
            with q_col2:
                if st.button("Deep Profile →", key="dir_quick_prof_btn", type="primary", use_container_width=True):
                    st.session_state.selected_models = sel_m_item["version_id"]
                    st.switch_page(nav_pages["profile"])
            with q_col3:
                if st.button("+ Add to Compare", key="dir_quick_cmp_btn", use_container_width=True):
                    if sel_m_item["version_id"] not in st.session_state.compare_list:
                        st.session_state.compare_list = ([sel_m_item["version_id"]] + st.session_state.compare_list)[:4]
                        st.toast(f"Added {sel_m_item['Model']} to comparison list.")
                    else:
                        st.toast("Model is already in comparison list.")

        else:
            # Enhanced Interactive Data Grid with clean formatting and no raw numbers
            df_visible = df_models[["Model", "Lab", "Context", "Input / 1M", "Output / 1M", "Rating", "Capabilities"]].copy()
            df_visible["Context"] = df_models["Context"].apply(format_context)
            df_visible["Rating"] = df_models["Rating"].apply(lambda r: f"★ {r:.2f}" if (pd.notnull(r) and r > 0) else "—")
            df_visible["Capabilities"] = df_models["Capabilities"].replace("—", "General")
            _prov_col = df_models["provider_name"] if "provider_name" in df_models.columns else df_models["Lab"]
            df_visible.insert(0, "Logo", _prov_col.astype(str).apply(provider_logo))

            event = st.dataframe(
                df_visible,
                use_container_width=True,
                hide_index=True,
                on_select="rerun",
                selection_mode="multi-row",
                height=540,
                column_config={
                    "Logo": st.column_config.ImageColumn("", width="small", help="AI company"),
                    "Model": st.column_config.TextColumn("Model", width="medium", help="Foundation model release version name."),
                    "Lab": st.column_config.TextColumn("Lab", width="medium", help="AI research provider and ISO country code."),
                    "Context": st.column_config.TextColumn("Context", width="small", help="Total context window capacity in tokens."),
                    "Input / 1M": st.column_config.NumberColumn(f"Input / 1M ({sym})", format=f"{sym}%.3f", help=f"Ingestion price per 1M prompt tokens in {st.session_state.currency}."),
                    "Output / 1M": st.column_config.NumberColumn(f"Output / 1M ({sym})", format=f"{sym}%.3f", help=f"Generation price per 1M completion tokens in {st.session_state.currency}."),
                    "Rating": st.column_config.TextColumn("Rating", width="small", help="Developer satisfaction rating score (1-5)."),
                    "Capabilities": st.column_config.TextColumn("Capabilities", width="medium", help="Verified operational capabilities (Tools, Reasoning, Vision)."),
                }
            )

            selected_indices = event.selection.rows if hasattr(event, "selection") and event.selection else []

            # Action Bar (Single or Multi-row selection)
            if len(selected_indices) == 1:
                sel_idx = selected_indices[0]
                sel_vid = int(df_models.iloc[sel_idx]["version_id"])
                sel_name = str(df_models.iloc[sel_idx]["Model"])
                b1, b2, b3 = st.columns([3, 1.2, 1.2])
                with b1:
                    st.markdown(f"<span style='color: var(--nx-muted);'>Selected: <strong style='color: var(--nx-ink);'>{sel_name}</strong></span>", unsafe_allow_html=True)
                with b2:
                    if st.button("Deep Profile →", key="act_deep_prof", type="primary", use_container_width=True):
                        st.session_state.selected_models = sel_vid
                        st.switch_page(nav_pages["profile"])
                with b3:
                    if st.button("Add to Compare", key="act_add_cmp", use_container_width=True):
                        if sel_vid not in st.session_state.compare_list:
                            st.session_state.compare_list = ([sel_vid] + st.session_state.compare_list)[:4]
                            st.toast(f"Added {sel_name} to comparison list.")
                        else:
                            st.toast("Model is already in comparison list.")
            elif len(selected_indices) >= 2:
                selected_vids = [int(df_models.iloc[idx]["version_id"]) for idx in selected_indices]
                b1, b2 = st.columns([4, 1.8])
                with b1:
                    st.markdown(f"<span style='color: var(--nx-accent); font-weight: 600;'>{len(selected_indices)} models selected in catalog</span>", unsafe_allow_html=True)
                with b2:
                    if st.button(f"Compare ({len(selected_indices)}) Models →", key="act_multi_cmp", type="primary", use_container_width=True):
                        st.session_state.compare_list = selected_vids[:4]
                        st.switch_page(nav_pages["compare"])

    # --------------------------------------------------------------------------
    # VIEW MODE B: CARDS VIEW
    # --------------------------------------------------------------------------
    else:
        card_cols = st.columns(2)
        for idx, m in enumerate(catalog_models):
            col_target = card_cols[idx % 2]
            with col_target:
                in_p = f"{sym}{m['Input / 1M']:.3f}" if m['Input / 1M'] > 0 else "Free"
                out_p = f"{sym}{m['Output / 1M']:.3f}" if m['Output / 1M'] > 0 else "Free"
                rate_str = f"★ {m['Rating']:.2f}" if m['Rating'] else "Unrated"
                family = m.get('family_name') or m['provider_name']
                max_out = format_context(m.get('max_output_tokens', 0))
                modalities = m.get('input_modalities', 'text').title()

                render_html(f"""
                <div class="nexus-model-card">
                    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 6px;">
                        <div style="display:flex;align-items:center;gap:12px;">{logo_img(str(m.get('provider_name') or m['Lab']), 26)}<div>
                            <div style="font-weight: 700; color: var(--nx-ink); font-size: 1.0rem; letter-spacing: -0.01em;">{m['Model']}</div>
                            <div style="font-size: 0.78rem; color: var(--nx-muted); margin-top: 1px;">{m['Lab']} · <span style="color: var(--nx-faint);">{family}</span></div>
                        </div></div>
                        <div style="text-align: right;">
                            <div style="font-family: var(--font-mono); font-weight: 700; color: var(--nx-accent); font-size: 0.96rem;">{in_p}</div>
                            <div style="font-size: 0.70rem; color: var(--nx-faint); font-family: var(--font-mono);">In / 1M ({curr_info['code']})</div>
                        </div>
                    </div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.78rem; color: var(--nx-muted); border-top: 1px solid var(--nx-line); border-bottom: 1px solid var(--nx-line); padding: 6px 0; margin-bottom: 8px;">
                        <span>Output: <strong style="color: var(--nx-ink); font-family: var(--font-mono);">{out_p}</strong></span>
                        <span>Context: <strong style="color: var(--nx-ink); font-family: var(--font-mono);">{format_context(m['Context'])}</strong></span>
                        <span>Max Out: <strong style="color: var(--nx-ink); font-family: var(--font-mono);">{max_out}</strong></span>
                    </div>
                    <div style="display: flex; flex-wrap: wrap; gap: 5px; margin-bottom: 12px;">
                        <span class="nexus-badge badge-neutral">{rate_str}</span>
                        <span class="nexus-badge badge-neutral">{modalities}</span>
                        <span class="nexus-badge badge-lime">{m['Capabilities']}</span>
                    </div>
                </div>
                """)
                cb1, cb2 = st.columns(2)
                with cb1:
                    if st.button("Deep Profile", key=f"card_prof_{m['version_id']}", use_container_width=True):
                        st.session_state.selected_models = m["version_id"]
                        st.switch_page(nav_pages["profile"])
                with cb2:
                    if st.button("+ Compare", key=f"card_cmp_{m['version_id']}", use_container_width=True):
                        if m["version_id"] not in st.session_state.compare_list:
                            st.session_state.compare_list = ([m["version_id"]] + st.session_state.compare_list)[:4]
                            st.toast(f"Added {m['Model']} to comparison list.")
                        else:
                            st.toast("Model is already in comparison list.")

    # Catalog export bar (Table & Cards views)
    _dir_export_cols = ["Model", "Lab", "Context", "Input / 1M", "Output / 1M", "Rating", "Capabilities"]
    _df_dir_exp = pd.DataFrame(catalog_models)[_dir_export_cols].copy()
    _df_dir_exp["Currency"] = st.session_state.currency
    _render_export_bar(_df_dir_exp, "nexus_models_catalog", "dir_catalog_export")


# ==============================================================================
# WORKSPACE 2: HEAD-TO-HEAD COMPARISON
# ==============================================================================
def _md_bold_to_html(text) -> str:
    """Escape text, then turn **bold** markdown into <strong> (for HTML blocks)."""
    safe = html.escape(str(text))
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", safe)


def _compare_table_html(models_list, sym: str, diff_only: bool = False) -> str:
    """Clean side-by-side spec table; the best value in each row is highlighted."""
    def _yn(v):
        return "Yes" if v else "—"

    def _coding(m):
        nm = str(m.get("version_name") or "").lower()
        return "Yes" if (m["supports_tool_use"] or m["supports_reasoning"] or "code" in nm or "coder" in nm) else "General"

    rows = [
        # label, getter, formatter, best ("min"/"max"/None)
        ("Est. monthly cost", lambda m: float(m["monthly_cost"]), lambda v: f"{sym}{v:,.2f}", "min"),
        ("Input / 1M tokens", lambda m: float(m["input_price_conv"]), lambda v: f"{sym}{v:.3f}", "min"),
        ("Output / 1M tokens", lambda m: float(m["output_price_conv"]), lambda v: f"{sym}{v:.3f}", "min"),
        ("Reading memory (context)", lambda m: int(m["context_length"] or 0), lambda v: format_context(v), "max"),
        ("Max reply length", lambda m: int(m["max_output_tokens"] or 0), lambda v: format_context(v), "max"),
        ("User rating", lambda m: float(m["avg_rating"] or 0), None, "max"),
        ("Tool calling", lambda m: bool(m["supports_tool_use"]), _yn, None),
        ("Reasoning", lambda m: bool(m["supports_reasoning"]), _yn, None),
        ("Vision / images", lambda m: bool(m.get("supports_vision")), lambda v: "Yes" if v else "Text only", None),
        ("Coding support", _coding, lambda v: v, None),
    ]
    head = "".join(
        f'<th><div class="nx-th-model">{logo_img(str(m["provider_name"]), 22)}<div>{html.escape(str(m["version_name"]))}'
        f'<div style="font-weight:400;color:var(--nx-muted);font-size:0.8rem;">{html.escape(str(m["provider_name"]))}</div></div></div></th>'
        for m in models_list
    )
    body = ""
    for label, get, fmt, best in rows:
        vals = [get(m) for m in models_list]
        if diff_only and len(set(vals)) == 1:
            continue
        best_val = None
        if best and len(set(vals)) > 1:
            cand = [v for v in vals if not (label == "User rating" and v <= 0)]
            if cand:
                best_val = min(cand) if best == "min" else max(cand)
        cells = ""
        for m, v in zip(models_list, vals):
            if label == "User rating":
                cnt = int(m.get("review_count") or 0)
                txt = f"★ {v:.2f} <span style='color:var(--nx-faint);'>({cnt})</span>" if v > 0 else "No reviews yet"
            else:
                txt = html.escape(str(fmt(v)))
            cls = ' class="nx-best"' if (best_val is not None and v == best_val) else ""
            cells += f"<td{cls}>{txt}</td>"
        body += f"<tr><th scope='row'>{label}</th>{cells}</tr>"
    return (
        '<div class="nx-ctable-wrap"><table class="nx-ctable"><thead><tr><th></th>'
        f"{head}</tr></thead><tbody>{body}</tbody></table></div>"
    )


def page_compare():
    render_header(
        "compare",
        "Compare AI Models Side-by-Side",
        "Pick 2 to 4 AI tools to easily compare monthly cost, reading memory, and quality scores.",
        help_title="How Comparison Works",
        help_desc="Choose 2 to 4 models below and enter your estimated monthly usage (1M tokens ≈ 750,000 words) to see which model wins on price and quality."
    )

    all_models = data.get_model_selection_list()
    model_opts = {f"{m['version_name']} ({m['provider_name']})": m['version_id'] for m in all_models}
    inv_opts = {v: k for k, v in model_opts.items()}

    # Multiselect bound to compare_list (max 4 per spec)
    current_default_keys = [inv_opts[vid] for vid in st.session_state.compare_list if vid in inv_opts]
    sel_models_keys = st.multiselect(
        "Select Models to Compare (Max 4):",
        options=list(model_opts.keys()),
        default=current_default_keys[:4],
        max_selections=4,
        help="Select between 2 and 4 foundation models for side-by-side technical evaluation.",
        key="cmp_multiselect"
    )

    if len(sel_models_keys) < 2:
        st.info("Please select at least 2 models to compare.")
        return

    st.session_state.compare_list = [model_opts[k] for k in sel_models_keys]
    hero_slot = st.container()

    # Token Cost Simulator Inputs (Stable Keys)
    st.markdown("#### Estimate your monthly cost")
    st.caption("Production cost estimator — 1M tokens ≈ 750,000 words.")
    cc1, cc2, cc3 = st.columns([2, 2, 3])
    with cc1:
        est_input_m = st.number_input("Monthly Input Tokens (Millions):", min_value=0.1, max_value=1000.0, value=10.0, step=1.0, key="cmp_input_tokens")
    with cc2:
        est_output_m = st.number_input("Monthly Output Tokens (Millions):", min_value=0.1, max_value=500.0, value=2.0, step=0.5, key="cmp_output_tokens")

    # Fetch comparison metrics through Data Layer
    cmp_res = data.compare_models(
        st.session_state.compare_list,
        currency=st.session_state.currency,
        est_input_m=est_input_m,
        est_output_m=est_output_m
    )

    sym = cmp_res["currency_symbol"]
    winners = cmp_res["winners"]

    _cmp_sig = tuple(sorted(int(x) for x in st.session_state.compare_list[:2]))
    if len(_cmp_sig) >= 2 and _cmp_sig != st.session_state.get("_last_logged_cmp"):
        st.session_state["_last_logged_cmp"] = _cmp_sig
        _win_id = next((m["version_id"] for m in cmp_res["models_data"] if m["version_name"] == winners.get("cheapest")), None)
        data.log_comparison_activity(st.session_state.session_id, list(_cmp_sig), winner_id=_win_id, criteria="cost+benchmarks")

    with cc3:
        spend_items = "".join([
            f"<div style='display: flex; justify-content: space-between; font-size: 0.85rem; margin-bottom: 3px;'><span style='color: var(--nx-muted);'>{m['version_name']}:</span><strong style='color: var(--nx-ink); font-family: var(--font-mono);'>{sym}{m['monthly_cost']:,.2f}/mo</strong></div>"
            for m in cmp_res["models_data"]
        ])
        render_html(f"""
        <div style="background: var(--nx-surface); backdrop-filter: blur(10px); border: 1px solid rgba(0, 113, 227, 0.24); border-radius: 10px; padding: 12px 16px;">
            {spend_items}
            <div style="border-top: 1px solid var(--nx-line); padding-top: 5px; margin-top: 5px; font-size: 0.80rem; color: var(--nx-accent);">
                Cost Champion: <strong>{winners['cheapest']}</strong> ({sym}{winners['cheapest_cost']:,.2f}/mo)
            </div>
        </div>
        """)

    # Apple-style "A vs B" hero with provider logos (names every selected model)
    with hero_slot:
        _vs_parts = []
        for _i, _m in enumerate(cmp_res["models_data"]):
            if _i:
                _vs_parts.append('<div class="nx-vs-sep">vs</div>')
            _vs_parts.append(
                f'<div class="nx-vs-model">{logo_img(str(_m["provider_name"]), 44)}'
                f'<div class="nx-vs-name">{html.escape(str(_m["version_name"]))}</div>'
                f'<div class="nx-vs-prov">{html.escape(str(_m["provider_name"]))}</div></div>'
            )
        render_html(f'<div class="nx-vs-hero">{"".join(_vs_parts)}</div>')

    # Winner Strip (Cheapest, Largest Context, Best Rated)
    w1, w2, w3 = st.columns(3)
    _prov_by_name = {str(m["version_name"]): str(m["provider_name"]) for m in cmp_res["models_data"]}
    with w1:
        _p1 = _prov_by_name.get(str(winners["cheapest"]), "")
        render_html(f"""
        <div class="nexus-winner-item" style="display:flex;align-items:center;gap:12px;">
            {logo_img(_p1, 26) if _p1 else ""}
            <div>
                <div class="nexus-winner-label">Cheapest Model</div>
                <div class="nexus-winner-name">{html.escape(str(winners['cheapest']))}</div>
                <div class="nexus-winner-sub">{sym}{winners['cheapest_cost']:,.2f} / month</div>
            </div>
        </div>
        """)
    with w2:
        _p2 = _prov_by_name.get(str(winners["largest_ctx"]), "")
        render_html(f"""
        <div class="nexus-winner-item" style="display:flex;align-items:center;gap:12px;">
            {logo_img(_p2, 26) if _p2 else ""}
            <div>
                <div class="nexus-winner-label">Largest Context</div>
                <div class="nexus-winner-name">{html.escape(str(winners['largest_ctx']))}</div>
                <div class="nexus-winner-sub">{format_context(winners['largest_ctx_val'])} tokens buffer</div>
            </div>
        </div>
        """)
    with w3:
        _p3 = _prov_by_name.get(str(winners["best_rated"]), "")
        best_rated_sub = (
            f"★ {winners['best_rated_val']:.2f} / 5.00"
            if float(winners.get('best_rated_val') or 0) > 0
            else "No verified user reviews yet"
        )
        render_html(f"""
        <div class="nexus-winner-item" style="display:flex;align-items:center;gap:12px;">
            {logo_img(_p3, 26) if _p3 else ""}
            <div>
                <div class="nexus-winner-label">Best Rated</div>
                <div class="nexus-winner-name">{html.escape(str(winners['best_rated']))}</div>
                <div class="nexus-winner-sub">{best_rated_sub}</div>
            </div>
        </div>
        """)
    st.write("")

    # Plain-English "Which Model Should You Choose?" guidance
    guidance_list = cmp_res.get("choice_guidance") or []
    if guidance_list:
        _seen_g = []
        for g in guidance_list:
            if str(g) not in _seen_g:
                _seen_g.append(str(g))
        bullets_html = "".join(
            f"<li style='margin-bottom:8px;color:var(--nx-ink-2);font-size:0.98rem;'>{_md_bold_to_html(g)}</li>"
            for g in _seen_g
        )
        render_html(f"""
        <div class="nexus-verdict-box" style="margin-top: 8px;">
            <div class="nexus-verdict-title" style="margin-bottom: 10px;">Which model should you choose?</div>
            <ul style="margin: 0; padding-left: 18px;">{bullets_html}</ul>
        </div>
        """)

    # Side-by-side comparison table (main answer)
    t_c1, t_c2 = st.columns([4, 1.5])
    with t_c1:
        st.markdown("#### Side-by-side")
    with t_c2:
        diff_only = st.toggle("Differences only", value=False, key="cmp_diff_toggle", help="Hide rows where all compared models have identical values.")

    # Column-per-model Cards Layout (2 to 4 models)
    models_list = cmp_res["models_data"]
    n_models = len(models_list)

    # Compute bests for highlighting (cyan/mint badge for best, no red for worst)
    min_in_cost = min(m["input_price_conv"] for m in models_list)
    min_out_cost = min(m["output_price_conv"] for m in models_list)
    min_monthly = min(m["monthly_cost"] for m in models_list)
    max_context_len = max(m["context_length"] for m in models_list)
    max_out_tokens = max(m["max_output_tokens"] for m in models_list)
    max_user_rating = max(m["avg_rating"] for m in models_list)

    all_same_tools = len({m["supports_tool_use"] for m in models_list}) == 1
    all_same_cot = len({m["supports_reasoning"] for m in models_list}) == 1
    all_same_vision = len({bool(m.get("supports_vision")) for m in models_list}) == 1
    all_same_in = len({m["input_price_conv"] for m in models_list}) == 1
    all_same_out = len({m["output_price_conv"] for m in models_list}) == 1
    all_same_ctx = len({m["context_length"] for m in models_list}) == 1
    all_same_max_out = len({m["max_output_tokens"] for m in models_list}) == 1
    all_same_rate = len({m["avg_rating"] for m in models_list}) == 1

    render_html(_compare_table_html(models_list, sym, diff_only))
    st.caption("Best value in each row is highlighted in blue. Lower is better for price; higher is better for memory, reply length and rating.")

    # Executive Decision Verdict & Strategic Conclusion
    m1_data = cmp_res["models_data"][0]
    m2_data = cmp_res["models_data"][1]
    cheapest_name = winners["cheapest"]
    ctx_winner_name = winners["largest_ctx"]
    intel_winner_name = winners["best_rated"]

    c1 = m1_data["monthly_cost"]
    c2 = m2_data["monthly_cost"]
    diff = abs(c1 - c2)
    pct_save = (diff / max(c1, c2, 1e-6)) * 100.0
    _same_rated = str(intel_winner_name) == str(cheapest_name)
    intel_line = (
        (f"it also has the highest verified user rating ({winners['best_rated_val']:.2f}/5)." if _same_rated else
         f"choose <strong>{html.escape(str(intel_winner_name))}</strong> for highest verified user satisfaction ({winners['best_rated_val']:.2f}/5).")
        if float(winners.get("best_rated_val") or 0) > 0
        else "check the Benchmark chart tab below — none of these compared models have verified user reviews yet."
    )

    if str(ctx_winner_name) == str(cheapest_name):
        ctx_line = (f"It also has the largest reading memory of this group ({format_context(winners['largest_ctx_val'])} tokens), "
                    "so it covers long-context codebases too.")
    else:
        ctx_line = (f"If your workload involves long-context codebases (over 100k tokens), multi-step reasoning, or autonomous tool execution, prioritize "
                    f"<strong>{html.escape(str(ctx_winner_name))}</strong> with its {format_context(winners['largest_ctx_val'])} token context buffer.")
    if len(cmp_res["models_data"]) > 2:
        # Savings vs the most expensive of all selected models (not just the first two)
        _costs = [float(_m["monthly_cost"]) for _m in cmp_res["models_data"]]
        diff = max(_costs) - min(_costs)
        pct_save = (diff / max(max(_costs), 1e-6)) * 100.0

    if diff < 0.005:
        cost_line = (f"All selected models cost about the same (<span style=\"color: var(--nx-accent); font-weight: 700;\">{sym}{float(winners['cheapest_cost']):,.2f}/mo</span>) "
                     f"at your projected monthly volume of {est_input_m:,.1f}M input / {est_output_m:,.1f}M output tokens, so choose on memory, rating and benchmarks.")
    else:
        cost_line = (f"Deploying <strong>{html.escape(str(cheapest_name))}</strong> yields an estimated monthly saving (vs the priciest option) of "
                     f"<span style=\"color: var(--nx-accent); font-weight: 700;\">{sym}{diff:,.2f}</span> ({pct_save:.1f}% spend reduction) "
                     f"at your projected monthly volume of {est_input_m:,.1f}M input / {est_output_m:,.1f}M output tokens.")

    verdict_html = f"""
    <div class="nexus-verdict-box">
        <div class="nexus-verdict-header">
            <span class="nexus-verdict-tag">Executive Decision Verdict</span>
            <span class="nexus-verdict-title">{" vs ".join(html.escape(str(_m["version_name"])) for _m in cmp_res["models_data"])}</span>
        </div>
        <div class="nexus-verdict-body">
            <p style="margin-bottom: 8px;">
                <strong>Cost & Throughput Analysis:</strong> {cost_line}
            </p>
            <p style="margin-bottom: 8px;">
                <strong>Architectural Recommendation:</strong> For latency-sensitive user-facing agents, conversational interfaces, and batch extraction, 
                <strong>{html.escape(str(cheapest_name))}</strong> provides optimal return on investment. {ctx_line}
            </p>
            <p style="margin-bottom: 0; color: var(--nx-muted); font-size: 0.82rem;">
                <strong>Summary Conclusion:</strong> Choose <strong>{html.escape(str(cheapest_name))}</strong> for cost leadership; {intel_line}
            </p>
        </div>
    </div>
    """
    render_html(verdict_html)

    # Secondary detail, one click away
    st.markdown("<div class='nx-spacer'></div>", unsafe_allow_html=True)
    tab_specs, tab_bench, tab_export = st.tabs(["Detailed spec cards", "Benchmark chart", "Export data"])
    with tab_specs:
        card_cols = st.columns(n_models)
        for idx, m in enumerate(models_list):
            with card_cols[idx]:
                in_best = '<span class="nexus-best-badge">Best</span>' if (m["input_price_conv"] == min_in_cost and not all_same_in) else ""
                out_best = '<span class="nexus-best-badge">Best</span>' if (m["output_price_conv"] == min_out_cost and not all_same_out) else ""
                monthly_best = '<span class="nexus-best-badge">Best</span>' if (m["monthly_cost"] == min_monthly and len(models_list) > 1) else ""
                ctx_best = '<span class="nexus-best-badge">Best</span>' if (m["context_length"] == max_context_len and not all_same_ctx) else ""
                max_out_best = '<span class="nexus-best-badge">Best</span>' if (m["max_output_tokens"] == max_out_tokens and not all_same_max_out) else ""
                rate_best = '<span class="nexus-best-badge">Best</span>' if (m["avg_rating"] == max_user_rating and not all_same_rate and m["avg_rating"] > 0) else ""

                tools_val = "✓ Supported" if m["supports_tool_use"] else "✕ No"
                cot_val = "✓ Supported" if m["supports_reasoning"] else "✕ No"
                vision_val = "✓ Supported" if m.get("supports_vision") else "✕ Text Only"

                pricing_rows = ""
                if not (diff_only and all_same_in):
                    pricing_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Cost for every 1M tokens (~750,000 words) you send to the AI.">Input / 1M:</span><span class="nexus-compare-val">{sym}{m["input_price_conv"]:.3f}{in_best}</span></div>'
                if not (diff_only and all_same_out):
                    pricing_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Cost for every 1M tokens (~750,000 words) the AI writes back.">Output / 1M:</span><span class="nexus-compare-val">{sym}{m["output_price_conv"]:.3f}{out_best}</span></div>'
                pricing_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Estimated monthly bill based on the volume sliders above.">Est. Spend:</span><span class="nexus-compare-val" style="color: var(--nx-accent);">{sym}{m["monthly_cost"]:,.2f}/mo{monthly_best}</span></div>'

                context_rows = ""
                if not (diff_only and all_same_ctx):
                    context_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Context Window: maximum text the AI can read in one conversation.">Reading Memory:</span><span class="nexus-compare-val">{format_context(m["context_length"])}{ctx_best}</span></div>'
                if not (diff_only and all_same_max_out):
                    context_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Maximum length of a single AI reply in tokens.">Max Reply Length:</span><span class="nexus-compare-val">{format_context(m["max_output_tokens"])}{max_out_best}</span></div>'

                cap_rows = ""
                if not (diff_only and all_same_rate):
                    rev_cnt = int(m.get("review_count") or 0)
                    rating_str = f"★ {m['avg_rating']:.2f} ({rev_cnt})" if m['avg_rating'] > 0 else "No reviews yet"
                    cap_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Verified community user rating out of 5 stars.">Rating:</span><span class="nexus-compare-val">{rating_str}{rate_best}</span></div>'
                if not (diff_only and all_same_tools):
                    cap_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Can connect to external APIs, search tools, or code runners.">Tool Calling:</span><span class="nexus-compare-val">{tools_val}</span></div>'
                if not (diff_only and all_same_cot):
                    cap_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Built for step-by-step logical, math, and complex problem solving.">Reasoning:</span><span class="nexus-compare-val">{cot_val}</span></div>'
                if not (diff_only and all_same_vision):
                    cap_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Can read and analyze uploaded images, screenshots, or charts.">Vision / Multimodal:</span><span class="nexus-compare-val">{vision_val}</span></div>'
                coding_val = "✓ Supported" if (m["supports_tool_use"] or m["supports_reasoning"] or "code" in str(m.get("version_name") or "").lower() or "coder" in str(m.get("version_name") or "").lower()) else "General"
                cap_rows += f'<div class="nexus-compare-row"><span class="nexus-compare-label nexus-term" data-tooltip="Suitability for programming, debugging, and code generation.">Coding Support:</span><span class="nexus-compare-val">{coding_val}</span></div>'

                lims = m.get("limitations") or []
                lim_block = (
                    f'<div style="margin-top:8px;padding-top:8px;border-top:1px solid rgba(0,0,0,0.08);font-size:0.76rem;color:var(--nx-amber);">'
                    f'<strong>Limitations:</strong> {html.escape("; ".join(str(x) for x in lims[:2]))}</div>'
                ) if lims else ""

                render_html(f"""
                <div class="nexus-compare-card">
                    <div class="nexus-compare-header">
                        <div style="display:flex;align-items:center;gap:10px;">{logo_img(str(m['provider_name']), 24)}<div class="nexus-compare-title">{html.escape(str(m['version_name']))}</div></div>
                        <div class="nexus-compare-meta">{html.escape(str(m['provider_name']))} · ISO {html.escape(str(m['headquarters_country']))} · {html.escape(str(m.get('input_modalities') or 'text')).upper()}</div>
                    </div>
                    <div class="nexus-compare-section-title">Pricing & Spend</div>
                    {pricing_rows}
                    <div class="nexus-compare-section-title">Memory & Output</div>
                    {context_rows}
                    <div class="nexus-compare-section-title">Quality & Architecture</div>
                    {cap_rows}
                    {lim_block}
                </div>
                """)
                if st.button("Deep Profile →", key=f"cmp_prof_btn_{m['version_id']}_{idx}", use_container_width=True):
                    st.session_state.selected_models = m["version_id"]
                    st.switch_page(nav_pages["profile"])


    with tab_bench:
        # Horizontal Grouped Bar Chart for Benchmarks using CHART_PALETTE
        if cmp_res["benchmark_chart_rows"]:
            df_bench = pd.DataFrame(cmp_res["benchmark_chart_rows"])
            m_names = [m["version_name"] for m in cmp_res["models_data"]]
            color_scale = alt.Scale(domain=m_names, range=CHART_PALETTE[:len(m_names)])
            bench_tooltips = [
                alt.Tooltip('Benchmark:N', title='Benchmark'),
                alt.Tooltip('Model:N', title='Model'),
                alt.Tooltip('Display_Score:N', title='Score'),
                alt.Tooltip('Score_Pct:Q', title='Normalized %', format='.1f'),
            ]
            if 'Provenance' in df_bench.columns:
                bench_tooltips.append(alt.Tooltip('Provenance:N', title='Data Source'))

            h_chart = alt.Chart(df_bench).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3).encode(
                y=alt.Y('Benchmark:N', title=None, sort='-x', axis=alt.Axis(labelFontSize=12)),
                x=alt.X('Score_Pct:Q', title='Score (% of Benchmark Suite Max)', scale=alt.Scale(domain=[0, 100])),
                yOffset='Model:N',
                color=alt.Color('Model:N', scale=color_scale, legend=alt.Legend(title=None, orient='top')),
                tooltip=bench_tooltips,
            ).properties(height=360)
            st.altair_chart(apply_altair_dark_theme(h_chart), use_container_width=True)
            st.caption("Only benchmarks with registered scores for each model are plotted above (untested models are omitted rather than shown as 0%).")
            _render_export_bar(df_bench, "nexus_comparison_benchmarks", "cmp_bench_export", label="Export Benchmark Comparison")
        else:
            st.info("No shared benchmark evaluations found yet for the selected models.")


    with tab_export:
        _cmp_spec_rows = [
            {
                "Model": m["version_name"],
                "Provider": m["provider_name"],
                "Country": m["headquarters_country"],
                f"Input / 1M ({sym})": m["input_price_conv"],
                f"Output / 1M ({sym})": m["output_price_conv"],
                f"Est Monthly Cost ({sym})": round(m["monthly_cost"], 2),
                "Context Window": m["context_length"],
                "Max Output": m["max_output_tokens"],
                "Rating": m["avg_rating"],
                "Tool Calling": bool(m["supports_tool_use"]),
                "Reasoning": bool(m["supports_reasoning"]),
            }
            for m in models_list
        ]
        _render_export_bar(_cmp_spec_rows, "nexus_model_comparison_specs", "cmp_specs_export", label="Export Model Specification Comparison")



# ==============================================================================
# WORKSPACE 3: PERFORMANCE LEADERBOARDS (Artificial Analysis-style)
# ==============================================================================
BENCHMARK_DETAILS = {
    "SWE-bench Verified": {
        "domain": "Software Engineering & Autonomous Coding",
        "description": "Tests the model's ability to autonomously resolve real-world software engineering issues and pull requests sampled from popular open-source Python repositories (e.g. sympy, django, scikit-learn). Validates patch generation against hidden unit tests.",
        "metric": "Resolved Issue Rate (%)",
        "scale": "0% - 100% (Higher is better)",
        "why_it_matters": "The premier industry gold standard for agentic coding, automated bug fixing, and developer productivity tooling."
    },
    "MMLU-Pro": {
        "domain": "Advanced Collegiate Reasoning & STEM",
        "description": "An upgraded, harder variant of Massive Multitask Language Understanding spanning 14 collegiate-level disciplines (computer science, law, biology, physics, microeconomics, and mathematics) designed to challenge frontier LLMs.",
        "metric": "Multi-choice Accuracy (%)",
        "scale": "0% - 100% (Higher is better)",
        "why_it_matters": "Evaluates factual knowledge breadth, college-level domain expertise, and complex multi-step reasoning capabilities."
    },
    "Chatbot Arena Elo": {
        "domain": "Human Preference & Conversational Utility",
        "description": "Crowdsourced blind pairwise human evaluation from LMSYS Chatbot Arena where users submit arbitrary prompts and vote on side-by-side model completions without knowing the model identity.",
        "metric": "Bradley-Terry Elo Rating",
        "scale": "Typical frontier range: 1100 - 1450+ Elo",
        "why_it_matters": "Reflects real-world human satisfaction, helpfulness, formatting quality, and instruction adherence across unpredictable conversational prompts."
    },
    "GSM8K & MATH": {
        "domain": "Multi-Step Mathematical Problem Solving",
        "description": "Combines Grade School Math (GSM8K) word problems with challenging high-school and Olympiad-level competition mathematics (MATH) requiring symbolic reasoning and intermediate derivations.",
        "metric": "Exact Match Accuracy (%)",
        "scale": "0% - 100% (Higher is better)",
        "why_it_matters": "Validates logical consistency, quantitative deduction, and step-by-step chain-of-thought (CoT) reasoning accuracy."
    },
    "HumanEval": {
        "domain": "Functional Code Synthesis",
        "description": "OpenAI's benchmark evaluating Python function generation from docstrings and signatures, validating synthesized code against comprehensive hidden unit test suites.",
        "metric": "Pass@1 Correctness (%)",
        "scale": "0% - 100% (Higher is better)",
        "why_it_matters": "Measures core programming syntax mastery, algorithmic problem-solving, and functional correctness without execution errors."
    },
    "GPQA Diamond": {
        "domain": "Expert Scientific Research & Graduate STEM",
        "description": "Graduate-Level Google-Proof Q&A written and verified by domain experts (PhD holders in biology, physics, and organic chemistry) specifically designed to resist web search shortcuts.",
        "metric": "Accuracy (%)",
        "scale": "0% - 100% (Expert human baseline ~34%, frontier models >60%)",
        "why_it_matters": "Evaluates whether an AI model possesses genuine expert-level scientific intuition and can act as an autonomous research assistant."
    }
}


def page_leaderboard():
    render_header(
        "leaderboard",
        "AI Quality & Value Rankings",
        "See which AI tools rank highest in verified benchmarks, price-to-quality value, budget friendliness, and user ratings.",
        help_title="Rankings Guide",
        help_desc="Pick a single benchmark category, filter by lab, price, or capability, or inspect Value Rankings with transparent formulas and assumptions."
    )

    b_suites = data.get_benchmark_suites()
    bench_dict = {b["name"]: b for b in b_suites}

    tab_score, tab_value, tab_cost, tab_context, tab_rating, tab_all = st.tabs([
        "Benchmarks", "Value", "Cost", "Context", "Ratings", "Full Matrix"
    ])

    sym = curr_info["symbol"]

    with tab_score:
        l_col1, l_col2, l_col3 = st.columns([2.8, 2.0, 1.8])
        with l_col1:
            preferred = "SWE-bench Verified" if "SWE-bench Verified" in bench_dict else list(bench_dict.keys())[0]
            sel_suite = st.selectbox("Benchmark Suite", list(bench_dict.keys()), index=list(bench_dict.keys()).index(preferred), help="Pick one standardized test category (such as Coding, Math, or Reasoning) to rank models fairly.", key="lead_suite_sel")
            suite_info = bench_dict[sel_suite]
        with l_col2:
            provider_list, _, _ = data.get_filter_options()
            lead_lab_filter = st.multiselect("Filter by Lab", provider_list, default=[], placeholder="All Labs", help="Show only models from specific AI companies.", key="lead_lab_filter")
        with l_col3:
            lead_cap_filter = st.selectbox(
                "Capability Filter",
                ["All", "Tool Calling", "Reasoning", "Vision", "Image Gen", "Free Only"],
                help="Filter for specific abilities like tool calling, image reading, or free models.",
                key="lead_cap_filter",
            )

        lf1, lf2, lf3 = st.columns([2.2, 2.0, 2.2])
        with lf1:
            use_price_cap = st.checkbox("Limit Max Input Price", value=False, help="Only include models whose input token price stays below your cap.", key="lead_use_price_cap")
            lead_max_price = None
            if use_price_cap:
                lead_max_price = st.number_input(
                    f"Max Input / 1M ({sym})",
                    min_value=0.0,
                    max_value=500.0 * curr_info["rate"],
                    value=round(5.0 * curr_info["rate"], 2),
                    step=0.5,
                    help="Maximum cost per 1M input tokens (~750,000 words).",
                    key="lead_max_price_input",
                )
        with lf2:
            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
            lead_cot_only = st.checkbox("Reasoning Models Only", value=False, help="Show only models built for step-by-step logical and math reasoning.", key="lead_cot_filter")
        with lf3:
            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
            lead_verified_only = st.checkbox("Official Benchmarks Only", value=False, help="Hide seeded baseline checks and show only live Official leaderboard scores.", key="lead_verified_only")

        suite_meta = BENCHMARK_DETAILS.get(sel_suite, {
            "domain": suite_info.get("category", "General Evaluation"),
            "description": suite_info.get("description") or f"Evaluation suite measuring model capability on {sel_suite}.",
            "metric": "Evaluation Score",
            "scale": f"0 - {suite_info.get('max_score', 100)} (Higher is better)",
            "why_it_matters": "Evaluates real-world task quality within this single domain."
        })
        src_url = suite_info.get("source_url") or "Registry Evaluation Source"

        render_html(f"""
        <div class="nexus-suite-banner">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 10px;">
                <div>
                    <div style="font-size: 0.74rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--nx-accent); font-weight: 700;">{html.escape(str(suite_meta['domain']))}</div>
                    <div style="font-size: 1.15rem; font-weight: 700; color: var(--nx-ink); margin-top: 2px;">{html.escape(str(sel_suite))}</div>
                </div>
                <div style="display: flex; gap: 8px; flex-wrap: wrap;">
                    <span class="nexus-badge badge-neutral">Metric: <strong style="color: var(--nx-ink);">{html.escape(str(suite_meta['metric']))}</strong></span>
                    <span class="nexus-badge badge-neutral">Scale: <strong style="color: var(--nx-ink);">{html.escape(str(suite_meta['scale']))}</strong></span>
                </div>
            </div>
            <div style="font-size: 0.85rem; color: var(--nx-ink-2); line-height: 1.5; margin-top: 10px;">
                {html.escape(str(suite_meta['description']))}
            </div>
            <div style="font-size: 0.80rem; color: var(--nx-muted); margin-top: 8px; border-top: 1px solid var(--nx-line); padding-top: 6px;">
                <span style="color: var(--nx-accent); font-weight: 600;">Why it matters:</span> {html.escape(str(suite_meta['why_it_matters']))}
                · <span style="color: var(--nx-faint);">Suite Reference: {html.escape(str(src_url))}</span>
            </div>
        </div>
        """)

        board_rows = data.get_leaderboard(
            metric="score",
            filters={
                "suite_id": suite_info["benchmark_id"],
                "labs": lead_lab_filter,
                "reasoning_only": lead_cot_only,
                "max_price": lead_max_price,
                "verified_only": lead_verified_only,
                "capability": lead_cap_filter,
            },
            currency=st.session_state.currency
        )
        if board_rows:
            df_board = pd.DataFrame(board_rows).drop(columns=["version_id", "Rank_Style"], errors='ignore')
            _podium = "".join(
                f'<div class="nexus-winner-item" style="display:flex;align-items:center;gap:14px;">{logo_img(str(r.get("Lab") or ""), 30)}'
                f'<div><div class="nexus-winner-label">{html.escape(str(r.get("Rank") or ""))} · {html.escape(str(r.get("Lab") or ""))}</div>'
                f'<div class="nexus-winner-name">{html.escape(str(r.get("Model") or ""))}</div>'
                f'<div class="nexus-winner-sub">Score {float(r.get("Score") or 0):.1f}</div></div></div>'
                for r in board_rows[:3]
            )
            render_html(f'<div class="nexus-winner-strip" style="margin-bottom:16px;">{_podium}</div>')
            _render_styled_data_table(df_board, progress_col="Relative Score", sym=sym)
            st.caption("Models marked 'Official' come from live verified leaderboard feeds; 'Seeded Sample' entries are baseline reference evaluations.")
            _render_export_bar(df_board, f"nexus_leaderboard_{sel_suite}", "lead_score_export")
        else:
            render_html(empty_state_html("Nothing here yet."))
            st.info("No models matched these filters on this benchmark suite.")

    with tab_value:
        st.markdown("#### Value Rankings (Quality per Dollar on One Comparable Benchmark)")
        vc1, vc2, vc3 = st.columns([2.6, 2.0, 1.8])
        with vc1:
            v_pref = "SWE-bench Verified" if "SWE-bench Verified" in bench_dict else list(bench_dict.keys())[0]
            v_suite_name = st.selectbox("Benchmark for Value Comparison", list(bench_dict.keys()), index=list(bench_dict.keys()).index(v_pref), help="Pick one benchmark test to measure quality per dollar fairly.", key="val_suite_sel")
            v_suite = bench_dict[v_suite_name]
        with vc2:
            provider_list, _, _ = data.get_filter_options()
            val_labs = st.multiselect("Filter by Lab", provider_list, default=[], placeholder="All Labs", help="Limit Value Rankings to specific AI providers.", key="val_lab_filter")
        with vc3:
            val_cap = st.selectbox("Capability Filter", ["All", "Tool Calling", "Reasoning", "Vision", "Image Gen", "Free Only"], help="Filter for models with specific features.", key="val_cap_filter")

        vf1, vf2, vf3 = st.columns(3)
        with vf1:
            val_verified = st.checkbox("Official Benchmarks Only", value=False, help="Include only scores from verified public leaderboards.", key="val_verified_only")
        with vf2:
            val_reason = st.checkbox("Reasoning Models Only", value=False, help="Include only dedicated step-by-step reasoning models.", key="val_cot_filter")
        with vf3:
            val_use_cap = st.checkbox("Cap Max Input Price", value=False, help="Exclude expensive models above your chosen input price.", key="val_use_price_cap")
            val_max_p = st.number_input(
                f"Max Input ({sym}/1M)", min_value=0.0, max_value=500.0 * curr_info["rate"], value=round(5.0 * curr_info["rate"], 2), step=0.5, key="val_max_price"
            ) if val_use_cap else None

        val_res = data.get_value_rankings(
            suite_id=int(v_suite["benchmark_id"]),
            labs=val_labs,
            max_price=val_max_p,
            reasoning_only=val_reason,
            verified_only=val_verified,
            capability=val_cap,
            currency=st.session_state.currency,
        )
        st.info(
            f"**Formula:** `{val_res['formula']}`  \n"
            f"**Assumptions:** {val_res['assumptions']}  \n"
            f"**Limitations:** {val_res['limitations']}"
        )
        val_rows = val_res.get("rows") or []
        if val_rows:
            df_val = _ranking_dataframe(val_rows, drop_cols=("version_id",))
            _render_styled_data_table(df_val, sym=sym)
            _render_export_bar(df_val, f"nexus_value_rankings_{v_suite_name}", "lead_value_export")
        else:
            st.info("No benchmarked models matched the selected value filters.")

    with tab_cost:
        st.markdown("#### Lowest Token Ingestion Cost")
        cost_ranks = data.get_leaderboard(metric="cost", currency=st.session_state.currency)
        if cost_ranks:
            df_cost = _ranking_dataframe(cost_ranks)
            _render_styled_data_table(df_cost, sym=sym)
            _render_export_bar(df_cost, "nexus_leaderboard_cost_efficiency", "lead_cost_export")

    with tab_context:
        st.markdown("#### Frontier Context Window Capacity")
        ctx_ranks = data.get_leaderboard(metric="context", currency=st.session_state.currency)
        if ctx_ranks:
            df_ctx = _ranking_dataframe(ctx_ranks)
            _render_styled_data_table(df_ctx, sym=sym)
            _render_export_bar(df_ctx, "nexus_leaderboard_context_scaling", "lead_ctx_export")

    with tab_rating:
        st.markdown("#### Highest Developer Satisfaction")
        rate_ranks = data.get_leaderboard(metric="rating", currency=st.session_state.currency)
        if rate_ranks:
            df_rate = _ranking_dataframe(rate_ranks)
            _render_styled_data_table(df_rate, sym=sym)
            _render_export_bar(df_rate, "nexus_leaderboard_developer_ratings", "lead_rate_export")

    with tab_all:
        st.markdown("#### Frontier Multi-Suite Benchmark Comparison Matrix")
        st.caption("Cross-evaluation matrix comparing all models against every verified evaluation domain.")

        with st.expander("Benchmark Suites Reference Dossier (What Each Benchmark Refers To)", expanded=False):
            b_cols = st.columns(2)
            for idx, (b_name, b_info) in enumerate(BENCHMARK_DETAILS.items()):
                with b_cols[idx % 2]:
                    render_html(f"""
                    <div style="background: var(--nx-surface); backdrop-filter: blur(10px); border: 1px solid rgba(0, 113, 227, 0.20); border-radius: 8px; padding: 12px 14px; margin-bottom: 10px;">
                        <div style="font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--nx-accent); font-weight: 700;">{b_info['domain']}</div>
                        <div style="font-size: 0.95rem; font-weight: 700; color: var(--nx-ink); margin-top: 1px;">{b_name}</div>
                        <div style="font-size: 0.80rem; color: var(--nx-ink-2); margin-top: 6px; line-height: 1.4;">{b_info['description']}</div>
                        <div style="display: flex; gap: 6px; margin-top: 8px;">
                            <span class="nexus-badge badge-neutral" style="font-size: 0.70rem;">Metric: {b_info['metric']}</span>
                            <span class="nexus-badge badge-neutral" style="font-size: 0.70rem;">Scale: {b_info['scale']}</span>
                        </div>
                    </div>
                    """)

        al_c1, al_c2, al_c3 = st.columns([2.5, 1.8, 1.8])
        with al_c1:
            provider_list, _, _ = data.get_filter_options()
            all_bench_labs = st.multiselect("Filter by Lab", provider_list, default=[], placeholder="All Labs", key="all_bench_lab_filter")
        with al_c2:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            all_bench_cot = st.checkbox("Reasoning Models Only", value=False, key="all_bench_cot_filter")
        with al_c3:
            st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
            all_bench_eval_only = st.checkbox("Evaluated Models Only", value=True, key="all_bench_eval_only_chk", help="Filter out models with no recorded evaluations")

        matrix_rows = data.get_all_benchmarks_matrix(
            filters={"labs": all_bench_labs, "reasoning_only": all_bench_cot},
            currency=st.session_state.currency
        )
        if all_bench_eval_only:
            matrix_rows = [r for r in matrix_rows if r.get("Average Score", 0) > 0]

        if matrix_rows:
            df_mat = pd.DataFrame(matrix_rows)
            suites_cols = [c for c in df_mat.columns if c not in ("version_id", "Model", "Lab", "Average Score", "Input / 1M", "Rating")]

            def _fmt_score(x):
                try:
                    if x is None or str(x) == "None":
                        return "—"
                    v = float(x)
                    return f"{v:.1f}" if v > 0 else "—"
                except Exception:
                    return "—"

            def _score_pct(x):
                """Return 0-100 float for heat fill."""
                try:
                    if x is None or str(x) == "None":
                        return 0
                    v = float(x)
                    # Chatbot Arena Elo is 1000-1600 range; normalise others to 0-100
                    if v > 200:
                        return min(100, round((v - 1000) / 6.0, 1))
                    return min(100, max(0, v))
                except Exception:
                    return 0

            # Build header
            th_suites = "".join([
                f'<th class="num" style="font-size:0.70rem;" title="{sc}">{sc[:10]}…</th>' if len(sc) > 11
                else f'<th class="num" style="font-size:0.70rem;">{sc}</th>'
                for sc in suites_cols
            ])
            matrix_header = f"""
            <tr>
                <th style="width:38px;">#</th>
                <th>Model</th>
                <th>Lab</th>
                <th class="num">Avg</th>
                <th class="num">Input/1M ({sym})</th>
                <th class="num">★ Rtg</th>
                {th_suites}
            </tr>"""

            matrix_body = ""
            for idx, r in enumerate(matrix_rows):
                medal = ["🥇","🥈","🥉"][idx] if idx < 3 else f"<span style='color:var(--nx-faint);font-family:var(--font-mono);font-size:0.78rem;'>#{idx+1}</span>"
                avg_sc = r.get("Average Score", 0) or 0
                avg_disp = f"{avg_sc:.1f}" if avg_sc > 0 else "—"
                in_p = r.get("Input / 1M", 0) or 0
                in_disp = f"{sym}{in_p:.3f}" if in_p > 0 else "Free"
                rtg = r.get("Rating", 0) or 0
                rtg_disp = f"★ {rtg:.2f}" if rtg > 0 else "—"
                vid = r.get("version_id", 0)

                suite_tds = ""
                for sc in suites_cols:
                    raw_val = r.get(sc)
                    disp = _fmt_score(raw_val)
                    pct = _score_pct(raw_val)
                    if disp == "—":
                        suite_tds += f'<td class="num" style="color:var(--nx-line-2);font-family:var(--font-mono);font-size:0.78rem;">—</td>'
                    else:
                        # heat fill: lime at high score
                        heat = max(0, min(1, pct / 100.0))
                        r_col = int(200 * (1 - heat) + 54 * heat)
                        g_col = int(241 * heat + 95 * (1 - heat))
                        b_col = int(105 * heat + 55 * (1 - heat))
                        txt_col = "var(--nx-ink)" if heat > 0.6 else "var(--nx-ink-2)"
                        suite_tds += f'<td class="num" style="font-family:var(--font-mono);font-size:0.80rem;background:rgba({r_col},{g_col},{b_col},0.18);color:{txt_col};">{disp}</td>'

                matrix_body += f"""
                <tr data-vid="{vid}">
                    <td style="width:38px;">{medal}</td>
                    <td style="font-weight:600;color:var(--nx-ink);font-size:0.86rem;">{r.get('Model','')}</td>
                    <td><span class="nexus-badge badge-neutral" style="font-size:0.72rem;">{r.get('Lab','')}</span></td>
                    <td class="num" style="font-weight:700;color:var(--nx-accent);font-family:var(--font-mono);font-size:0.84rem;">{avg_disp}</td>
                    <td class="num" style="color:var(--nx-muted);font-family:var(--font-mono);font-size:0.80rem;">{in_disp}</td>
                    <td class="num" style="color:var(--nx-amber);font-size:0.80rem;">{rtg_disp}</td>
                    {suite_tds}
                </tr>"""

            render_html(f"""
            <div class="nexus-table-container" style="overflow-x:auto;max-height:580px;">
                <table class="nexus-table" style="min-width:900px;">
                    <thead>{matrix_header}</thead>
                    <tbody>{matrix_body}</tbody>
                </table>
            </div>
            """)

            # Quick profile jump
            model_names_mat = [r.get("Model","") for r in matrix_rows]
            mc1, mc2 = st.columns([4, 2])
            with mc1:
                sel_mat_name = st.selectbox("Jump to Model Profile:", model_names_mat, key="matrix_jump_sel", label_visibility="collapsed")
            with mc2:
                if st.button("Open Deep Profile →", key="matrix_open_profile_btn", type="primary", use_container_width=True):
                    sel_mat_vid = next((r["version_id"] for r in matrix_rows if r.get("Model") == sel_mat_name), None)
                    if sel_mat_vid:
                        st.session_state.selected_models = sel_mat_vid
                        st.switch_page(nav_pages["profile"])
            _render_export_bar(df_mat.drop(columns=["version_id"], errors="ignore"), "nexus_all_benchmarks_matrix", "lead_matrix_export")
        else:
            render_html(empty_state_html("Nothing here yet."))
            st.info("No models match the selected benchmark filters.")


# ==============================================================================
# WORKSPACE 4: DEEP MODEL PROFILE
# ==============================================================================
def page_profile():
    models_dir = data.get_model_selection_list()
    names_map = {f"{m['version_name']} ({m['provider_name']})": m['version_id'] for m in models_dir}

    default_idx = 0
    for idx, (label, vid) in enumerate(names_map.items()):
        if vid == st.session_state.selected_models:
            default_idx = idx
            break

    render_header(
        "profile",
        "Model Details & Pricing",
        "View one AI model's strengths, price history, real user reviews, and setup guide in one place.",
        help_title="Model Details Guide",
        help_desc="Pick any AI model from the dropdown to check what it excels at, how its price changed over time, and what users say about it."
    )

    m_sel_col1, m_sel_col2 = st.columns([4, 1.8])
    with m_sel_col1:
        profile_choice = st.selectbox("Target Model to Audit:", list(names_map.keys()), index=default_idx, key="prof_target_sel")
        target_vid = names_map[profile_choice]
        st.session_state.selected_models = target_vid
    with m_sel_col2:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("Compare This Model", key=f"prof_compare_this_{target_vid}", type="primary", help="Add this model to Compare and view it side-by-side with other models.", use_container_width=True):
            cur_cmp = [v for v in (st.session_state.compare_list or []) if v != target_vid]
            st.session_state.compare_list = ([target_vid] + cur_cmp)[:4]
            st.switch_page(nav_pages["compare"])

    # Fetch deep profile data via Data Layer
    model_detail = data.get_model(target_vid, currency=st.session_state.currency)
    if not model_detail:
        st.error("Model specifications could not be loaded.")
        return

    model_data = model_detail["profile"]
    sym = model_detail["currency_symbol"]

    # Enqueue to Recent Views Circular Queue DSA
    data.add_recent_view(st.session_state.session_id, target_vid, model_data.get("version_name", "Model"))

    model_country = format_country(model_data.get('headquarters_country'))
    in_p = float(model_detail.get('input_price_converted') or 0.0)
    _raw_out_p = model_detail.get('output_price_converted')
    if _raw_out_p is None:
        _raw_out_p = float(model_data.get('output_price_per_1m_tokens') or 0.0) * curr_info["rate"]
    out_p = float(_raw_out_p or 0.0)
    m_in_price = f"{sym}{in_p:.3f}" if in_p > 0 else "Free"
    m_out_price = f"{sym}{out_p:.3f}" if out_p > 0 else "Free"
    ctx_val = int(model_data.get("context_length") or 0)

    # Header Row
    render_html(f"""
    <div style="background: linear-gradient(135deg, rgba(0, 113, 227, 0.10) 0%, rgba(0, 113, 227, 0.04) 45%, var(--nx-surface) 100%); backdrop-filter: blur(12px); border: 1px solid rgba(0, 113, 227, 0.28); border-left: 4px solid var(--nx-accent); border-radius: 10px; padding: 18px 22px; margin-bottom: 20px; box-shadow: 0 8px 26px rgba(0,0,0,0.45);">
        <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 12px;">
            <div style="display: flex; align-items: center; gap: 14px;">
                {logo_img(str(model_data.get('provider_name', '')), 40)}
                <div>
                    <div style="font-size: 1.35rem; font-weight: 700; color: var(--nx-ink); letter-spacing: -0.02em;">{html.escape(str(model_data.get('version_name', '')))}</div>
                    <div style="font-size: 0.85rem; color: var(--nx-muted); margin-top: 2px;">{html.escape(str(model_data.get('provider_name', '')))} ({html.escape(str(model_country))}) · Family: {html.escape(str(model_data.get('family_name', '')))} · Released: {str(model_data.get('release_date', ''))[:10]}</div>
                </div>
            </div>
            <div style="display: flex; gap: 6px; flex-wrap: wrap;">
                <span class="nexus-badge badge-neutral nexus-tip" data-tooltip="Price per 1M tokens (~750,000 words) sent into the AI.">{m_in_price} / 1M Input</span>
                <span class="nexus-badge badge-neutral nexus-tip" data-tooltip="Price per 1M tokens (~750,000 words) written back by the AI.">{m_out_price} / 1M Output</span>
                <span class="nexus-badge badge-neutral nexus-tip" data-tooltip="Reading Memory: maximum text the AI can read in one conversation.">{format_context(ctx_val)} Context</span>
                <span class="nexus-badge badge-neutral nexus-tip" data-tooltip="Supported input types such as text, image, or audio.">{html.escape(str(model_data.get('input_modalities', 'Text')).upper())}</span>
            </div>
        </div>
        <p style="color: var(--nx-ink-2); margin-top: 10px; font-size: 0.88rem; line-height: 1.5; margin-bottom: 0;">{html.escape(str(model_data.get('description', '')))}</p>
    </div>
    """)

    tab_overview, tab_pricing, tab_benchmarks, tab_usecases, tab_reviews, tab_incidents = st.tabs([
        "Overview", "Pricing", "Benchmarks", "Use-Case Fit", "Reviews", "Incidents"
    ])

    with tab_overview:
        caps = model_detail["capabilities"]
        workloads = model_detail["use_cases"]
        revs = model_detail["reviews"]
        incs = model_detail["incidents"]
        avg_rev = float(model_data.get("avg_rating") or 0.0)
        rev_count = int(model_data.get("review_count") or len(revs))
        inc_count = int(model_data.get("incident_count") or len(incs))

        # A. Model Overview & B. Should You Choose This Model?
        best_tasks = [w.get("task_name") for w in sorted(workloads, key=lambda x: float(x.get("suitability_score") or 0), reverse=True)[:3] if w.get("task_name")]
        who_should = ", ".join(best_tasks) if best_tasks else "General text assistants & API workflows"

        avoid_notes = []
        if not model_data.get("supports_vision"):
            avoid_notes.append("image or visual analysis (text input only)")
        if not model_data.get("supports_tool_use"):
            avoid_notes.append("autonomous tool/function calling")
        if not model_data.get("supports_reasoning"):
            avoid_notes.append("heavy step-by-step formal reasoning")
        if in_p == 0 and out_p == 0:
            price_tier_note = "Free tier (great for testing, students, and low-cost prototypes; verify provider rate limits)."
        elif float(model_data.get("input_price_per_1m_tokens") or 0) <= 1.0:
            price_tier_note = "Budget-friendly tier (cost-effective for daily production traffic)."
        else:
            price_tier_note = "Premium tier (higher cost per token — best when output quality justifies the budget)."

        ov_c1, ov_c2 = st.columns(2)
        with ov_c1:
            rating_disp = f"★ {avg_rev:.2f}/5 ({rev_count} review{'s' if rev_count != 1 else ''})" if avg_rev > 0 else "No user reviews yet"
            render_html(f"""
            <div class="nexus-onboard-card nexus-accent-0" style="height: 100%;">
                <div class="nexus-onboard-card-title" style="margin-bottom: 8px;">A. Plain-English Model Overview</div>
                <div class="nexus-onboard-card-desc">
                    <strong>Best Fit:</strong> {html.escape(who_should)}<br/>
                    <strong>Reading Memory:</strong> {format_context(ctx_val)} tokens (~{max(1, ctx_val * 3 // 4):,} words per chat)<br/>
                    <strong>Features:</strong> Tools {'✓' if model_data.get('supports_tool_use') else '✕'} · Reasoning {'✓' if model_data.get('supports_reasoning') else '✕'} · Vision {'✓' if model_data.get('supports_vision') else '✕'}<br/>
                    <strong>Community &amp; Reliability:</strong> {rating_disp} · {inc_count} reported incident(s)
                </div>
            </div>
            """)
        with ov_c2:
            avoid_txt = "; ".join(avoid_notes) if avoid_notes else "No major architectural gaps in registry metadata — compare pricing against high-volume needs."
            render_html(f"""
            <div class="nexus-onboard-card nexus-accent-1" style="height: 100%;">
                <div class="nexus-onboard-card-title" style="margin-bottom: 8px;">B. Should You Choose This Model?</div>
                <div class="nexus-onboard-card-desc">
                    <strong>Cost Position:</strong> {html.escape(price_tier_note)}<br/>
                    <strong>Choose it if:</strong> You need {html.escape(who_should.lower())} within {m_in_price} / 1M input tokens.<br/>
                    <strong>Consider alternatives for:</strong> {html.escape(avoid_txt)}
                </div>
            </div>
            """)

        st.write("")
        # C. Practical Cost Examples (clean 4-column layout with Short vs Long toggle)
        st.markdown("#### C. Practical Monthly Cost Examples")
        ex_mode = st.radio(
            "Message Length Example:",
            ["Short Messages (500 in / 200 out)", "Long Documents (2,000 in / 500 out)"],
            horizontal=True,
            key=f"prof_cost_ex_mode_{target_vid}",
            help="Switch between typical chat messages and longer document/code prompts.",
        )
        ex_in_t, ex_out_t = (500, 200) if "Short" in ex_mode else (2000, 500)
        ex_1k_cost = (1000 * ex_in_t / 1_000_000.0) * in_p + (1000 * ex_out_t / 1_000_000.0) * out_p
        ex_10k_cost = (10000 * ex_in_t / 1_000_000.0) * in_p + (10000 * ex_out_t / 1_000_000.0) * out_p
        ex_per_req = (ex_in_t / 1_000_000.0) * in_p + (ex_out_t / 1_000_000.0) * out_p

        pc1, pc2, pc3, pc4 = st.columns([1.3, 1.3, 1.2, 1.2])
        pc1.metric("1,000 Requests / Month", "Free" if in_p == 0 and out_p == 0 else f"{sym}{ex_1k_cost:,.2f}", help=f"Assumes {ex_in_t:,} input + {ex_out_t:,} output tokens per request.")
        pc2.metric("10,000 Requests / Month", "Free" if in_p == 0 and out_p == 0 else f"{sym}{ex_10k_cost:,.2f}", help=f"Assumes {ex_in_t:,} input + {ex_out_t:,} output tokens per request.")
        pc3.metric("Cost / Request", "Free" if in_p == 0 and out_p == 0 else f"{sym}{ex_per_req:.5f}", help="Estimated API token cost for 1 message at this length.")
        with pc4:
            st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)
            if st.button("Cost Calculator →", key=f"prof_calc_btn_{target_vid}", help="Customize daily requests and token lengths in the full Cost Calculator.", use_container_width=True):
                st.switch_page(nav_pages["calculator"])
        st.caption(
            f"Using live prices ({m_in_price} in / {m_out_price} out per 1M). Actual invoices depend on prompt length, caching, and provider tiers."
        )

        if caps:
            st.markdown("#### Operational Capabilities")
            cap_cards = "".join([
                f"""<div class="nexus-spec-card">
                    <div class="nexus-spec-card-label">{html.escape(str(c['name']))}</div>
                    <div class="nexus-spec-card-val" style="color: var(--nx-accent);">{html.escape(str(c['proficiency']).title())}</div>
                    <div style="font-size: 0.78rem; color: var(--nx-muted); margin-top: 4px;">{html.escape(str(c.get('description', 'Verified in production workloads.')))}</div>
                </div>"""
                for c in caps
            ])
            render_html(f'<div class="nexus-spec-grid">{cap_cards}</div>')

        api_data = model_detail["api_gateway"]
        if api_data:
            st.markdown("#### API Gateway Specification")
            if is_logged_in():
                st.caption(f"Base Endpoint: `{api_data['base_url']}` | Auth: {api_data['auth_type']} | Rate Limit: {api_data['rate_limit_rpm']} RPM")
                snippet = f"""import requests

response = requests.post(
    "{api_data['base_url']}/chat/completions",
    headers={{"Authorization": "Bearer YOUR_API_KEY", "Content-Type": "application/json"}},
    json={{"model": "{model_data.get('external_id', '')}", "messages": [{{"role": "user", "content": "Explain quantum cryptography."}}]}}
)
print(response.json())"""
                st.code(snippet, language="python")
                _render_export_bar(
                    [{
                        "model": model_data.get("version_name", ""),
                        "external_id": model_data.get("external_id", ""),
                        "base_url": api_data.get("base_url", ""),
                        "endpoint": f"{api_data.get('base_url', '')}/chat/completions",
                        "auth_type": api_data.get("auth_type", ""),
                        "rate_limit_rpm": api_data.get("rate_limit_rpm", ""),
                    }],
                    f"nexus_{model_data.get('version_name', 'model')}_api_spec",
                    f"prof_api_export_{target_vid}",
                )
            else:
                st.caption(f"Auth: {api_data['auth_type']} | Rate Limit: {api_data['rate_limit_rpm']} RPM")
                render_guest_gate("view and copy the API Gateway specification", f"prof_api_{target_vid}")

    with tab_pricing:
        st.markdown(f"#### Current & Previous Pricing Track ({curr_info['name']} · {curr_info['code']})")
        ph_list = model_detail["pricing_history"]
        if ph_list:
            cur_ph = ph_list[0]
            p_k1, p_k2, p_k3 = st.columns(3)
            p_k1.metric("Current Input / 1M", f"{sym}{float(cur_ph.get('Input / 1M', 0)):.4f}", delta=cur_ph.get("Input Change") if cur_ph.get("Input Change") != "Initial" else None, delta_color="inverse")
            p_k2.metric("Current Output / 1M", f"{sym}{float(cur_ph.get('Output / 1M', 0)):.4f}", delta=cur_ph.get("Output Change") if cur_ph.get("Output Change") != "Initial" else None, delta_color="inverse")
            p_k3.metric("Effective Since", str(cur_ph.get("Effective Date", "—")))

            prev_ph = ph_list[1:]
            st.markdown("##### Previous Pricing History Track" if prev_ph else "##### Pricing History Ledger")
            if not prev_ph:
                st.caption("Showing initial launch pricing record (no prior price adjustments recorded yet).")

            if len(ph_list) >= 2:
                df_ph_plot = pd.DataFrame([
                    {"Date": r["Effective Date"], "Type": "Input / 1M", "Price": float(r["Input / 1M"])}
                    for r in reversed(ph_list)
                ] + [
                    {"Date": r["Effective Date"], "Type": "Output / 1M", "Price": float(r["Output / 1M"])}
                    for r in reversed(ph_list)
                ])
                ph_chart = (
                    alt.Chart(df_ph_plot)
                    .mark_line(point=True, strokeWidth=2.5)
                    .encode(
                        x=alt.X("Date:N", sort=None, title="Effective Date"),
                        y=alt.Y("Price:Q", title=f"Price per 1M Tokens ({curr_info['code']} {sym})"),
                        color=alt.Color("Type:N", scale=alt.Scale(domain=["Input / 1M", "Output / 1M"], range=["#0071e3", "#5e5ce6"]), legend=alt.Legend(title=None, orient="top")),
                        tooltip=["Date", "Type", "Price"],
                    )
                    .properties(height=230)
                )
                st.altair_chart(apply_altair_dark_theme(ph_chart), use_container_width=True)

            ph_rows_html = ""
            for r in ph_list:
                eff_date = str(r.get("Effective Date", ""))[:10]
                in_p = float(r.get("Input / 1M", 0))
                out_p = float(r.get("Output / 1M", 0))
                status_lbl = r.get("Status", "Current")
                status_badge = '<span class="nexus-badge badge-lime">Current</span>' if status_lbl == "Current" else '<span class="nexus-badge badge-neutral">Previous</span>'
                in_chg = r.get("Input Change", "Initial")
                out_chg = r.get("Output Change", "Initial")
                ph_rows_html += f"""
                <tr>
                    <td>{status_badge}</td>
                    <td style="color: var(--nx-muted); font-family: var(--font-mono);">{eff_date}</td>
                    <td class="num" style="color: var(--nx-accent); font-weight: 600;">{sym}{in_p:.4f}</td>
                    <td class="num">{sym}{out_p:.4f}</td>
                    <td class="num" style="color: var(--nx-muted); font-family: var(--font-mono);">{in_chg}</td>
                    <td class="num" style="color: var(--nx-muted); font-family: var(--font-mono);">{out_chg}</td>
                </tr>
                """
            render_html(f"""
            <div class="nexus-table-container">
                <table class="nexus-table">
                    <thead>
                        <tr>
                            <th>Track</th>
                            <th>Effective Date</th>
                            <th class="num">Input / 1M ({curr_info['code']} {sym})</th>
                            <th class="num">Output / 1M ({curr_info['code']} {sym})</th>
                            <th class="num">Input Δ</th>
                            <th class="num">Output Δ</th>
                        </tr>
                    </thead>
                    <tbody>
                        {ph_rows_html}
                    </tbody>
                </table>
            </div>
            """)
            _df_ph_exp = pd.DataFrame([
                {
                    "Status": r.get("Status", ""),
                    "Effective Date": r.get("Effective Date", ""),
                    f"Input / 1M ({curr_info['code']})": r.get("Input / 1M", 0.0),
                    f"Output / 1M ({curr_info['code']})": r.get("Output / 1M", 0.0),
                    "Input Change": r.get("Input Change", ""),
                    "Output Change": r.get("Output Change", ""),
                }
                for r in ph_list
            ])
            _render_export_bar(_df_ph_exp, f"nexus_{model_data.get('version_name', 'model')}_pricing_track", f"prof_pricing_export_{target_vid}")
        else:
            st.info("No historical pricing records found.")

    with tab_benchmarks:
        st.markdown("#### Verified Benchmark Evaluations")
        bench_ranks = data.get_model_benchmark_ranks(target_vid)
        if bench_ranks:
            df_br = pd.DataFrame(bench_ranks)

            # Horizontal bar chart of this model's scores (one bar per suite, shared chart theme)
            b_chart = alt.Chart(df_br).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3).encode(
                y=alt.Y('suite_name:N', sort='-x', title=None, axis=alt.Axis(labelFontSize=12)),
                x=alt.X('pct_score:Q', title='Score (% of Suite Max)', scale=alt.Scale(domain=[0, 100])),
                color=alt.value('#0071e3'),
                tooltip=[
                    alt.Tooltip('suite_name:N', title='Benchmark Suite'),
                    alt.Tooltip('display_score:N', title='Score'),
                    alt.Tooltip('pct_score:Q', title='Normalized %', format='.1f'),
                    alt.Tooltip('rank_str:N', title='Catalog Rank')
                ]
            ).properties(height=260)
            st.altair_chart(apply_altair_dark_theme(b_chart), use_container_width=True)

            # Compact list/grid: suite name, score, rank among all models + explicit Official vs Seeded provenance
            off_cnt = sum(1 for b in bench_ranks if b.get("is_official"))
            seed_cnt = len(bench_ranks) - off_cnt
            st.markdown("##### Performance by Suite & Data Provenance")
            st.caption(f"Showing {len(bench_ranks)} test suites: {off_cnt} Official Benchmark(s) · {seed_cnt} Seeded Sample baseline(s)")
            rank_cards = "".join([
                f"""<div class="nexus-spec-card" title="{b.get('source', '')}">
                    <div style="display: flex; justify-content: space-between; align-items: center; gap: 6px;">
                        <span class="nexus-spec-card-label" title="{b.get('category', 'Benchmark')}">{b['suite_name']}</span>
                        {'<span class="nexus-badge badge-lime" style="font-size: 0.65rem; padding: 1px 6px;">Official</span>' if b.get('is_official') else '<span class="nexus-badge badge-neutral" style="font-size: 0.65rem; padding: 1px 6px;">Seeded Sample</span>'}
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: baseline; margin-top: 4px;">
                        <span class="nexus-spec-card-val" style="color: var(--nx-accent);">{b['display_score']}</span>
                        <span class="nexus-badge badge-neutral" style="font-family: var(--font-mono); font-size: 0.76rem;">{b['rank_str']}</span>
                    </div>
                </div>"""
                for b in bench_ranks
            ])
            render_html(f'<div class="nexus-spec-grid">{rank_cards}</div>')

            # View in Leaderboard button
            st.write("")
            b_c1, b_c2 = st.columns([4, 1.6])
            with b_c2:
                if st.button("View in Leaderboard →", key="prof_view_in_leaderboard_btn", type="primary", use_container_width=True):
                    st.switch_page(nav_pages["leaderboard"])
            _render_export_bar(df_br, f"nexus_{model_data.get('version_name', 'model')}_benchmarks", f"prof_bench_export_{target_vid}")
        else:
            st.info("No quantitative benchmark evaluation records registered for this model.")

    with tab_usecases:
        st.markdown("#### Enterprise Workload Suitability")
        workloads = model_detail["use_cases"]
        if workloads:
            uc_cards = "".join([
                f"""<div class="nexus-spec-card">
                    <div class="nexus-spec-card-label">{w.get('task_name', 'Task')}</div>
                    <div style="display: flex; justify-content: space-between; align-items: baseline; margin-top: 4px;">
                        <span class="nexus-spec-card-val" style="color: var(--nx-accent);">{float(w.get('suitability_score') or 0):.2f} / 1.00 ({int(float(w.get('suitability_score') or 0) * 100)}%)</span>
                        <span class="nexus-badge badge-neutral">{w.get('cost_efficiency_tier', 'Standard').title()}</span>
                    </div>
                    <div style="font-size: 0.78rem; color: var(--nx-muted); margin-top: 6px;">{w.get('notes', 'Verified for enterprise workloads.')}</div>
                </div>"""
                for w in workloads
            ])
            render_html(f'<div class="nexus-spec-grid">{uc_cards}</div>')
            _render_export_bar(workloads, f"nexus_{model_data.get('version_name', 'model')}_usecases", f"prof_uc_export_{target_vid}")
        else:
            st.info("No use-case assessments available.")

    with tab_reviews:
        st.markdown("#### Verified Developer Reviews")
        model_reviews = model_detail["reviews"]
        if model_reviews:
            rev_rows_html = ""
            for rev in model_reviews:
                score = int(rev.get("rating", 5))
                stars_str = "★" * score + "☆" * (5 - score)
                rev_rows_html += f"""
                <tr>
                    <td style="color: var(--nx-accent); font-weight: 700; width: 110px;">{stars_str}</td>
                    <td style="font-weight: 600; color: var(--nx-ink); width: 200px;">{rev.get('title', '')}</td>
                    <td style="width: 150px; color: var(--nx-muted); font-size: 0.82rem;">{rev.get('reviewer_name', '')}</td>
                    <td style="color: var(--nx-ink-2); line-height: 1.4;">{rev.get('review_text', '')}</td>
                    <td class="num" style="width: 110px; font-size: 0.78rem; color: var(--nx-muted);">{str(rev.get('created_at', ''))[:10]}</td>
                </tr>
                """
            render_html(f"""
            <div class="nexus-table-container">
                <table class="nexus-table">
                    <thead>
                        <tr>
                            <th style="width: 110px;">Rating</th>
                            <th style="width: 200px;">Title</th>
                            <th style="width: 150px;">Reviewer</th>
                            <th>Observations</th>
                            <th class="num" style="width: 110px;">Date</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rev_rows_html}
                    </tbody>
                </table>
            </div>
            """)
            _render_export_bar(model_reviews, f"nexus_{model_data.get('version_name', 'model')}_reviews", f"prof_rev_export_{target_vid}")
        else:
            st.info("No developer reviews submitted for this model yet.")

        with st.expander("Submit a Production Review"):
            if not is_logged_in():
                render_guest_gate("submit a developer review", f"prof_rev_{target_vid}")
            else:
                _f_nonce = st.session_state.form_reset_nonce
                with st.form(f"review_form_{target_vid}_{_f_nonce}", clear_on_submit=False):
                    rf1, rf2 = st.columns(2)
                    with rf1:
                        r_name = st.text_input("Reviewer Name / Organization:", value=st.session_state.auth_user)
                        r_stars = st.slider("Rating Score (1-5):", 1, 5, 5)
                    with rf2:
                        r_title = st.text_input("Review Title:", placeholder="e.g. Robust throughput and low latency")
                        r_body = st.text_area("Review Observations:")
                    sub_btn = st.form_submit_button("Publish Developer Review", type="primary")
                    if sub_btn:
                        if r_title.strip() and r_body.strip():
                            data.submit_review(target_vid, r_name, r_stars, r_title.strip(), r_body.strip())
                            _push_flash("Review submitted and sent to Admin Portal for approval!", icon="✅")
                            st.session_state.form_reset_nonce += 1
                            st.rerun()
                        else:
                            st.warning("Please provide both a title and review observations.")

    with tab_incidents:
        st.markdown("#### Production Incidents Ledger")
        incidents = model_detail["incidents"]
        if incidents:
            inc_rows_html = ""
            for inc in incidents:
                sev = str(inc.get("severity", "medium")).lower()
                if sev in ("high", "critical"):
                    sev_badge = '<span class="nexus-badge badge-high">HIGH</span>'
                elif sev == "medium":
                    sev_badge = '<span class="nexus-badge badge-med">MEDIUM</span>'
                else:
                    sev_badge = '<span class="nexus-badge badge-low">LOW</span>'

                mode = str(inc.get("error_type", "hallucination")).title()
                time_str = str(inc.get("created_at", ""))[:19]
                desc_str = str(inc.get("description", ""))

                inc_rows_html += f"""
                <tr>
                    <td style="width: 100px;">{sev_badge}</td>
                    <td style="width: 140px;"><span class="nexus-badge badge-neutral">{mode}</span></td>
                    <td style="color: var(--nx-ink-2); line-height: 1.4;">{desc_str}</td>
                    <td style="width: 140px; color: var(--nx-muted); font-size: 0.82rem;">{inc.get('reporter_name', 'Auditor')}</td>
                    <td class="num" style="width: 160px; font-size: 0.78rem; color: var(--nx-muted);">{time_str}</td>
                </tr>
                """

            render_html(f"""
            <div class="nexus-table-container">
                <table class="nexus-table">
                    <thead>
                        <tr>
                            <th style="width: 92px;">Severity</th>
                            <th style="width: 130px;">Failure Mode</th>
                            <th>Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        {inc_rows_html}
                    </tbody>
                </table>
            </div>
            """)
            _render_export_bar(incidents, f"nexus_{model_data.get('version_name', 'model')}_incidents", f"prof_inc_export_{target_vid}")
        else:
            st.success("Zero active incidents recorded for this model.")

        with st.expander("Report Incident or Hallucination"):
            if not is_logged_in():
                render_guest_gate("log an incident report", f"prof_inc_{target_vid}")
            else:
                _f_nonce = st.session_state.form_reset_nonce
                with st.form(f"incident_form_{target_vid}_{_f_nonce}", clear_on_submit=False):
                    bf1, bf2 = st.columns(2)
                    with bf1:
                        err_t = st.selectbox("Failure Mode:", ["hallucination", "refusal", "timeout", "formatting", "incorrect"])
                        err_s = st.selectbox("Severity Level:", ["low", "medium", "high", "critical"])
                    with bf2:
                        err_d = st.text_area("Incident Description:", placeholder="Detail unexpected refusal or incorrect output...")
                    inc_btn = st.form_submit_button("Log Incident Report", type="primary")
                    if inc_btn:
                        if err_d.strip():
                            data.log_incident(target_vid, st.session_state.auth_user, err_t, err_s, err_d.strip())
                            _push_flash("Incident report logged successfully!", icon="✅")
                            st.session_state.form_reset_nonce += 1
                            st.rerun()
                        else:
                            st.warning("Please provide incident details.")


# ==============================================================================
# WORKSPACE 5: FIND A MODEL (INTELLIGENT NATURAL-LANGUAGE & GUIDED FINDER)
# ==============================================================================
_FRIENDLY_USE_CASES = [
    ("Coding & Software Development", "Software Engineering & Coding"),
    ("Writing & Content Creation", "Creative Writing & Scriptwriting"),
    ("Research & Studying", "Academic Research & Literature Review"),
    ("Mathematics & Data Analysis", "Financial Data Extraction & Analysis"),
    ("Customer Support", "Customer Support Agent"),
    ("Image Generation", "Image Generation & Visual Creation"),
    ("Automation & Multi-Step Tasks", "Autonomous Task Execution"),
]

_EXAMPLE_DISCOVERY_PROMPTS = [
    ("Student Coding ($10/mo)", "I need an AI to help me learn Python and fix coding errors for under $10 a month"),
    ("Customer Support Bot", "I want an AI chatbot for customer support handling 500 short queries daily on a small budget"),
    ("Long PDF Research", "I need an AI that can read long research PDFs and summarize academic papers accurately"),
    ("Business Automation + Tools", "We need a reliable model with tool calling and reasoning for workflow automation around $30/month"),
    ("Free Writing Assistant", "I want a free AI for writing emails, blog posts, and creative content"),
    ("Vision & Chart Analysis", "I need an AI with vision capabilities to read screenshots, charts, and diagrams accurately"),
]

_PRIORITY_LABELS = {
    "lowest_cost": "Lowest Cost",
    "balanced": "Balanced Value",
    "best_quality": "Best Quality",
    "speed": "Fast Response",
    "long_context": "Long Memory / Documents",
}


def _set_discovery_example(widget_key: str, text_val: str) -> None:
    """Populate the natural-language discovery box without auto-submitting."""
    st.session_state["discovery_prompt_text"] = text_val
    st.session_state[widget_key] = text_val


def _render_discovery_result_cards(
    matches: list,
    sym: str,
    key_prefix: str,
    monthly_budget: float | None = None,
    usage_caption: str = "",
) -> None:
    """Render beginner-friendly AI recommendation cards with honest cost, strengths, and specs."""
    if not matches:
        render_html(empty_state_html("Nothing matched — yet."))
        st.warning(
            "No models matched all of your criteria. Try raising the monthly budget slightly, "
            "lowering the minimum reading memory, or removing extra feature filters."
        )
        return

    if usage_caption:
        st.caption(usage_caption)

    for idx, m in enumerate(matches):
        in_cost = float(m.get("Input / 1M") or 0.0)
        out_cost = float(m.get("Output / 1M") or 0.0)
        est_monthly = float(m.get("Estimated Monthly Cost") or 0.0)
        suit = float(m.get("Suitability Score") or 0.0)
        suit_pct = min(100, max(0, int(round(suit * 100))))
        m_ctx = format_context(m.get("Context"))
        badge_lbl = m.get("badge") or ("Best Overall Match" if idx == 0 else "")
        is_best = idx == 0 or badge_lbl == "Best Overall Match"
        best_cls = "best-card" if is_best else ""
        badge_html = (
            f'<span class="nexus-badge badge-lime">{html.escape(badge_lbl)}</span>'
            if badge_lbl else ""
        )

        if m.get("Is Free"):
            cost_disp = "Free"
            cost_suffix = ""
        elif m.get("Has Free Tier") and monthly_budget == 0:
            cost_disp = "Free Tier"
            cost_suffix = f' <span style="font-size: 0.72rem; color: #94A3B8; font-family: var(--font-sans); font-weight: normal;">({sym}{est_monthly:,.2f}/mo after limit)</span>'
        else:
            cost_disp = f"{sym}{est_monthly:,.2f}"
            cost_suffix = ' <span style="font-size: 0.72rem; color: var(--nx-faint); font-family: var(--font-sans); font-weight: normal;">/ mo est.</span>'

        budget_badge = ""
        if monthly_budget is not None:
            if m.get("fits_budget", True):
                budget_badge = '<span class="nexus-badge badge-neutral nexus-tip" data-tooltip="Estimated monthly cost stays within your chosen budget cap." style="color:var(--nx-green);border-color:rgba(26,127,55,0.25);">Within Budget</span>'
            else:
                budget_badge = '<span class="nexus-badge badge-low nexus-tip" data-tooltip="Estimated monthly cost exceeds your chosen budget cap at current usage.">Over Budget</span>'

        bench_txt = m.get("Top Benchmark") or "Not benchmarked yet"
        prov = m.get("Benchmark Provenance") or "Unavailable"
        if prov == "Official":
            prov_badge = '<span class="nexus-badge badge-lime nexus-tip" data-tooltip="Verified score from a live public evaluation leaderboard (Epoch AI, LMArena, or EvalPlus).">Official Benchmark</span>'
        elif prov == "Seeded Sample":
            prov_badge = '<span class="nexus-badge badge-neutral nexus-tip" data-tooltip="Baseline reference evaluation stored in the registry database.">Seeded Sample</span>'
        else:
            prov_badge = '<span class="nexus-badge badge-low nexus-tip" data-tooltip="No benchmark score recorded for this model yet.">Not benchmarked yet</span>'

        rating_val = m.get("Avg Rating")
        rating_str = f"★ {float(rating_val):.2f} / 5" if rating_val else "No user reviews yet"

        caps_list = m.get("Capabilities") or ["General Text"]
        cap_pills = "".join(
            f'<span class="nexus-badge badge-neutral" style="font-size: 0.72rem;">{html.escape(str(c))}</span>'
            for c in caps_list[:3]
        )
        match_reason = html.escape(
            str(m.get("Match Reason") or f"{suit_pct}% suitability match for your selected task.")
        )
        advantages = m.get("advantages") or []
        limitations = m.get("limitations") or []

        adv_html = (
            "<div style='font-size:0.80rem;color:var(--nx-ink-2);margin-top:6px;'><strong style='color:var(--nx-green);'>Strengths:</strong> "
            + " · ".join(html.escape(str(a)) for a in advantages[:3])
            + "</div>"
        ) if advantages else ""
        lim_html = (
            "<div style='font-size:0.80rem;color:var(--nx-amber);margin-top:4px;'><strong>Note:</strong> "
            + " · ".join(html.escape(str(l)) for l in limitations[:2])
            + "</div>"
        ) if limitations else ""

        card_html = f"""
        <div class="nexus-match-card {best_cls}">
            <div class="nexus-match-header">
                <div>
                    <div class="nexus-match-title" style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;">{logo_img(str(m['Provider']), 24)}<span>{html.escape(str(m['Model']))}</span> {badge_html} {budget_badge}</div>
                    <div style="font-size: 0.84rem; color: var(--nx-muted); margin-top: 3px;">
                        {html.escape(str(m['Provider']))} · <span class="nexus-term" data-tooltip="Context Window: how much text the AI can read at once (128k ≈ 96,000 words).">Reading Memory</span>: <strong>{m_ctx} tokens</strong> · <span class="nexus-term" data-tooltip="Average community user rating out of 5 stars.">Rating</span>: <strong>{rating_str}</strong>
                    </div>
                </div>
                <div style="text-align: right;">
                    <div class="nexus-match-cost nexus-tip" data-tooltip="Estimated monthly bill based on your expected daily requests and token length.">{cost_disp}{cost_suffix}</div>
                    <div style="font-size: 0.72rem; color: var(--nx-faint); font-family: var(--font-mono);">
                        <span class="nexus-term" data-tooltip="1M tokens is roughly 750,000 words. Input = what you send; Output = AI reply.">{sym}{in_cost:.3f} in / {sym}{out_cost:.3f} out per 1M</span>
                    </div>
                </div>
            </div>
            <div style="font-size: 0.86rem; color: var(--nx-ink); background: rgba(0, 113, 227, 0.08); border-left: 3px solid var(--nx-accent); padding: 8px 12px; border-radius: 6px; margin-bottom: 10px;">
                <strong>Why it fits you:</strong> {match_reason}
                {lim_html}
            </div>
            <div style="margin-bottom: 10px;">
                <div style="display: flex; justify-content: space-between; font-size: 0.78rem; color: var(--nx-muted); margin-bottom: 4px;">
                    <span class="nexus-term" data-tooltip="How well this model fits your task, budget, reading memory, and required features.">Task Suitability Match</span>
                    <span style="color: var(--nx-ink); font-weight: 600;">{suit_pct}% ({suit:.2f} / 1.00)</span>
                </div>
                <div class="nexus-bar-track">
                    <div class="nexus-bar-fill" style="width: {suit_pct}%;"></div>
                </div>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
                <div style="display: flex; gap: 6px; flex-wrap: wrap; align-items: center;">
                    {cap_pills}
                </div>
                <div style="display: flex; gap: 6px; align-items: center; font-size: 0.78rem; color: var(--nx-ink-2);">
                    <span><strong>Benchmark:</strong> {html.escape(str(bench_txt))}</span>
                    {prov_badge}
                </div>
            </div>
        </div>
        """
        render_html(card_html)

        act1, act2, act3 = st.columns([1.3, 1.4, 3.8])
        with act1:
            in_cmp = m["version_id"] in st.session_state.compare_list
            cmp_lbl = "✓ Added to Compare" if in_cmp else "Compare Model"
            if st.button(cmp_lbl, key=f"{key_prefix}_cmp_btn_{m['version_id']}_{idx}", help="Queue this model to compare side-by-side with up to 4 models.", use_container_width=True):
                if not in_cmp:
                    st.session_state.compare_list = ([m["version_id"]] + st.session_state.compare_list)[:4]
                    st.toast(f"Added {m['Model']} to Compare.")
                    st.rerun()
                else:
                    st.switch_page(nav_pages["compare"])
        with act2:
            if st.button("View Details →", key=f"{key_prefix}_prof_btn_{m['version_id']}_{idx}", help="Open full specs, practical cost examples, reviews, and benchmarks for this model.", use_container_width=True):
                st.session_state.selected_models = m["version_id"]
                st.switch_page(nav_pages["profile"])
        with act3:
            with st.expander("Why This Model? & Technical Specs", expanded=False):
                sp1, sp2, sp3 = st.columns(3)
                sp1.metric("Match Score", f"{suit_pct}%")
                sp2.metric("Input / 1M Tokens", f"{sym}{in_cost:.4f}" if in_cost > 0 else "Free")
                sp3.metric("Output / 1M Tokens", f"{sym}{out_cost:.4f}" if out_cost > 0 else "Free")
                if advantages:
                    st.write("**Strengths:** " + " · ".join(str(a) for a in advantages))
                st.write(f"**Reading Memory:** {m_ctx} tokens · **Reported Incidents:** {int(m.get('incident_count') or 0)}")
                if limitations:
                    st.write("**Things to keep in mind:** " + "; ".join(str(l) for l in limitations))


def _render_intelligent_discovery(key_prefix: str, max_results: int = 5, compact: bool = False, show_heading: bool = True) -> None:
    """Shared Natural-Language AI Model Discovery section used by Home and Find a Model."""
    nl_widget_key = f"{key_prefix}_nl_input"
    if nl_widget_key not in st.session_state:
        st.session_state[nl_widget_key] = st.session_state.get("discovery_prompt_text", "")

    if show_heading:
        st.markdown("### What do you need an AI model for?")
    st.caption(
        "Describe your goal in plain English — mention your task, budget, daily usage, or needs like coding, PDF reading, or images. "
        "We translate your description into transparent filters and match models strictly against our live registry."
    )

    for row_start in range(0, len(_EXAMPLE_DISCOVERY_PROMPTS), 3):
        ex_cols = st.columns(3)
        for offset, ex_col in enumerate(ex_cols):
            i = row_start + offset
            if i >= len(_EXAMPLE_DISCOVERY_PROMPTS):
                continue
            short_lbl, full_prompt = _EXAMPLE_DISCOVERY_PROMPTS[i]
            with ex_col:
                st.button(
                    short_lbl,
                    key=f"{key_prefix}_ex_prompt_{i}",
                    on_click=_set_discovery_example,
                    args=(nl_widget_key, full_prompt),
                    use_container_width=True,
                    help=full_prompt,
                )

    prompt_val = st.text_area(
        "Describe what you need in plain English:",
        key=nl_widget_key,
        height=88 if compact else 104,
        placeholder="Example: I need an AI for Python coding, summarizing 50-page PDFs, and answering 200 messages/day for under $15/month.",
        label_visibility="collapsed",
    )
    # Keep the shared prompt draft in sync without letting an empty widget on one
    # page wipe a prompt the user typed on the other page.
    if prompt_val:
        st.session_state["discovery_prompt_text"] = prompt_val

    b_col1, b_col2, _ = st.columns([1.6, 1.3, 3.1])
    with b_col1:
        find_clicked = st.button(
            "Find My Models",
            key=f"{key_prefix}_find_models_btn",
            type="primary",
            help="Translate your plain-English description into editable filters and find matching AI models.",
            use_container_width=True,
        )
    with b_col2:
        if st.button(
            "Clear",
            key=f"{key_prefix}_clear_nl_btn",
            help="Clear your prompt and reset the current recommendations.",
            use_container_width=True,
        ):
            st.session_state["discovery_prompt_text"] = ""
            st.session_state[nl_widget_key] = ""
            st.session_state.pop("discovery_params", None)
            st.session_state.pop("discovery_meta", None)
            st.session_state.pop("discovery_results", None)
            st.rerun()

    if find_clicked:
        cleaned = (prompt_val or "").strip()
        if len(cleaned) < 3:
            st.warning("Please write a short sentence (at least 3 characters) or click one of the example buttons above.")
        else:
            with st.spinner("Understanding your needs and checking matching AI models..."):
                req = interpret_natural_language(cleaned, active_currency=st.session_state.currency)
            st.session_state["discovery_params"] = {
                "intended_task": req.intended_task,
                "monthly_budget": req.monthly_budget,
                "budget_currency": req.budget_currency,
                "max_price_per_1m": req.max_price_per_1m,
                "daily_requests": int(req.expected_daily_requests),
                "avg_input_tokens": int(req.avg_input_tokens),
                "avg_output_tokens": int(req.avg_output_tokens),
                "min_context_tokens": int(req.min_context_tokens),
                "required_capabilities": list(req.required_capabilities),
                "reasoning_required": bool(req.reasoning_required),
                "priority": req.priority,
                "search_keywords": list(getattr(req, "search_keywords", []) or []),
                "suggested_model_names": list(getattr(req, "suggested_model_names", []) or []),
            }
            st.session_state["discovery_meta"] = {
                "interpreter_source": req.interpreter_source,
                "status_message": req.status_message,
                "budget_assumed": req.budget_assumed,
                "usage_assumed": req.usage_assumed,
                "unsupported_note": getattr(req, "unsupported_note", "") or "",
                "notes": req.notes,
            }
            st.session_state.pop("discovery_last_sig", None)

    d_params = st.session_state.get("discovery_params")
    d_meta = st.session_state.get("discovery_meta")
    if not d_params:
        return

    curr_info = CURRENCIES.get(st.session_state.currency, CURRENCIES["USD ($)"])
    sym = curr_info["symbol"]

    # Review & Edit Interpreted Requirements
    src_badge = (
        '<span class="nexus-badge badge-lime">AI Prompt Interpreter (Gemini)</span>'
        if (d_meta or {}).get("interpreter_source") == "gemini"
        else '<span class="nexus-badge badge-neutral">Instant Smart Parser</span>'
    )
    render_html(
        f'<div style="display:flex;align-items:center;gap:10px;margin:10px 0 6px 0;">'
        f'<span style="font-size:1.0rem;font-weight:700;color:var(--nx-ink);">Interpreted Requirements (Editable)</span>'
        f'{src_badge}{_uc_chip_html(d_params.get("intended_task"))}</div>'
    )
    if d_meta and d_meta.get("status_message"):
        st.caption(d_meta["status_message"])

    if d_meta and d_meta.get("unsupported_note"):
        st.warning(d_meta["unsupported_note"])

    assumed_notes = []
    if d_meta and d_meta.get("budget_assumed"):
        assumed_notes.append("Monthly budget: No hard cap assumed (showing best overall matches unless you enter a monthly cap below).")
    if d_meta and d_meta.get("usage_assumed"):
        assumed_notes.append(
            f"Monthly usage estimate: Assumed {d_params['daily_requests']} req/day "
            f"(~{d_params['avg_input_tokens']:,} in / {d_params['avg_output_tokens']:,} out tokens per request) because volume wasn't specified."
        )
    if assumed_notes:
        st.info(" **Transparent Assumptions:** " + " ".join(assumed_notes))

    with st.expander("Review & Edit Interpreted Requirements", expanded=not compact):
        ed1, ed2, ed3 = st.columns(3)
        with ed1:
            sel_task_edit = st.selectbox(
                "Main Goal",
                VALID_USE_CASES,
                index=VALID_USE_CASES.index(d_params["intended_task"]) if d_params["intended_task"] in VALID_USE_CASES else 0,
                format_func=lambda x: USE_CASE_LABELS.get(x, x.title()),
                help="Primary task you want the AI model to perform best on.",
                key=f"{key_prefix}_ed_task",
            )
            sel_prio_edit = st.selectbox(
                "Priority",
                VALID_PRIORITIES,
                index=VALID_PRIORITIES.index(d_params["priority"]) if d_params["priority"] in VALID_PRIORITIES else 1,
                format_func=lambda x: _PRIORITY_LABELS.get(x, x.replace("_", " ").title()),
                help="Choose whether to favor lowest monthly cost, balanced value, highest quality, or long document memory.",
                key=f"{key_prefix}_ed_prio",
            )
        with ed2:
            no_budget_cap = st.checkbox(
                "No fixed monthly budget limit",
                value=(d_params.get("monthly_budget") is None),
                help="Uncheck to enforce a strict monthly spend ceiling in your chosen currency.",
                key=f"{key_prefix}_ed_nobudget",
            )
            budget_edit_val = None
            if not no_budget_cap:
                default_b = float(d_params.get("monthly_budget") if d_params.get("monthly_budget") is not None else 20.0)
                budget_edit_val = st.number_input(
                    f"Monthly Budget Cap ({curr_info['code']} {sym})",
                    min_value=0.0,
                    max_value=100000.0,
                    value=min(max(float(default_b), 0.0), 100000.0),
                    step=1.0,
                    help="Maximum estimated monthly spend you want to stay within.",
                    key=f"{key_prefix}_ed_budget",
                )
            ctx_choices = [0, 32000, 128000, 200000, 1000000]
            cur_ctx = int(d_params.get("min_context_tokens") or 0)
            if cur_ctx not in ctx_choices:
                ctx_choices.append(cur_ctx)
                ctx_choices.sort()
            ctx_edit = st.selectbox(
                "Minimum Reading Memory",
                ctx_choices,
                index=ctx_choices.index(cur_ctx),
                format_func=lambda x: "Any size" if x == 0 else f"{format_context(x)} tokens",
                help="Context Window: how much text the AI can read in one conversation (128k ≈ 96,000 words).",
                key=f"{key_prefix}_ed_ctx",
            )
        with ed3:
            daily_req_edit = st.number_input(
                "Daily Requests",
                min_value=1,
                max_value=5000000,
                value=int(d_params.get("daily_requests") or 100),
                step=25,
                help="Expected messages or API calls per day (used to estimate monthly spend over 30 days).",
                key=f"{key_prefix}_ed_daily",
            )
            tok_c1, tok_c2 = st.columns(2)
            with tok_c1:
                avg_in_edit = st.number_input(
                    "Avg Input Tokens",
                    min_value=10,
                    max_value=200000,
                    value=int(d_params.get("avg_input_tokens") or 1500),
                    step=100,
                    help="Average text you send per request (~750 words per 1,000 tokens).",
                    key=f"{key_prefix}_ed_in_tok",
                )
            with tok_c2:
                avg_out_edit = st.number_input(
                    "Avg Output Tokens",
                    min_value=10,
                    max_value=50000,
                    value=int(d_params.get("avg_output_tokens") or 500),
                    step=50,
                    help="Average reply length generated per request.",
                    key=f"{key_prefix}_ed_out_tok",
                )
            caps_edit = st.multiselect(
                "Required Features",
                VALID_CAPABILITIES,
                default=[c for c in (d_params.get("required_capabilities") or []) if c in VALID_CAPABILITIES],
                help="Require extra abilities like Tool Calling, Vision (image reading), Image Gen, or Free Only.",
                key=f"{key_prefix}_ed_caps",
            )
            reason_edit = st.checkbox(
                "Require Dedicated Step-by-Step Reasoning",
                value=bool(d_params.get("reasoning_required")),
                help="Filter for models built specifically for multi-step math, logic, and complex problem solving.",
                key=f"{key_prefix}_ed_reason",
            )

        if st.button("Apply Edited Filters", key=f"{key_prefix}_apply_ed_btn", type="primary", help="Re-run model matching using your updated requirements above."):
            st.session_state["discovery_params"] = {
                "intended_task": sel_task_edit,
                "monthly_budget": budget_edit_val,
                "budget_currency": st.session_state.currency,
                "max_price_per_1m": None if no_budget_cap else d_params.get("max_price_per_1m"),
                "daily_requests": int(daily_req_edit),
                "avg_input_tokens": int(avg_in_edit),
                "avg_output_tokens": int(avg_out_edit),
                "min_context_tokens": int(ctx_edit),
                "required_capabilities": list(caps_edit),
                "reasoning_required": bool(reason_edit),
                "priority": sel_prio_edit,
                "search_keywords": list(d_params.get("search_keywords") or []),
                "suggested_model_names": list(d_params.get("suggested_model_names") or []),
            }
            st.session_state.pop("discovery_last_sig", None)
            st.rerun()

    # Re-query live registry whenever parameters, currency, or limit change
    d_params = st.session_state["discovery_params"]
    cur_sig = (
        d_params["intended_task"],
        d_params.get("monthly_budget"),
        d_params.get("max_price_per_1m"),
        int(d_params.get("min_context_tokens") or 0),
        tuple(sorted(d_params.get("required_capabilities") or [])),
        bool(d_params.get("reasoning_required")),
        d_params.get("priority", "balanced"),
        int(d_params.get("daily_requests") or 100),
        int(d_params.get("avg_input_tokens") or 1500),
        int(d_params.get("avg_output_tokens") or 500),
        tuple(d_params.get("search_keywords") or []),
        tuple(d_params.get("suggested_model_names") or []),
        st.session_state.currency,
        int(max_results),
    )
    if st.session_state.get("discovery_last_sig") != cur_sig or "discovery_results" not in st.session_state:
        _disc_kwargs = dict(
            intended_task=d_params["intended_task"],
            budget_currency=st.session_state.currency,
            monthly_budget=d_params.get("monthly_budget"),
            max_price_per_1m=d_params.get("max_price_per_1m"),
            min_context_tokens=int(d_params.get("min_context_tokens") or 0),
            required_capabilities=d_params.get("required_capabilities") or [],
            reasoning_required=bool(d_params.get("reasoning_required")),
            priority=d_params.get("priority", "balanced"),
            daily_requests=int(d_params.get("daily_requests") or 100),
            avg_input_tokens=int(d_params.get("avg_input_tokens") or 1500),
            avg_output_tokens=int(d_params.get("avg_output_tokens") or 500),
            limit=max_results,
        )
        _disc_params = inspect.signature(data.discover_models).parameters
        if "search_keywords" in _disc_params:
            _disc_kwargs["search_keywords"] = d_params.get("search_keywords") or []
        if "suggested_model_names" in _disc_params:
            _disc_kwargs["suggested_model_names"] = d_params.get("suggested_model_names") or []
        res_payload = data.discover_models(**_disc_kwargs)
        st.session_state["discovery_results"] = res_payload
        st.session_state["discovery_last_sig"] = cur_sig

    res_payload = st.session_state.get("discovery_results") or {}
    matches = res_payload.get("results") or []
    not_in_db = res_payload.get("not_in_db_models") or []
    if not_in_db:
        st.info(
            "AI also suggested model(s) outside our 209-model registry ("
            + ", ".join(str(x) for x in not_in_db)
            + ") — showing the closest verified models from our database below."
        )
    task_label = USE_CASE_LABELS.get(d_params["intended_task"], d_params["intended_task"].title())

    st.markdown(f"#### Top Recommended AI Models for {task_label} ({len(matches)} shown)")
    usage_cap = (
        f"Estimated monthly bill assumes {res_payload.get('daily_requests', 100):,} requests/day "
        f"(~{res_payload.get('avg_input_tokens', 1500):,} input + {res_payload.get('avg_output_tokens', 500):,} output tokens/request = "
        f"{res_payload.get('est_input_m', 0):.2f}M in / {res_payload.get('est_output_m', 0):.2f}M out per month)."
    )
    _render_discovery_result_cards(
        matches,
        sym=curr_info["symbol"],
        key_prefix=f"{key_prefix}_nl",
        monthly_budget=d_params.get("monthly_budget"),
        usage_caption=usage_cap,
    )
    if matches:
        _render_export_bar(matches, "nexus_ai_discovery_matches", f"{key_prefix}_nl_export")


# Visual goal picker (Find a Model): one illustrated card per use case.
_GOAL_PROMPTS = {
    "Software Engineering & Coding": "I need an AI for coding: writing, explaining and fixing code",
    "Creative Writing & Scriptwriting": "I need an AI for writing emails, blog posts, scripts and creative content",
    "Academic Research & Literature Review": "I need an AI for research: reading long papers and PDFs and summarizing them accurately",
    "Financial Data Extraction & Analysis": "I need an AI for math and data analysis: extracting numbers from documents and working with spreadsheets",
    "Customer Support Agent": "I want an AI chatbot for customer support answering short customer questions",
    "Image Generation & Visual Creation": "I need an AI that can generate images and visuals",
    "Autonomous Task Execution": "We need a model with tool calling and reasoning for multi-step workflow automation",
}


def _uc_chip_html(db_name) -> str:
    """Small tinted chip with the use case's illustration (shown next to the interpreted goal)."""
    art = USE_CASE_ART.get(db_name or "")
    if not art:
        return ""
    stem, tint, label = art
    return f'<span class="nx-uc-chip nx-uc-{tint}">{illustration_img(stem, 22, "nx-uc-chip-img")}{html.escape(label)}</span>'


def _pick_goal(db_name: str, key_prefix: str = "matcher") -> None:
    """Goal card callback: fills the existing controls (manual task select, plain-English box, editable goal)."""
    st.session_state["goal_pick"] = db_name
    friendly = USE_CASE_LABELS.get(db_name, db_name)
    try:
        _, _, uc_opts = data.get_filter_options()
    except Exception:
        uc_opts = []
    if db_name in uc_opts:
        st.session_state["matcher_friendly_task_sel"] = friendly
    prompt = _GOAL_PROMPTS.get(db_name)
    if prompt:
        _set_discovery_example(f"{key_prefix}_nl_input", prompt)
    if st.session_state.get("discovery_params"):
        st.session_state["discovery_params"]["intended_task"] = db_name
        st.session_state.pop(f"{key_prefix}_ed_task", None)
        st.session_state.pop("discovery_last_sig", None)


def _render_goal_picker(key_prefix: str = "matcher") -> None:
    """Seven illustrated goal cards; each is a real st.button stretched over its card."""
    selected = st.session_state.get("goal_pick")
    if not selected and st.session_state.get("matcher_finder_mode") == "Configure Filters Manually":
        cur = st.session_state.get("matcher_friendly_task_sel")
        selected = next((k for k, v in USE_CASE_LABELS.items() if v == cur), None)
    render_html('<div class="nx-goal-head">Pick a goal</div>')
    items = [(k, USE_CASE_ART[k]) for k in VALID_USE_CASES if k in USE_CASE_ART]
    cols = st.columns(len(items), gap="small")
    for i, (col, (db_name, (stem, tint, label))) in enumerate(zip(cols, items)):
        with col, st.container(key=f"nxgoal_{key_prefix}_{i}"):
            sel_cls = " is-selected" if db_name == selected else ""
            render_html(
                f'<div class="nx-goal nx-uc-{tint}{sel_cls}">'
                f'<div class="nx-goal-art">{illustration_img(stem, 150)}</div>'
                f'<div class="nx-goal-label">{html.escape(label)}</div></div>'
            )
            st.button(
                label,
                key=f"{key_prefix}_goal_btn_{i}",
                on_click=_pick_goal,
                args=(db_name, key_prefix),
                use_container_width=True,
            )


def page_matcher():
    render_header(
        "matcher",
        "Find a Model",
        "Describe what you need in plain English — or use manual filters — to get transparent AI model matches with monthly cost estimates.",
        help_title="Quick Tip for Beginners",
        help_desc="1M tokens is roughly 750,000 words, and Reading Memory (Context Window) is how much text the AI can read at once. All matches come directly from live pricing and evaluation data."
    )

    # Comparison Tray Shortcut Banner if >= 2 models queued
    if len(st.session_state.compare_list) >= 2:
        c_msg, c_btn = st.columns([4, 1.5])
        with c_msg:
            st.info(f"You have **{len(st.session_state.compare_list)}** models ready in your side-by-side comparison list.")
        with c_btn:
            if st.button("Compare Selected →", key="matcher_goto_compare_btn", use_container_width=True):
                st.switch_page(nav_pages["compare"])

    _render_goal_picker("matcher")

    finder_mode = st.radio(
        "How would you like to find a model?",
        ["Describe in Plain English (Recommended)", "Configure Filters Manually"],
        horizontal=True,
        key="matcher_finder_mode",
    )

    if finder_mode == "Describe in Plain English (Recommended)":
        _render_intelligent_discovery(key_prefix="matcher", max_results=5, compact=False)
        return

    _, _, uc_options = data.get_filter_options()
    uc_lookup = {label: db_name for label, db_name in _FRIENDLY_USE_CASES if db_name in uc_options}
    for db_name in uc_options:
        if db_name not in uc_lookup.values():
            uc_lookup[db_name] = db_name
    friendly_choices = list(uc_lookup.keys())

    r1, r2, r3 = st.columns([2.4, 2.0, 2.0])
    with r1:
        friendly_task = st.selectbox(
            "1. What do you want to use AI for?",
            friendly_choices,
            help="Select your main goal so we rank models rated best for that task.",
            key="matcher_friendly_task_sel",
        )
        task_needed = uc_lookup[friendly_task]
    with r2:
        max_b_slider = float(round(20.0 * curr_info["rate"], 1))
        def_b_slider = float(round(5.0 * curr_info["rate"], 1))
        step_b = 0.5 if curr_info["rate"] <= 2.0 else round(0.5 * curr_info["rate"], 1)
        budget_cap = st.slider(
            f"2. Max Price ({curr_info['symbol']} per 1M tokens)",
            0.0, max_b_slider, def_b_slider, step_b,
            help=f"Approximate budget ceiling per 1M tokens (~750,000 words) in {st.session_state.currency}.",
            key=f"matcher_budget_slider_{curr_info['code']}"
        )
    with r3:
        ctx_labels = {
            0: "No preference (Any size)",
            32000: "Standard · 32k (~24k words)",
            128000: "Long Documents · 128k (~96k words)",
            200000: "Large Files · 200k (~150k words)",
            1000000: "Books / Full Codebases · 1M+",
        }
        context_req = st.selectbox(
            "3. Minimum Reading Memory (Optional)",
            list(ctx_labels.keys()),
            index=0,
            format_func=lambda x: ctx_labels.get(x, f"{format_context(x)} Tokens"),
            help="Optional: Choose how much text you expect to paste into a single conversation.",
            key="matcher_context_sel"
        )

    e1, e2, e3 = st.columns([2.4, 2.0, 1.6])
    with e1:
        extra_reqs = st.multiselect(
            "4. Additional Requirements (Optional)",
            ["Tool Calling", "Reasoning", "Vision", "Image Gen", "Free Only"],
            default=[],
            placeholder="No extra requirements",
            help="Filter for tool usage, step-by-step reasoning, reading images, generating images, or free models only.",
            key="matcher_extra_reqs",
        )
    with e2:
        usage_presets = {
            "Light (Personal · ~2M in / 0.5M out per mo)": (2.0, 0.5),
            "Moderate (Daily Work · ~5M in / 1.5M out per mo)": (5.0, 1.5),
            "Heavy (Team / App · ~20M in / 6M out per mo)": (20.0, 6.0),
        }
        sel_usage = st.selectbox(
            "Estimated Monthly Usage",
            list(usage_presets.keys()),
            index=1,
            help="Used to calculate your realistic estimated monthly bill for each recommended model.",
            key="matcher_usage_sel",
        )
        est_in_m, est_out_m = usage_presets[sel_usage]
    with e3:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        run_match = st.button("Find My AI Model", key="matcher_run_btn", type="primary", use_container_width=True)

    _cur_query_sig = (
        task_needed,
        float(budget_cap),
        int(context_req),
        tuple(sorted(extra_reqs)),
        sel_usage,
        st.session_state.currency,
    )
    if run_match or st.session_state.matcher_results is None or st.session_state.get("_matcher_last_sig") != _cur_query_sig:
        _rec_params = inspect.signature(data.get_recommendations).parameters
        if "required_capabilities" in _rec_params:
            _recs = data.get_recommendations(
                use_case=task_needed,
                budget_cap=budget_cap,
                min_context=context_req,
                currency=st.session_state.currency,
                required_capabilities=extra_reqs,
                est_input_m=est_in_m,
                est_output_m=est_out_m,
            )
        else:
            _recs = data.get_recommendations(
                use_case=task_needed,
                budget_cap=budget_cap,
                min_context=context_req,
                currency=st.session_state.currency,
            )
            for _r in _recs:
                _in_c = float(_r.get("Input / 1M") or 0.0)
                _out_c = float(_r.get("Output / 1M") or 0.0)
                _r.setdefault("Estimated Monthly Cost", round((est_in_m * _in_c) + (est_out_m * _out_c), 2))
                _r.setdefault("Is Free", bool(_in_c == 0 and _out_c == 0))
        st.session_state.matcher_results = _recs
        st.session_state.matcher_currency = st.session_state.currency
        st.session_state["_matcher_last_sig"] = _cur_query_sig

    matches = st.session_state.matcher_results or []
    sym = curr_info["symbol"]

    if matches:
        st.markdown(f"#### Recommended Models for {friendly_task} ({len(matches)} found)")
        _render_discovery_result_cards(matches, sym=sym, key_prefix="match_manual")
        _render_export_bar(matches, "nexus_recommended_models", "matcher_export")
    else:
        render_html(empty_state_html("Nothing matched — yet."))
        st.warning("No models matched all of your criteria. Try raising the maximum budget slightly, setting reading memory to Any, or removing extra feature filters.")


# ==============================================================================
# WORKSPACE 6: DEVELOPER REVIEWS & AUDIT
# ==============================================================================
def page_reviews():
    render_header(
        "reviews",
        "Community Reviews & Reported Issues",
        "Read real feedback from users, check known problems, or share your own experience.",
        help_title="Reviews & Issues Guide",
        help_desc="Check if an AI model has frequent errors or outages, read user ratings, or submit your own review."
    )

    tab_ledger, tab_revs, tab_submit = st.tabs(["Incident Ledger", "Community Reviews", "Submit Audit / Report"])

    with tab_ledger:
        # Filter controls for incident ledger (Status removed per spec)
        if1, if2 = st.columns([2, 3])
        with if1:
            sel_sev = st.selectbox("Severity Filter:", ["All", "High", "Medium", "Low"], key="inc_filter_sev")
        with if2:
            sel_mod = st.text_input("Filter by Model Name:", placeholder="e.g. Gemini, Claude, Llama...", key="inc_filter_mod")

        filter_dict = {
            "severity": "" if sel_sev == "All" else sel_sev.lower(),
            "model": sel_mod.strip()
        }
        all_incidents = data.get_incidents(filter_dict)
        if all_incidents:
            inc_rows_html = ""
            for inc in all_incidents:
                sev = str(inc.get("Severity", "medium")).lower()
                if sev in ("high", "critical"):
                    sev_badge = '<span class="nexus-badge badge-high">HIGH</span>'
                elif sev == "medium":
                    sev_badge = '<span class="nexus-badge badge-med">MEDIUM</span>'
                else:
                    sev_badge = '<span class="nexus-badge badge-low">LOW</span>'

                mode = str(inc.get("Failure Mode", "Unknown")).title()
                time_str = str(inc.get("Time", ""))[:19]
                desc_str = str(inc.get("Description", ""))
                model_str = str(inc.get("Model", ""))

                inc_rows_html += f"""
                <tr>
                    <td style="width: 100px;">{sev_badge}</td>
                    <td style="font-weight: 600; color: var(--nx-ink); width: 180px;">{model_str}</td>
                    <td style="width: 140px;"><span class="nexus-badge badge-neutral">{mode}</span></td>
                    <td style="color: var(--nx-ink-2); line-height: 1.4;">{desc_str}</td>
                    <td class="num" style="width: 160px; font-size: 0.78rem; color: var(--nx-muted);">{time_str}</td>
                </tr>
                """

            render_html(f"""
            <div class="nexus-table-container">
                <table class="nexus-table">
                    <thead>
                        <tr>
                            <th style="width: 92px;">Severity</th>
                            <th style="width: 150px;">Model</th>
                            <th style="width: 120px;">Failure Mode</th>
                            <th>Incident Description</th>
                        </tr>
                    </thead>
                    <tbody>
                        {inc_rows_html}
                    </tbody>
                </table>
            </div>
            """)
            _render_export_bar(all_incidents, "nexus_incidents_ledger", "rev_inc_export")
        else:
            st.info("Zero active production incidents matching criteria.")

    with tab_revs:
        all_reviews = data.get_reviews()
        if all_reviews:
            rev_rows_html = ""
            for rev in all_reviews:
                score = int(rev.get("Rating", 5))
                stars_str = "★" * score + "☆" * (5 - score)
                rev_rows_html += f"""
                <tr>
                    <td style="font-weight: 600; color: var(--nx-ink); width: 170px;">{rev.get('Model', '')}</td>
                    <td style="color: var(--nx-accent); font-weight: 700; width: 110px;">{stars_str}</td>
                    <td style="width: 150px; color: var(--nx-muted); font-size: 0.82rem;">{rev.get('Reviewer', '')}</td>
                    <td style="font-weight: 500; color: var(--nx-ink); width: 220px;">{rev.get('Title', '')}</td>
                    <td style="color: var(--nx-ink-2); line-height: 1.4;">{rev.get('Observations', '')}</td>
                    <td class="num" style="width: 110px; font-size: 0.78rem; color: var(--nx-muted);">{str(rev.get('Date', ''))[:10]}</td>
                </tr>
                """
            render_html(f"""
            <div class="nexus-table-container">
                <table class="nexus-table">
                    <thead>
                        <tr>
                            <th style="width: 150px;">Model</th>
                            <th style="width: 100px;">Rating</th>
                            <th style="width: 130px;">Reviewer</th>
                            <th>Review</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rev_rows_html}
                    </tbody>
                </table>
            </div>
            """)
            _render_export_bar(all_reviews, "nexus_community_reviews", "rev_all_export")
        else:
            st.info("No reviews logged yet.")

    with tab_submit:
        if not is_logged_in():
            render_guest_gate("submit a review or report an incident", "global_rev_inc")
        else:
            models_list = data.get_model_selection_list()
            m_dict = {m["version_name"]: m["version_id"] for m in models_list}
            _f_nonce = st.session_state.form_reset_nonce
            s1, s2 = st.columns(2)
            with s1:
                st.markdown("#### Submit Developer Review")
                with st.form(f"global_review_form_{_f_nonce}", clear_on_submit=False):
                    target_m = st.selectbox("Target Model:", list(m_dict.keys()), key=f"global_sub_rev_m_{_f_nonce}")
                    rev_user = st.text_input("Reviewer Name:", value=st.session_state.auth_user)
                    rev_score = st.slider("Rating (1-5):", 1, 5, 5)
                    rev_head = st.text_input("Title:", placeholder="e.g. Robust throughput and low latency")
                    rev_det = st.text_area("Details:")
                    pub_btn = st.form_submit_button("Publish Review", type="primary")
                    if pub_btn:
                        if rev_head.strip() and rev_det.strip():
                            data.submit_review(m_dict[target_m], rev_user, rev_score, rev_head.strip(), rev_det.strip())
                            _push_flash("Review submitted and sent to Admin Portal for approval!", icon="✅")
                            st.session_state.form_reset_nonce += 1
                            st.rerun()
                        else:
                            st.warning("Please provide title and details.")
            with s2:
                st.markdown("#### Report Production Incident")
                with st.form(f"global_incident_form_{_f_nonce}", clear_on_submit=False):
                    err_m = st.selectbox("Affected Model:", list(m_dict.keys()), key=f"global_bug_m_{_f_nonce}")
                    err_tp = st.selectbox("Failure Mode:", ["hallucination", "refusal", "timeout", "formatting", "incorrect"])
                    err_sv = st.selectbox("Severity Level:", ["low", "medium", "high", "critical"])
                    err_dsc = st.text_area("Incident Summary:", placeholder="Describe the failure...")
                    log_btn = st.form_submit_button("Log Incident", type="primary")
                    if log_btn:
                        if err_dsc.strip():
                            data.log_incident(m_dict[err_m], st.session_state.auth_user, err_tp, err_sv, err_dsc.strip())
                            _push_flash("Incident report logged successfully!", icon="✅")
                            st.session_state.form_reset_nonce += 1
                            st.rerun()
                        else:
                            st.warning("Please provide description.")


# ==============================================================================
# WORKSPACE 7: ENTERPRISE ANALYTICS & REPORTS
# ==============================================================================
def page_analytics():
    render_header(
        "analytics",
        "Charts & Market Reports",
        "Visual charts comparing AI prices, companies, memory sizes, and community ratings.",
        help_title="Reports Guide",
        help_desc="Pick a report below to view charts, filter by AI company, and export tables as CSV or JSON."
    )

    curr_info = data.get_currency_info(st.session_state.currency)
    sym = curr_info["symbol"]

    # --------------------------------------------------------------------------
    # REPORT BUILDER BAR
    # --------------------------------------------------------------------------
    st.markdown("#### Enterprise Report Builder")
    provider_opts, _, _ = data.get_filter_options()
    report_list = list(data.ANALYTICS_REPORTS.keys())

    rb1, rb2, rb3 = st.columns([3, 2, 1.8])
    with rb1:
        sel_report = st.selectbox(
            "Select Analytical Report Suite:",
            report_list,
            index=0,
            help="Choose from 10 enterprise intelligence dimensions.",
            key="analytics_report_sel"
        )
    with rb2:
        an_labs = st.multiselect(
            "Filter Labs / Vendors:",
            provider_opts,
            default=[],
            placeholder="All AI Labs",
            help="Filter analytical cohort by foundation provider.",
            key="analytics_labs_filter"
        )
    with rb3:
        an_group = st.selectbox(
            "Group Dimension:",
            ["Lab", "Country", "Capability", "Price Tier"],
            index=0,
            key="analytics_group_by_sel"
        )

    an_suite_id = 1
    an_price_axis = "Input"
    if sel_report == "Cost vs Performance":
        an_suites = data.get_benchmark_suites() or []
        if an_suites:
            an_c1, an_c2 = st.columns([2.5, 1.5])
            with an_c1:
                an_suite_map = {s["name"]: int(s["benchmark_id"]) for s in an_suites}
                pref_s = "SWE-bench Verified" if "SWE-bench Verified" in an_suite_map else list(an_suite_map.keys())[0]
                sel_an_suite = st.selectbox(
                    "Benchmark Suite for Cost vs Performance:",
                    list(an_suite_map.keys()),
                    index=list(an_suite_map.keys()).index(pref_s),
                    key="analytics_cost_perf_suite_sel",
                    help="Plots only models that have a real recorded score on this single comparable benchmark suite.",
                )
                an_suite_id = an_suite_map[sel_an_suite]
            with an_c2:
                an_price_axis = st.radio(
                    "Price Axis:",
                    ["Input", "Output"],
                    horizontal=True,
                    key="analytics_cost_perf_axis",
                    help="Compare benchmark performance against either Input or Output token pricing.",
                )

    # Presets Row (Save / Load Report Presets in session_state)
    ps_c1, ps_c2, ps_c3, ps_c4 = st.columns([2, 1.2, 1.2, 2.5])
    with ps_c1:
        preset_name = st.text_input("Preset Name:", value=f"{sel_report} Filter", key="analytics_preset_name_input", label_visibility="collapsed")
    with ps_c2:
        if st.button("Save Preset", key="analytics_save_preset_btn", use_container_width=True):
            st.session_state.saved_analytics_presets[preset_name] = {
                "report": sel_report,
                "labs": an_labs,
                "group": an_group
            }
            st.toast(f"Saved preset '{preset_name}'.")
    with ps_c3:
        if st.session_state.saved_analytics_presets:
            p_choices = list(st.session_state.saved_analytics_presets.keys())
            st.selectbox("Load Preset:", p_choices, key="analytics_load_preset_sel", label_visibility="collapsed")

            def _apply_analytics_preset():
                pname = st.session_state.get("analytics_load_preset_sel")
                p_cfg = st.session_state.saved_analytics_presets.get(pname)
                if p_cfg:
                    st.session_state.analytics_report_sel = p_cfg["report"]
                    st.session_state.analytics_labs_filter = p_cfg["labs"]
                    st.session_state.analytics_group_by_sel = p_cfg["group"]

            st.button(
                "Apply",
                key="analytics_apply_preset_btn",
                on_click=_apply_analytics_preset,
                use_container_width=True,
            )

    st.write("")

    # --------------------------------------------------------------------------
    # DATA LAYER INVOCATION (get_analytics)
    # --------------------------------------------------------------------------
    rep_rows, rep_kpis, rep_meta = data.get_analytics(
        report_type=sel_report,
        filters={"labs": an_labs, "group_by": an_group, "suite_id": an_suite_id},
        currency=st.session_state.currency
    )

    # --------------------------------------------------------------------------
    # KPI CARDS ROW (Insight Cards)
    # --------------------------------------------------------------------------
    if rep_kpis:
        k_cols = st.columns(len(rep_kpis))
        for idx, k in enumerate(rep_kpis):
            with k_cols[idx]:
                pos_cls = "nexus-card-pos-first" if idx == 0 else ("nexus-card-pos-last" if idx == len(rep_kpis) - 1 else "nexus-card-pos-mid")
                render_html(f"""
                <div class="nexus-insight-card nexus-accent-{idx % 6} {pos_cls}">
                    <div class="nexus-insight-label-row">
                        <span class="nexus-insight-label">{k['label']}</span>
                        <span class="nexus-card-info-badge">ⓘ</span>
                    </div>
                    <div class="nexus-insight-val">{k['val']}</div>
                    <div class="nexus-insight-desc">{k['desc']}</div>
                    <div class="nexus-card-tooltip">
                        <div class="nexus-tooltip-hdr">TELEMETRY INSIGHT</div>
                        <div class="nexus-tooltip-title">{k['label']}: <span style="color:var(--nx-accent);">{k['val']}</span></div>
                        <div class="nexus-tooltip-body">{k['desc']}. Calculated live across all active models matching the selected cohort criteria.</div>
                    </div>
                </div>
                """)
        st.write("")

    # --------------------------------------------------------------------------
    # PRIMARY VISUALIZATION (Altair Chart matching palette)
    # --------------------------------------------------------------------------
    if rep_rows:
        df_chart = pd.DataFrame(rep_rows)
        st.markdown(f"##### {sel_report} Visualization")
        rep_desc = data.ANALYTICS_REPORTS.get(sel_report, "")
        if sel_report == "Cost vs Performance":
            st.caption(f"{rep_desc} — Only models with verified scores on this benchmark suite are plotted (missing models are omitted rather than estimated).")
        elif sel_report == "Historical Pricing Trends":
            st.caption(f"{rep_desc} — Shows models with 2+ recorded snapshots in pricing history.")
        elif sel_report == "Context Window Distribution":
            st.caption(f"{rep_desc} — Context Window (Reading Memory) is how much text an AI can read at once (128k tokens ≈ 200 pages).")
        elif rep_desc:
            st.caption(rep_desc)

        if rep_meta.get("type") == "scatter":
            x_field = rep_meta.get("x")
            if sel_report == "Cost vs Performance" and an_price_axis == "Output":
                sym_an = curr_info["symbol"]
                cand_out = f"Output ({sym_an}/1M)"
                if cand_out in df_chart.columns:
                    x_field = cand_out
            y_field = rep_meta.get("y")
            color_field = rep_meta.get("color", "Lab")
            unique_labs = sorted(df_chart[color_field].unique().tolist())
            col_scale = alt.Scale(domain=unique_labs, range=CHART_PALETTE[:len(unique_labs)])

            sc_chart = alt.Chart(df_chart).mark_circle(size=85, opacity=0.85).encode(
                x=alt.X(f"{x_field}:Q", title=x_field),
                y=alt.Y(f"{y_field}:Q", title=y_field, scale=alt.Scale(zero=False)),
                color=alt.Color(f"{color_field}:N", scale=col_scale, legend=alt.Legend(title=None, orient="top")),
                tooltip=[alt.Tooltip(c) for c in df_chart.columns]
            ).properties(height=380)
            st.altair_chart(apply_altair_dark_theme(sc_chart), use_container_width=True)

        elif rep_meta.get("type") == "bar":
            x_field = rep_meta.get("x")
            y_field = rep_meta.get("y")
            b_chart = alt.Chart(df_chart.head(20)).mark_bar(cornerRadiusTopRight=3, cornerRadiusBottomRight=3).encode(
                y=alt.Y(f"{y_field}:N", sort="-x", title=None, axis=alt.Axis(labelFontSize=12)),
                x=alt.X(f"{x_field}:Q", title=rep_meta.get("title", x_field)),
                color=alt.Color(f"{y_field}:N", scale=alt.Scale(range=CHART_PALETTE), legend=None),
                tooltip=[alt.Tooltip(c) for c in df_chart.columns]
            ).properties(height=max(280, min(500, len(df_chart[:20]) * 24)))
            st.altair_chart(apply_altair_dark_theme(b_chart), use_container_width=True)

            # ---- MODEL DRILLDOWN: show which models are in each group/tier ----
            _REPORTS_WITH_GROUPS = {
                "Context Window Distribution": ("Context Tier", "context_length"),
                "Lab Market Share": ("Lab", "provider_name"),
                "Price Tier Breakdown": ("Price Tier", "input_price_per_1m_tokens"),
                "Capability Coverage": ("Capability", None),
                "Rating Distribution": ("Rating Band", "avg_rating"),
            }
            if sel_report in _REPORTS_WITH_GROUPS:
                group_col = _REPORTS_WITH_GROUPS[sel_report][0]
                # Get list of group labels from chart rows
                group_labels = [r.get(group_col) or r.get(y_field, "") for r in rep_rows if r.get(group_col) or r.get(y_field)]
                group_labels = [g for g in group_labels if g]

                with st.expander(f"🔍 See which models are in each {group_col.lower()}", expanded=False):
                    if group_labels:
                        tier_models_map = data.get_analytics_tier_models(
                            sel_report,
                            labs=an_labs,
                            currency=st.session_state.currency,
                        )

                        for grp in group_labels:
                            tier_models = tier_models_map.get(grp, [])
                            if not tier_models:
                                continue

                            cnt = len(tier_models)
                            st.markdown(f"**{grp}** — {cnt} model{'s' if cnt != 1 else ''}")
                            pill_html = " ".join([
                                f'<span style="display:inline-block;background:var(--nx-line);border:1px solid var(--nx-line);border-radius:4px;padding:3px 9px;margin:2px 3px 2px 0;font-size:0.76rem;color:var(--nx-ink-2);font-family:var(--font-mono);">'
                                f'{m["version_name"]}'
                                f'<span style="color:var(--nx-faint);margin-left:5px;">{m["provider_name"]}</span>'
                                f'</span>'
                                for m in tier_models[:20]
                            ])
                            if cnt > 20:
                                pill_html += f'<span style="color:var(--nx-faint);font-size:0.74rem;margin-left:4px;">+{cnt-20} more</span>'
                            render_html(f'<div style="margin-bottom:14px;line-height:2.0;">{pill_html}</div>')

        # --------------------------------------------------------------------------
        # VIEW DATA (Optional Expander per rule 1: Tables only where necessary)
        # --------------------------------------------------------------------------
        with st.expander(f"View Raw Data Table ({len(rep_rows)} records)", expanded=False):
            _render_styled_data_table(df_chart, sym=sym, max_rows=150)

        # --------------------------------------------------------------------------
        # EXPORT & SUMMARY BAR
        # --------------------------------------------------------------------------
        st.write("")
        ex1, ex2, ex3 = st.columns([2, 2, 3])
        if is_logged_in():
            with ex1:
                csv_data = df_chart.to_csv(index=False).encode('utf-8')
                st.download_button(
                    label="Export CSV",
                    data=csv_data,
                    file_name=f"nexus_{sel_report.lower().replace(' ', '_')}.csv",
                    mime="text/csv",
                    key="analytics_csv_dl_btn",
                    use_container_width=True
                )
            with ex2:
                json_str = df_chart.to_json(orient="records", indent=2)
                st.download_button(
                    label="Export JSON",
                    data=json_str,
                    file_name=f"nexus_{sel_report.lower().replace(' ', '_')}.json",
                    mime="application/json",
                    key="analytics_json_dl_btn",
                    use_container_width=True
                )
        else:
            with ex1:
                if st.button("Sign In to Export CSV", key="analytics_csv_gate_btn", use_container_width=True):
                    st.switch_page(nav_pages["account"])
            with ex2:
                if st.button("Sign In to Export JSON", key="analytics_json_gate_btn", use_container_width=True):
                    st.switch_page(nav_pages["account"])
        with ex3:
            show_summary = st.checkbox("Generate Executive Summary Text", key="analytics_show_summary_chk")

        if show_summary:
            summary_lines = [f"NEXUS AI Enterprise Intelligence Report: {sel_report}"]
            summary_lines.append(f"Currency: {st.session_state.currency} | Filtered Labs: {', '.join(an_labs) if an_labs else 'All'}")
            summary_lines.append("Key Telemetry Highlights:")
            for k in rep_kpis:
                summary_lines.append(f"- {k['label']}: {k['val']} ({k['desc']})")
            summary_lines.append(f"Cohort Size: {len(rep_rows)} records evaluated.")
            summary_text = "\n".join(summary_lines)
            st.code(summary_text, language="markdown")
    else:
        st.info("No telemetry records found for the selected criteria.")


# ==============================================================================
# PRE-APP ONBOARDING & MANDATORY SIGN-UP / SIGN-IN GATE (NO GUEST MODE)
# ==============================================================================
def _hero_html(
    sub_html: str,
    title_html: str = 'Find your <span class="nx-grad">AI.</span>',
    show_eyebrow: bool = True,
) -> str:
    """Hero with the floating clay illustration beside the headline."""
    eyebrow = (
        f'<div class="nx-hero-eyebrow nx-brand-eyebrow">{brand_mark(20)}<b>NEXUS AI</b><span class="nx-eyebrow-dot">·</span>{html.escape(BRAND_TAGLINE)}</div>'
        if show_eyebrow
        else f'<div class="nx-hero-eyebrow nx-brand-eyebrow">{html.escape(BRAND_TAGLINE)}</div>'
    )
    return f"""
    <div class="nx-hero nx-hero-art">
        <div class="nx-hero-text">
            {eyebrow}
            <div class="nx-hero-title">{title_html}</div>
            <p class="nx-hero-sub">{sub_html}</p>
        </div>
        <div class="nx-hero-visual">{illustration_img("hero", 330, "nx-hero-img")}</div>
    </div>
    """


@st.cache_data(ttl=120, show_spinner=False)
def _cached_provider_strip_info(currency: str) -> dict:
    """Per-provider model count + cheapest model, cached for 2 minutes."""
    info = {}
    try:
        catalog = data.get_models(currency=currency)
    except Exception:
        catalog = []
    sym = CURRENCIES.get(currency, CURRENCIES["USD ($)"])["symbol"]
    for m in catalog:
        prov = m.get("provider_name") or ""
        if not prov:
            continue
        entry = info.setdefault(prov, {"count": 0, "_best": None})
        entry["count"] += 1
        try:
            cost = float(m.get("Input / 1M") or 0.0) + float(m.get("Output / 1M") or 0.0)
        except (TypeError, ValueError):
            continue
        if entry["_best"] is None or cost < entry["_best"][0]:
            entry["_best"] = (cost, m)
    for prov, entry in info.items():
        best = entry.pop("_best")
        if best:
            cost, m = best
            entry["cheapest"] = str(m.get("Model") or "").strip()
            if m.get("is_free") or cost == 0:
                entry["price"] = "Free"
            else:
                entry["price"] = f"{sym}{float(m.get('Input / 1M') or 0):,.2f} / 1M in"
    if not info:
        for m in data.get_model_selection_list():
            e = info.setdefault(m["provider_name"], {"count": 0})
            e["count"] += 1
    return info


def _provider_strip_info() -> dict:
    """Per-provider model count + cheapest model, from the cached catalogue."""
    return _cached_provider_strip_info(st.session_state.currency)


POPULAR_MATCHUPS = [
    ("GPT-5", "Claude Opus 4.6", "Flagship vs flagship"),
    ("Gemini 2.5 Pro", "GPT-5", "Long documents & research"),
    ("DeepSeek V3.2", "Llama 4 Maverick", "Open-weights value"),
    ("Claude Haiku 4.5", "Gemini 2.5 Flash", "Fast & affordable"),
    ("Grok 4.5", "Claude Opus 4.5", "Reasoning heavyweights"),
    ("Mistral Large 3 2512", "Qwen3 235B A22B Instruct 2507", "Europe vs China"),
]


def _render_popular_matchups(all_models, key_prefix: str, interactive: bool = True) -> None:
    """Grid of popular head-to-head cards with both providers' logos."""
    by_name = {m["version_name"]: m for m in all_models}
    pairs = [(by_name[a], by_name[b], sub) for a, b, sub in POPULAR_MATCHUPS if a in by_name and b in by_name]
    if not pairs:
        return
    render_html("""
    <div class="nx-section">
        <div class="nx-section-title">Popular matchups.</div>
        <p class="nx-section-sub">The comparisons people run most. One click to see them side by side.</p>
    </div>
    """)
    for row_start in range(0, len(pairs), 3):
        with st.container(key=f"nxeq_mu_{key_prefix}_{row_start}"):
            cols = st.columns(3)
        for col, (ma, mb, sub) in zip(cols, pairs[row_start:row_start + 3]):
            with col, st.container(key=f"nxmu_{key_prefix}_{ma['version_id']}_{mb['version_id']}"):
                render_html(f"""
                <div class="nx-matchup nx-eq-card">
                    <div class="nx-matchup-logos">{logo_img(ma['provider_name'], 30)}<span class="nx-vs">vs</span>{logo_img(mb['provider_name'], 30)}</div>
                    <div class="nx-matchup-title">{html.escape(ma['version_name'])} <span style="color:var(--nx-faint);font-weight:500;">vs</span> {html.escape(mb['version_name'])}</div>
                    <div class="nx-matchup-sub">{html.escape(sub)}</div>
                </div>
                """)
                if interactive and st.button("Compare", key=f"{key_prefix}_matchup_{ma['version_id']}_{mb['version_id']}", use_container_width=True):
                    st.session_state.compare_list = [ma["version_id"], mb["version_id"]]
                    st.session_state.pop("cmp_multiselect", None)
                    st.switch_page(nav_pages["compare"])


def _render_brand_footer() -> None:
    """Slim brand footer for Home and Welcome."""
    render_html(f"""
    <div class="nx-footer">
        <div class="nx-footer-brand">{brand_mark(22)}<b>NEXUS AI</b><span class="nx-footer-tag">{html.escape(BRAND_TAGLINE)}</span></div>
        <div class="nx-footer-note">A Database Systems project</div>
    </div>
    """)


def _welcome_stash_prompt() -> None:
    """Keep the signed-out visitor's plain-English request so Home pre-fills it after sign-in."""
    st.session_state["discovery_prompt_text"] = st.session_state.get("welcome_nl_input", "")


_AUTH_MODES = ["Sign up", "Sign in"]


def _keep_auth_mode() -> None:
    """Segmented controls can be deselected; fall back to Sign up so a form is always shown."""
    val = st.session_state.get("welcome_auth_mode")
    if val in _AUTH_MODES:
        st.session_state["_auth_mode_last"] = val
    else:
        st.session_state["welcome_auth_mode"] = st.session_state.get("_auth_mode_last", _AUTH_MODES[0])


@st.dialog("Account")
def _open_welcome_auth_dialog() -> None:
    """Modal Sign Up / Sign In dialog opened from the Welcome page CTAs."""
    if st.session_state.get("welcome_auth_mode") not in _AUTH_MODES:
        st.session_state["welcome_auth_mode"] = _AUTH_MODES[0]
    mode = st.session_state["welcome_auth_mode"]
    heading, subtitle = (
        ("Join NEXUS AI", "Free account for the Model Finder, Compare, Cost Calculator and exports.")
        if mode == _AUTH_MODES[0]
        else ("Welcome back", "Sign in to pick up where you left off.")
    )
    render_html(f"""
    <div class="nx-auth-head">
        <div class="nx-auth-logo">{brand_mark(44)}</div>
        <div class="nx-auth-title">{heading}</div>
        <div class="nx-auth-sub">{subtitle}</div>
    </div>
    """)
    st.segmented_control(
        "Account",
        _AUTH_MODES,
        key="welcome_auth_mode",
        on_change=_keep_auth_mode,
        label_visibility="collapsed",
    )

    if mode == _AUTH_MODES[0]:
        st.session_state.pop("welcome_forgot_pw", None)
        with st.form("welcome_signup_form", border=False):
            s_user = st.text_input("Username", placeholder="3-50 chars (letters, numbers, _ or -)")
            s_email = st.text_input("Email (recommended for password recovery)", placeholder="you@example.com")
            s_pass = st.text_input("Password (min 6 characters)", type="password")
            s_pass2 = st.text_input("Confirm password", type="password")
            s_btn = st.form_submit_button("Create Account", type="primary", use_container_width=True)
            if s_btn:
                if s_pass != s_pass2:
                    st.error("Passwords do not match.")
                else:
                    ok, msg, user_info = auth.register_user(s_user, s_pass, s_email)
                    if ok and user_info:
                        _set_auth_session(user_info)
                        _push_flash(f"Welcome to NEXUS AI, @{user_info['username']}!", icon="🎉")
                        st.rerun()
                    else:
                        st.error(msg)
    elif st.session_state.get("welcome_forgot_pw"):
        if st.button("← Back to Sign in", key="welcome_back_to_signin", use_container_width=True):
            st.session_state.pop("welcome_forgot_pw", None)
            st.session_state.pop("reset_step_username", None)
            st.session_state.pop("reset_demo_code", None)
            st.rerun(scope="fragment")

        if not st.session_state.get("reset_step_username"):
            st.caption("Enter your username and registered email to receive a 6-digit verification code in your inbox.")
            with st.form("welcome_forgot_req_form", border=False):
                f_user = st.text_input("Username", placeholder="Enter your username")
                f_email = st.text_input("Registered Email", placeholder="you@example.com")
                f_btn = st.form_submit_button("Send Verification Code", type="primary", use_container_width=True)
                if f_btn:
                    ok, msg = auth.request_password_reset(f_user, f_email)
                    if ok:
                        st.session_state["reset_step_username"] = f_user.strip()
                        st.session_state["reset_req_msg"] = msg
                        st.rerun(scope="fragment")
                    else:
                        st.error(msg)
        else:
            req_msg = st.session_state.get("reset_req_msg", "A 6-digit verification code was sent to your registered email.")
            st.success(req_msg)

            with st.form("welcome_forgot_confirm_form", border=False):
                c_code = st.text_input("6-Digit Verification Code", placeholder="123456", max_chars=6)
                c_pass = st.text_input("New Password (min 6 characters)", type="password")
                c_pass2 = st.text_input("Confirm New Password", type="password")
                c_btn = st.form_submit_button("Reset Password", type="primary", use_container_width=True)
                if c_btn:
                    if c_pass != c_pass2:
                        st.error("New passwords do not match.")
                    else:
                        ok, msg = auth.complete_password_reset(
                            st.session_state["reset_step_username"], c_code, c_pass
                        )
                        if ok:
                            st.session_state.pop("welcome_forgot_pw", None)
                            st.session_state.pop("reset_step_username", None)
                            st.session_state.pop("reset_req_msg", None)
                            st.session_state["reset_done_msg"] = msg
                            st.rerun(scope="fragment")
                        else:
                            st.error(msg)
    else:
        done_msg = st.session_state.pop("reset_done_msg", None)
        if done_msg:
            st.success(done_msg)
        with st.form("welcome_login_form", border=False):
            l_user = st.text_input("Username", placeholder="Enter your username (case-sensitive)")
            l_pass = st.text_input("Password", type="password", placeholder="Enter your password (case-sensitive)")
            st.caption("Both username and password are case-sensitive.")
            l_btn = st.form_submit_button("Sign In", type="primary", use_container_width=True)
            if l_btn:
                ok, msg, user_info = auth.authenticate_user(l_user, l_pass)
                if ok and user_info:
                    _set_auth_session(user_info)
                    _push_flash(f"Welcome back, @{user_info['username']}!", icon="✅")
                    st.rerun()
                else:
                    st.error(msg)
        if st.button("Forgot password?", key="welcome_forgot_pw_btn", use_container_width=True):
            st.session_state["welcome_forgot_pw"] = True
            st.rerun(scope="fragment")
        render_html('<div class="nx-auth-hint">Admins use the same sign-in.</div>')


def page_welcome():
    """Clear product landing & modal Sign Up / Sign In gate (auth form stays hidden until clicked)."""
    brand_col, theme_col = st.columns([3, 2], vertical_alignment="center")
    with brand_col:
        render_html(f'<div class="nx-brandbar">{brand_wordmark(26)}</div>')
    with theme_col:
        render_theme_control("welcome")
    kpi = data.get_kpis(st.session_state.currency)
    render_html(_hero_html(
        "Tell us what you want to accomplish, and NEXUS AI will help you discover suitable AI models, compare their capabilities, and understand their estimated costs.",
        title_html='Find the Right <span class="nx-grad">AI Model</span> for Your Needs.',
        show_eyebrow=False,
    ))
    _, cta_col, _ = st.columns([1.3, 2.4, 1.3])
    with cta_col:
        b1, b2 = st.columns([1.4, 1.0], gap="small")
        with b1:
            if st.button("Sign Up to Get Started", type="primary", use_container_width=True, key="welcome_cta_signup"):
                st.session_state["welcome_auth_mode"] = _AUTH_MODES[0]
                _open_welcome_auth_dialog()
        with b2:
            if st.button("Sign In", use_container_width=True, key="welcome_cta_signin"):
                st.session_state["welcome_auth_mode"] = _AUTH_MODES[1]
                _open_welcome_auth_dialog()
        render_html(
            '<p style="text-align:center;font-size:0.9rem;color:var(--nx-muted);margin:6px 0 0 0;">'
            "Create your account to tell us what you need and discover the right AI model for your requirements and budget."
            "</p>"
        )
    render_html(f"""
    <div class="nx-statline">
        <b>{kpi['total_models']}</b> models · <b>{kpi['total_providers']}</b> AI companies · <b>166</b> currencies ·
        up to <b>{kpi['max_context_str']}</b> tokens of reading memory
    </div>
    """)
    _all_models = data.get_model_selection_list()
    _providers = sorted({m["provider_name"] for m in _all_models})
    render_html(logo_strip(_providers, info=_provider_strip_info()))
    st.markdown("<div class='nx-spacer-lg'></div>", unsafe_allow_html=True)

    render_html("""
    <div class="nx-section-title" style="margin-bottom: 18px;">Everything you need to choose.</div>
    <div class="nexus-onboard-grid" style="margin-top: 0;">
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">Find a model by goal</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Pick what you need — Coding, Writing, Research, Math, Support, or Images — and see matched models with clear reasons.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">Compare side-by-side</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Put 2 to 4 AI tools next to each other to compare monthly spend, reading memory, and quality ratings.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">Estimate monthly cost</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Enter your expected daily requests to preview realistic monthly bills and spot free models before spending anything.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">Transparent reviews &amp; data</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Read community ratings, inspect known outages, and clearly see Official benchmarks vs. Seeded baseline samples.
            </div>
        </div>
    </div>

    <div class="nexus-steps-strip">
        <span style="font-weight: 600; color: var(--nx-ink);">How it works</span>
        <span class="nexus-step-pill">1. Create an account</span>
        <span style="color: var(--nx-faint);">→</span>
        <span class="nexus-step-pill">2. Tell us your task &amp; budget</span>
        <span style="color: var(--nx-faint);">→</span>
        <span class="nexus-step-pill">3. Compare &amp; choose</span>
    </div>
    """)

    render_html("""
    <div class="nx-section-title" style="margin-top: 40px; margin-bottom: 10px;">About NEXUS AI.</div>
    <p style="font-size: 1.02rem; color: var(--nx-muted); max-width: 780px; line-height: 1.55; margin-bottom: 22px;">
        Choosing an AI model shouldn't mean jumping between dozens of provider pricing pages, confusing token tables,
        and scattered benchmark claims. NEXUS AI brings verified specifications, real-world pricing in 166 currencies,
        and honest community feedback together in one place.
    </p>
    <div class="nexus-onboard-grid" style="margin-top: 0;">
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">What is NEXUS AI?</span>
            </div>
            <div class="nexus-onboard-card-desc">
                An all-in-one AI Model Registry &amp; Cost Estimator covering 209+ models across major labs with
                plain-English discovery, side-by-side comparisons, and live currency conversion.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">Why we built it</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Most teams overpay or pick the wrong model because pricing, context limits, and benchmarks are scattered.
                We built NEXUS AI to make model selection transparent, fast, and grounded in real data.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">Our impact</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Students, developers, researchers, and businesses can spot free or budget-friendly models, avoid hidden
                token costs, and make confident decisions in seconds instead of hours.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">How to use it</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Create a free account above, describe your task and budget in plain English, compare your top matches
                side-by-side, and preview realistic monthly bills before spending anything.
            </div>
        </div>
    </div>
    """)
    _render_brand_footer()


# ==============================================================================
# WORKSPACE 0: HOME (CALM LANDING & GUIDED DISCOVERY HUB)
# ==============================================================================
def _render_home_quick_access() -> None:
    """Three calm next-step shortcuts after discovery."""
    items = [
        ("Explore Models", "Browse all models by price, provider, and reading memory.", "directory", "view_list"),
        ("Compare Models", "Put 2 to 4 models side-by-side on cost and quality.", "compare", "compare_arrows"),
        ("Cost Calculator", "Turn daily messages into a clear monthly estimate.", "calculator", "calculate"),
    ]
    cols = st.columns(3)
    for col, (title, desc, page_key, icon) in zip(cols, items):
        with col:
            render_html(f"""
            <div class="nexus-quick-card" style="min-height: 92px;">
                <div class="nexus-quick-card-title">{title}</div>
                <div class="nexus-quick-card-desc">{desc}</div>
            </div>
            """)
            if st.button(
                f"Open {title}",
                key=f"home_quick_{page_key}",
                icon=f":material/{icon}:",
                use_container_width=True,
            ):
                st.switch_page(nav_pages[page_key])


def _render_home_stats(kpi: dict) -> None:
    """Platform overview using only live database values."""
    cards = [
        ("AI Models", f"{kpi['total_models']}", "Models you can browse, compare, and evaluate."),
        ("Providers", f"{kpi['total_providers']}", "AI companies tracked in the registry."),
        ("Benchmark Scores", f"{int(kpi.get('total_benchmarks') or 0):,}", "Verified results across standardized suites."),
        ("Avg Input Price", kpi["avg_input_price_str"], f"Typical cost per 1M input tokens in {st.session_state.currency}."),
    ]
    cols = st.columns(4)
    for idx, (col, (label, val, tip)) in enumerate(zip(cols, cards)):
        with col:
            render_html(f"""
            <div class="nexus-kpi-card nexus-accent-{idx % 6}">
                <div class="nexus-kpi-label-row">
                    <span class="nexus-kpi-label">{label}</span>
                    <span class="nexus-card-info-badge">ⓘ</span>
                </div>
                <div class="nexus-kpi-val">{val}</div>
                <div class="nexus-card-tooltip">
                    <div class="nexus-tooltip-hdr">LIVE REGISTRY VALUE</div>
                    <div class="nexus-tooltip-title">{label}: <span style="color:#38BDF8;">{val}</span></div>
                    <div class="nexus-tooltip-body">{tip}</div>
                </div>
            </div>
            """)


def _render_provider_strip() -> None:
    """Official provider branding driven by the real provider table."""
    providers, _, _ = data.get_filter_options()
    if not providers:
        st.caption("Provider data is not available right now.")
        return
    chips = "".join(
        f'<span class="nexus-provider-chip">{provider_logo_html(p, 18)}'
        f"<span>{html.escape(str(p))}</span></span>"
        for p in providers
    )
    render_html(f'<div class="nexus-provider-strip">{chips}</div>')


def _as_int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _render_home_activity() -> None:
    """Recently viewed models and the current comparison list (real session data only)."""
    selection = data.get_model_selection_list()
    by_id = {_as_int(m.get("version_id")): m for m in selection}
    recent_raw = data.get_recent_views(st.session_state.session_id)
    seen, recent_ids = set(), []
    for item in recent_raw:
        vid = _as_int(item.get("version_id") if isinstance(item, dict) else item)
        if vid and vid not in seen:
            seen.add(vid)
            recent_ids.append(vid)
    compare_ids = [_as_int(v) for v in (st.session_state.compare_list or []) if _as_int(v) in by_id]

    left, right = st.columns(2)
    with left:
        st.markdown("**Recently viewed**")
        if recent_ids:
            for vid in recent_ids[:4]:
                item = by_id.get(vid, {})
                name = str(item.get("version_name") or "Model")
                provider = str(item.get("provider_name") or "AI provider")
                rc1, rc2 = st.columns([3.2, 1.8])
                with rc1:
                    render_html(f"""
                    <div class="nexus-activity-card">
                        {provider_logo_html(provider, 22)}
                        <div style="min-width: 0;">
                            <div class="nexus-activity-name">{html.escape(name)}</div>
                            <div class="nexus-activity-meta">{html.escape(provider)}</div>
                        </div>
                    </div>
                    """)
                with rc2:
                    if st.button("Open", key=f"home_recent_open_{vid}", use_container_width=True):
                        st.session_state.selected_models = vid
                        st.switch_page(nav_pages["profile"])
        else:
            render_html(
                '<div class="nexus-empty-state">No models viewed yet in this session. '
                "Open any model to start your recent history.</div>"
            )

    with right:
        st.markdown("**In your comparison list**")
        if compare_ids:
            for vid in compare_ids[:4]:
                item = by_id.get(vid, {})
                name = str(item.get("version_name") or "Model")
                provider = str(item.get("provider_name") or "AI provider")
                rc1, rc2 = st.columns([3.2, 1.8])
                with rc1:
                    render_html(f"""
                    <div class="nexus-activity-card">
                        {provider_logo_html(provider, 22)}
                        <div style="min-width: 0;">
                            <div class="nexus-activity-name">{html.escape(name)}</div>
                            <div class="nexus-activity-meta">{html.escape(provider)}</div>
                        </div>
                    </div>
                    """)
                with rc2:
                    if st.button("Compare", key=f"home_cmp_open_{vid}", use_container_width=True):
                        st.switch_page(nav_pages["compare"])
        else:
            render_html(
                '<div class="nexus-empty-state">Your comparison list is empty. '
                "Add models from Explore or a model profile to compare them here.</div>"
            )


def page_home():
    """Apple-style Home: hero + plain-English search, provider logos, popular matchups, guided paths."""
    render_header("home", "", "", show_currency=True)

    kpi = data.get_kpis(st.session_state.currency)
    render_html(_hero_html(
        "Say what you need in plain English. We match it to the right model, price it, and tell you why.",
        show_eyebrow=False,
    ))

    # Embedded Intelligent Discovery Box right on Home (presets + plain-English search)
    _render_intelligent_discovery(key_prefix="home", max_results=4, compact=True, show_heading=False)

    # Compact stats line (replaces the old 4-card stat wall)
    render_html(f"""
    <div class="nx-statline">
        <b>{kpi['total_models']}</b> models · <b>{kpi['total_providers']}</b> AI companies ·
        avg <b>{kpi['avg_input_price_str']}</b> per 1M input tokens · up to <b>{kpi['max_context_str']}</b> tokens of reading memory
    </div>
    """)

    cta1, cta2, cta3 = st.columns(3)
    with cta1:
        if st.button("Open Full Finder", key="home_find_model_cta", type="primary", help="Open the dedicated Find a Model workspace with both plain-English and manual filters.", use_container_width=True):
            st.switch_page(nav_pages["matcher"])
    with cta2:
        if st.button("Explore All Models", key="home_explore_models_cta", help="Browse, search, and sort all 209 AI models by price, company, or reading memory.", use_container_width=True):
            st.switch_page(nav_pages["directory"])
    with cta3:
        if st.button("Compare Models", key="home_compare_cta", help="Compare 2 to 4 AI models side-by-side on cost, capabilities, and benchmarks.", use_container_width=True):
            st.switch_page(nav_pages["compare"])

    # Provider logo strip
    all_models = data.get_model_selection_list()
    providers = []
    for m in all_models:
        if m["provider_name"] not in providers:
            providers.append(m["provider_name"])
    render_html(f"""
    <div class="nx-section" style="text-align:center;">
        <div class="nx-section-title">Every major lab. One place.</div>
        <p class="nx-section-sub">Prices, memory, benchmarks and reviews from {len(providers)} AI companies.</p>
        {logo_strip(sorted(providers), info=_provider_strip_info())}
    </div>
    """)

    # Guided paths (Three steps first)
    render_html("""
    <div class="nx-section">
        <div class="nx-section-title">Three steps to the right model.</div>
        <p class="nx-section-sub">Describe your goal, compare the shortlist, then check what it will cost.</p>
    </div>
    """)
    with st.container(key="nxeq_steps"):
        j1, j2, j3 = st.columns(3)
    with j1:
        render_html("""
        <div class="nexus-onboard-card nx-eq-card" style="min-height: 140px;">
            <div class="nexus-onboard-card-title" style="margin-bottom: 6px;">1. Describe or filter your goal</div>
            <div class="nexus-onboard-card-desc">
                Use plain English or manual controls for Coding, Writing, Research, Math, Support, or Images — with strengths, limits, and budget fit.
            </div>
        </div>
        """)
        if st.button("Step 1: Find a Model →", key="home_card_matcher_btn", use_container_width=True):
            st.switch_page(nav_pages["matcher"])
    with j2:
        render_html("""
        <div class="nexus-onboard-card nx-eq-card" style="min-height: 140px;">
            <div class="nexus-onboard-card-title" style="margin-bottom: 6px;">2. Compare side-by-side</div>
            <div class="nexus-onboard-card-desc">
                Put 2 to 4 AI models next to each other to check cost differences, reading memory, limitations, and benchmark scores.
            </div>
        </div>
        """)
        if st.button("Step 2: Open Compare →", key="home_card_compare_btn", use_container_width=True):
            st.switch_page(nav_pages["compare"])
    with j3:
        render_html("""
        <div class="nexus-onboard-card nx-eq-card" style="min-height: 140px;">
            <div class="nexus-onboard-card-title" style="margin-bottom: 6px;">3. Estimate your monthly cost</div>
            <div class="nexus-onboard-card-desc">
                Pick a preset (1,000 or 10,000 messages/mo) or enter custom usage to preview your per-request and monthly bill.
            </div>
        </div>
        """)
        if st.button("Step 3: Cost Calculator →", key="home_card_calc_btn", use_container_width=True):
            st.switch_page(nav_pages["calculator"])

    # Popular matchups second (one click opens Compare with both models selected)
    _render_popular_matchups(all_models, key_prefix="home")

    st.markdown("<div class='nx-spacer'></div>", unsafe_allow_html=True)
    st.write("")
    with st.expander("New to AI? A 30-second glossary", expanded=False):
        g1, g2 = st.columns(2)
        with g1:
            st.markdown(
                "**What are Input & Output Tokens?**\n"
                "Tokens are small pieces of words used to measure text. As a simple rule of thumb, "
                "**1,000 tokens is about 750 words**, and **1M tokens is roughly 750,000 words**. "
                "*Input* is what you send; *Output* is what the AI writes back."
            )
            st.markdown(
                "**What is a Context Window (Reading Memory)?**\n"
                "It is the maximum amount of text the AI can read and remember in one conversation. "
                "A **128k** window holds roughly a 200-page document."
            )
        with g2:
            st.markdown(
                "**What are Benchmark Scores (Official vs. Seeded Sample)?**\n"
                "Standardized tests for coding, math, and reasoning. **Official** scores come from verified "
                "public evaluation leaderboards (Epoch AI, LMArena, EvalPlus), while **Seeded Sample** scores are baseline reference checks."
            )
            st.markdown(
                "**What is API Pricing?**\n"
                "Instead of a fixed monthly subscription, API pricing charges only for the text you actually process per 1 million tokens."
            )
    _render_brand_footer()


# ==============================================================================
# WORKSPACE 8: ACCOUNT OVERVIEW & SIGN OUT
# ==============================================================================
def page_account():
    render_header(
        "account",
        "My Profile",
        "Your account overview, recent activity, and shortcuts to profile settings.",
        show_currency=False,
    )

    if not is_logged_in():
        page_welcome()
        return

    uname = st.session_state.auth_user
    uid = st.session_state.auth_user_id
    role_label = "Administrator" if is_admin() else "Member"
    role_badge = "ADMIN" if is_admin() else "MEMBER"
    created_at = auth.get_user_created_at(uid) if uid else ""
    member_since = f" · Member since {html.escape(created_at)}" if created_at else ""

    render_html(f"""
    <div class="nexus-profile-hero">
        <div class="nexus-avatar">{html.escape(_initials(uname))}</div>
        <div style="min-width: 0; flex: 1;">
            <div style="font-size: 1.5rem; font-weight: 750; color: #F1F5F9; letter-spacing: -0.02em;">
                @{html.escape(str(uname))}
            </div>
            <div style="font-size: 0.84rem; color: #A9B4C7; margin-top: 2px;">
                {role_label} · User ID {html.escape(str(uid or '—'))}{member_since}
            </div>
        </div>
        <span class="nexus-badge badge-lime" style="font-size: 0.70rem; padding: 4px 10px;">{role_badge}</span>
    </div>
    """)

    # Real account activity counts (no fabricated records)
    recent_raw = data.get_recent_views(st.session_state.session_id)
    seen, recent_ids = set(), []
    for item in recent_raw:
        vid = _as_int(item.get("version_id") if isinstance(item, dict) else item)
        if vid and vid not in seen:
            seen.add(vid)
            recent_ids.append(vid)

    selection = data.get_model_selection_list()
    by_id = {_as_int(m.get("version_id")): m for m in selection}
    compare_ids = [_as_int(v) for v in (st.session_state.compare_list or []) if _as_int(v) in by_id]

    try:
        my_reviews = auth.get_user_reviews(uname) or []
    except Exception:
        my_reviews = []
    try:
        my_incidents = auth.get_user_incidents(uname) or []
    except Exception:
        my_incidents = []

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Recently Viewed", len(recent_ids))
    m2.metric("In Compare List", len(compare_ids))
    m3.metric("Reviews Submitted", len(my_reviews))
    m4.metric("Incidents Reported", len(my_incidents))

    st.write("")
    act_col, side_col = st.columns([1.6, 1.0])

    with act_col:
        st.markdown("#### Recent Activity")
        if recent_ids:
            for vid in recent_ids[:5]:
                item = by_id.get(vid, {})
                name = str(item.get("version_name") or "Model")
                provider = str(item.get("provider_name") or "AI provider")
                rc1, rc2 = st.columns([3.2, 1.8])
                with rc1:
                    render_html(f"""
                    <div class="nexus-activity-card">
                        {provider_logo_html(provider, 22)}
                        <div style="min-width: 0;">
                            <div class="nexus-activity-name">{html.escape(name)}</div>
                            <div class="nexus-activity-meta">{html.escape(provider)}</div>
                        </div>
                    </div>
                    """)
                with rc2:
                    if st.button("Open", key=f"account_recent_{vid}", use_container_width=True):
                        st.session_state.selected_models = vid
                        st.switch_page(nav_pages["profile"])
        else:
            render_html(
                '<div class="nexus-empty-state">No recently viewed models yet. '
                "Open a model profile to start building your activity history.</div>"
            )

        if my_reviews:
            with st.expander(f"Reviews you submitted ({len(my_reviews)})", expanded=False):
                df_rev = pd.DataFrame(my_reviews)
                df_rev["is_approved"] = df_rev["is_approved"].apply(
                    lambda x: "Approved" if x else "Pending"
                )
                df_rev = df_rev.rename(columns={
                    "version_name": "Model", "rating": "Rating", "title": "Title",
                    "review_text": "Review", "is_approved": "Status", "created_at": "Date",
                })
                st.dataframe(
                    df_rev[["Model", "Rating", "Title", "Status", "Date"]],
                    use_container_width=True,
                    hide_index=True,
                )

    with side_col:
        st.markdown("#### Account")
        render_html(f"""
        <div class="nexus-activity-card" style="align-items: flex-start;">
            <div style="font-size: 0.82rem; color: #A9B4C7; line-height: 1.55;">
                <div><strong style="color:#F1F5F9;">Status:</strong> Signed in</div>
                <div><strong style="color:#F1F5F9;">Role:</strong> {role_label}</div>
                <div><strong style="color:#F1F5F9;">Session:</strong> {html.escape(str(st.session_state.session_id)[:22])}…</div>
            </div>
        </div>
        """)
        if st.button("Edit Profile & Settings", icon=":material/manage_accounts:", use_container_width=True):
            st.switch_page(nav_pages["settings"])
        if is_admin() and st.button("Open Admin Panel", icon=":material/admin_panel_settings:", use_container_width=True):
            st.switch_page(nav_pages["admin"])
        if st.button("Sign Out", icon=":material/logout:", type="primary", use_container_width=True):
            _clear_auth_session()
            st.rerun()

        st.markdown("#### Comparison List")
        if compare_ids:
            for vid in compare_ids[:4]:
                item = by_id.get(vid, {})
                render_html(f"""
                <div class="nexus-activity-card">
                    {provider_logo_html(str(item.get('provider_name') or 'AI provider'), 20)}
                    <div style="min-width: 0;">
                        <div class="nexus-activity-name">{html.escape(str(item.get('version_name') or 'Model'))}</div>
                        <div class="nexus-activity-meta">{html.escape(str(item.get('provider_name') or 'AI provider'))}</div>
                    </div>
                </div>
                """)
            if st.button("Open Comparison", icon=":material/compare_arrows:", use_container_width=True):
                st.switch_page(nav_pages["compare"])
        else:
            render_html(
                '<div class="nexus-empty-state">No models queued for comparison yet.</div>'
            )


# ==============================================================================
# HELP & DOCUMENTATION
# ==============================================================================
def _render_help_content():
    """Shared help content, used by the dedicated page and the Settings tab."""
    render_html("""
    <div class="nexus-onboard-grid" style="grid-template-columns: repeat(3, minmax(0, 1fr));">
        <div class="nexus-onboard-card nexus-accent-0">
            <div class="nexus-onboard-card-title">Discover a model</div>
            <div class="nexus-onboard-card-desc">Describe your task, budget, and usage in plain English on Home or Find a Model.</div>
        </div>
        <div class="nexus-onboard-card nexus-accent-1">
            <div class="nexus-onboard-card-title">Compare &amp; estimate</div>
            <div class="nexus-onboard-card-desc">Use Compare for side-by-side specs and Cost Calculator for monthly and yearly spend.</div>
        </div>
        <div class="nexus-onboard-card nexus-accent-4">
            <div class="nexus-onboard-card-title">Check reliability</div>
            <div class="nexus-onboard-card-desc">Reviews &amp; Incidents shows community ratings and known issues before you commit.</div>
        </div>
    </div>
    """)

    with st.expander("How does natural-language discovery work?", expanded=True):
        st.markdown(
            "NEXUS AI reads your sentence and extracts a task category, budget, context requirement, "
            "capabilities, and usage assumptions. Those become editable filters, then the registry is "
            "searched against real model, pricing, and benchmark data. If a detail is missing, the "
            "interpreter shows the assumption it made instead of hiding it."
        )

    with st.expander("How are prices and token estimates calculated?", expanded=False):
        st.markdown(
            "Prices are stored in USD per 1 million tokens and converted to your chosen billing currency "
            "using live exchange rates when available. **1M tokens is roughly 750,000 words.** "
            "The Cost Calculator multiplies your daily requests by average input/output tokens, then by the "
            "model's per-token price to estimate monthly and yearly spend."
        )

    with st.expander("What do the benchmark scores mean?", expanded=False):
        st.markdown(
            "Benchmarks are standardized evaluations for general knowledge, coding, math, and reasoning. "
            "Scores marked **Official** come from public leaderboards (SWE-bench, LMArena, EvalPlus, Epoch AI). "
            "Scores marked **Seeded Sample** are baseline reference values and are labelled as such — "
            "they are never presented as official results."
        )

    with st.expander("Where does the data come from?", expanded=False):
        st.markdown(
            "Model specifications and pricing are synced from public AI provider feeds and verified leaderboards. "
            "Community reviews and incident reports are submitted by registered users and reviewed before publishing."
        )

    with st.expander("Accounts, exports, and privacy", expanded=False):
        st.markdown(
            "An account unlocks personalized model discovery, saved comparisons, CSV/JSON exports, and community reviews. "
            "Your account credentials and personal activity are private and never shared with other users."
        )


# ==============================================================================
# WORKSPACE 9: ADMIN PANEL (EXPLICIT ADMIN-ONLY WINDOW)
# ==============================================================================
def page_admin():
    render_header(
        "admin",
        "Admin Control Center",
        "Restricted administrative workspace for review moderation, incident resolution, user directory, and live benchmark sync."
    )
    if not is_admin():
        st.error("Access Denied: This window is restricted to administrators only.")
        return

    pending = auth.get_pending_reviews_admin()
    tab_mod, tab_inc, tab_models, tab_sync, tab_users, tab_audit = st.tabs([
        f"Review Moderation ({len(pending)})",
        "Incident Triage",
        "Manage Models",
        "Live Data & Sync",
        "Users & System",
        "Activity Analytics",
    ])

    with tab_mod:
        st.markdown(f"#### Pending Approval Queue ({len(pending)})")
        if not pending:
            st.success("All user reviews have been moderated!")
        else:
            for rev in pending:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([5, 1, 1])
                    with c1:
                        st.markdown(f"**{rev['version_name']}** — {'★' * int(rev['rating'])} ({rev['rating']}/5) by `@{rev['reviewer_name']}`")
                        st.markdown(f"*{rev.get('title', '')}*: {rev.get('review_text', '')}")
                        st.caption(f"Submitted: {str(rev.get('created_at', ''))[:19]}")
                    with c2:
                        if st.button("Approve", key=f"adm_app_{rev['review_id']}", type="primary", use_container_width=True):
                            auth.set_review_approval(rev["review_id"], True)
                            _push_flash(f"Approved review for {rev['version_name']}!", icon="✅")
                            st.rerun()
                    with c3:
                        if st.button("Reject", key=f"adm_rej_{rev['review_id']}", use_container_width=True):
                            auth.set_review_approval(rev["review_id"], False)
                            _push_flash("Review rejected and removed.", icon="🗑️")
                            st.rerun()

        st.divider()
        approved_revs = auth.get_approved_reviews_admin(limit=25)
        with st.expander(f"Recently Approved Reviews ({len(approved_revs)})", expanded=False):
            if approved_revs:
                st.dataframe(pd.DataFrame(approved_revs), use_container_width=True, hide_index=True)
            else:
                st.info("No approved reviews found.")

    with tab_inc:
        incidents = auth.get_all_incidents_admin()
        statuses = ["open", "investigating", "confirmed", "resolved", "wont_fix"]
        inc_h1, inc_h2 = st.columns([3, 1.5])
        with inc_h1:
            st.markdown(f"#### Reported Incidents ({len(incidents)})")
        with inc_h2:
            inc_filter_s = st.selectbox("Filter Status:", ["All"] + statuses, key="adm_inc_filter_status", label_visibility="collapsed")
        filtered_incs = incidents if inc_filter_s == "All" else [i for i in incidents if i.get("status") == inc_filter_s]
        for inc in filtered_incs[:25]:
            with st.container(border=True):
                ic1, ic2, ic3 = st.columns([4.5, 1.8, 1])
                with ic1:
                    st.markdown(f"**#{inc['report_id']} — {inc['version_name']}** (`{inc['error_type']}` | `{inc['severity']}`)")
                    st.caption(f"Reporter: {inc.get('reporter_name', 'Auditor')} | Resolved: {inc.get('resolved_at') or 'Pending'}")
                    st.write(inc.get("description", ""))
                with ic2:
                    cur_s = inc.get("status", "open")
                    idx_s = statuses.index(cur_s) if cur_s in statuses else 0
                    new_s = st.selectbox("Status", statuses, index=idx_s, key=f"adm_inc_sel_{inc['report_id']}", label_visibility="collapsed")
                with ic3:
                    if st.button("Save", key=f"adm_inc_btn_{inc['report_id']}", use_container_width=True):
                        auth.update_incident_status_admin(inc["report_id"], new_s)
                        _push_flash(f"Incident #{inc['report_id']} updated to '{new_s}'.", icon="✅")
                        st.rerun()

    with tab_models:
        c_add, c_del = st.columns(2)
        with c_add:
            st.markdown("#### Register New Model Version")
            st.caption("Base prices are stored in USD and auto-converted across all billing currencies.")
            fams = auth.get_families_admin()
            fam_map = {f"{f['provider_name']} — {f['family_name']}": f["family_id"] for f in fams}
            _adm_nonce = st.session_state.form_reset_nonce
            with st.form(f"adm_add_model_form_{_adm_nonce}", clear_on_submit=False):
                sel_fam = st.selectbox("Provider / Family:", list(fam_map.keys()))
                m_name = st.text_input("Version Name:", placeholder="e.g. Claude Sonnet 4.6")
                m_ext = st.text_input("External ID:", placeholder="e.g. anthropic/claude-sonnet-4.6-custom")
                m_ctx = st.number_input("Context Length (tokens):", min_value=1024, value=128000, step=8192)
                m_out = st.number_input("Max Output Tokens:", min_value=256, value=8192, step=1024)
                p1, p2 = st.columns(2)
                with p1:
                    m_in_p = st.number_input("Input ($ USD Base / 1M):", min_value=0.0, value=1.0, step=0.1)
                with p2:
                    m_out_p = st.number_input("Output ($ USD Base / 1M):", min_value=0.0, value=3.0, step=0.1)
                f1, f2 = st.columns(2)
                with f1:
                    m_tool = st.checkbox("Supports Tool Use", value=True)
                with f2:
                    m_reas = st.checkbox("Supports Reasoning", value=False)
                m_desc = st.text_area("Description:", placeholder="Short model overview...")
                if st.form_submit_button("Add Model to Registry", type="primary"):
                    ok, msg = auth.add_model_admin(
                        fam_map[sel_fam], m_name, m_ext, int(m_ctx), int(m_out),
                        float(m_in_p), float(m_out_p), m_tool, m_reas, m_desc
                    )
                    if ok:
                        _push_flash(msg, icon="✅")
                        st.session_state.form_reset_nonce += 1
                        st.rerun()
                    else:
                        st.error(msg)

        with c_del:
            st.markdown("#### Archive / Remove Model Version")
            all_m = data.get_model_selection_list()
            del_map = {f"[{m['version_id']}] {m['version_name']}": m["version_id"] for m in all_m}
            if del_map:
                sel_del = st.selectbox("Select Active Model:", list(del_map.keys()), key="adm_del_model_sel")
                st.caption("**Archive** hides the model from public views while keeping data intact. **Hard Delete** permanently removes it.")
                d1, d2 = st.columns(2)
                with d1:
                    if st.button("Archive (Soft)", key="adm_archive_model_btn", use_container_width=True):
                        auth.archive_model_admin(del_map[sel_del])
                        _push_flash(f"Archived: {sel_del}", icon="📦")
                        st.rerun()
                with d2:
                    if st.button("Hard Delete", key="adm_del_model_btn", use_container_width=True, type="primary"):
                        auth.delete_model_admin(del_map[sel_del])
                        _push_flash(f"Deleted: {sel_del}", icon="🗑️")
                        st.rerun()
            else:
                st.info("No active models found.")

            st.divider()
            st.markdown("#### Update Model Pricing (Preserve Previous Track)")
            st.caption("Appends a new dated row to `pricing_history` so previous prices remain visible in Model Profile.")
            if del_map:
                _p_nonce = st.session_state.form_reset_nonce
                with st.form(f"adm_update_price_form_{_p_nonce}", clear_on_submit=False):
                    sel_p_mod = st.selectbox("Model to Re-price:", list(del_map.keys()), key=f"adm_price_mod_sel_{_p_nonce}")
                    up1, up2 = st.columns(2)
                    with up1:
                        new_in_p = st.number_input("New Input ($ USD / 1M):", min_value=0.0, value=1.0, step=0.05)
                    with up2:
                        new_out_p = st.number_input("New Output ($ USD / 1M):", min_value=0.0, value=3.0, step=0.05)
                    if st.form_submit_button("Append Price Update", type="primary"):
                        ok_p, msg_p = auth.add_model_price_snapshot_admin(del_map[sel_p_mod], float(new_in_p), float(new_out_p))
                        if ok_p:
                            _push_flash(msg_p, icon="✅")
                            st.session_state.form_reset_nonce += 1
                            st.rerun()
                        else:
                            st.error(msg_p)

        st.divider()
        st.markdown("#### Archived / Discontinued Models")
        archived = auth.get_archived_models_admin()
        if archived:
            for arc in archived:
                arc_col1, arc_col2 = st.columns([5, 1])
                with arc_col1:
                    st.markdown(f"**{arc['version_name']}** — {arc['provider_name']} / {arc['family_name']} | Released: {arc.get('release_date', '—')}")
                with arc_col2:
                    if st.button("Restore", key=f"adm_restore_{arc['version_id']}", use_container_width=True):
                        auth.restore_model_admin(arc["version_id"])
                        _push_flash(f"Restored: {arc['version_name']}", icon="♻️")
                        st.rerun()
        else:
            st.info("No archived models.")

    with tab_sync:
        st.markdown("#### Official API & Leaderboard Feeds")
        sync_c1, sync_c2 = st.columns(2)
        with sync_c1:
            if st.button("Run Live Benchmark Sync Now", type="primary", key="adm_sync_bench_btn", use_container_width=True):
                from db.sync_benchmarks import sync_live_benchmarks
                with st.spinner("Fetching official SWE-bench, LMArena, EvalPlus & Epoch AI leaderboards..."):
                    res = sync_live_benchmarks()
                _push_flash(f"Synced {res.get('total_updated', 0)} official benchmark scores ({res['db_mode']}).", icon="✅")
                st.rerun()
        with sync_c2:
            if st.button("Sync New Models (OpenRouter API)", key="adm_sync_models_btn", use_container_width=True):
                from db.sync_models import sync_openrouter_models
                with st.spinner("Fetching new models from OpenRouter & matching benchmarks..."):
                    res = sync_openrouter_models()
                _push_flash(
                    f"Added {res['added']} new models ({res['skipped']} skipped) + "
                    f"{res['swe_bench_updated']} SWE-bench & {res['lmarena_updated']} LMArena scores ({res['db_mode']}).",
                    icon="✅",
                )
                st.rerun()

        st.divider()
        st.markdown("#### Benchmark Sync Status (Official vs Seeded)")
        sync_status = auth.get_benchmark_sync_status()
        if sync_status:
            df_sync = pd.DataFrame(sync_status)
            df_sync = df_sync.rename(columns={
                "benchmark_name": "Benchmark", "official_count": "Official (Live)",
                "seeded_count": "Seeded (Baseline)", "total_count": "Total Scores",
                "last_synced": "Last Synced",
            })
            df_sync = df_sync[["Benchmark", "Official (Live)", "Seeded (Baseline)", "Total Scores", "Last Synced"]]
            st.dataframe(df_sync, use_container_width=True, hide_index=True)
        else:
            st.info("No benchmark sync data available.")

    with tab_users:
        st.markdown("#### Registered Users Directory")
        users_rows = auth.get_all_users_admin()
        if users_rows:
            st.dataframe(pd.DataFrame(users_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No registered users found.")

        st.divider()
        st.markdown("#### System Cache & Search Index Controls")
        d1, d2 = st.columns(2)
        with d1:
            if st.button("Clear Query Cache", use_container_width=True, key="adm_flush_cache_btn"):
                from backend.services.dsa_manager import dsa_manager
                dsa_manager.cache_clear()
                _push_flash("Query cache cleared!", icon="✅")
                st.rerun()
        with d2:
            if st.button("Rebuild Search Index", use_container_width=True, key="adm_rebuild_dsa_btn"):
                stats = auth.rebuild_dsa_indexes_admin()
                _push_flash(f"Rebuilt search index ({stats['trie_entries']} entries, {stats['sorted_models']} models).", icon="✅")
                st.rerun()

        st.divider()
        st.markdown("#### Database Table Row Counts (18 Tables)")
        t_counts = auth.get_table_counts_admin()
        df_tc = pd.DataFrame([{"Table": k, "Rows": v} for k, v in t_counts.items()])
        st.dataframe(df_tc, use_container_width=True, hide_index=True)

    with tab_audit:
        st.markdown("#### Activity Analytics Dashboard")
        st.caption("Real-time insights into how users interact with the platform — searches, filters, and model comparisons.")

        analytics_data = auth.get_search_analytics_admin()
        comp_data = auth.get_comparison_analytics_admin()

        a1, a2 = st.columns(2)

        with a1:
            st.markdown("**Top Searched Keywords**")
            kw_rows = analytics_data.get("top_keywords", [])
            if kw_rows:
                df_kw = pd.DataFrame(kw_rows)
                df_kw.columns = ["Keyword", "Searches"]
                chart_kw = (
                    alt.Chart(df_kw.head(15))
                    .mark_bar()
                    .encode(
                        x=alt.X("Searches:Q", title=""),
                        y=alt.Y("Keyword:N", sort="-x", title=""),
                        color=alt.value("#0071e3"),
                        tooltip=["Keyword", "Searches"],
                    )
                    .properties(height=350)
                )
                st.altair_chart(apply_altair_dark_theme(chart_kw), use_container_width=True)
            else:
                st.info("No search activity recorded yet.")

        with a2:
            st.markdown("**Most Compared Model Pairs**")
            if comp_data:
                df_comp = pd.DataFrame(comp_data)
                df_comp["Pair"] = df_comp["model_a"] + " vs " + df_comp["model_b"]
                chart_comp = (
                    alt.Chart(df_comp.head(10))
                    .mark_bar()
                    .encode(
                        x=alt.X("comparisons:Q", title=""),
                        y=alt.Y("Pair:N", sort="-x", title=""),
                        color=alt.value("#0071e3"),
                        tooltip=["Pair", "comparisons"],
                    )
                    .properties(height=350)
                )
                st.altair_chart(apply_altair_dark_theme(chart_comp), use_container_width=True)
            else:
                st.info("No comparison activity recorded yet.")

        st.markdown("**Daily Search Volume (Last 14 Days)**")
        vol_rows = analytics_data.get("daily_volume", [])
        if vol_rows:
            df_vol = pd.DataFrame(vol_rows)
            df_vol.columns = ["Day", "Searches"]
            df_vol["Day"] = pd.to_datetime(df_vol["Day"])
            df_vol = df_vol.sort_values("Day")
            chart_vol = (
                alt.Chart(df_vol)
                .mark_line(point=True, strokeWidth=2, color="var(--nx-accent)")
                .encode(
                    x=alt.X("Day:T", title="Date"),
                    y=alt.Y("Searches:Q", title="Searches"),
                    tooltip=["Day:T", "Searches:Q"],
                )
                .properties(height=200)
            )
            st.altair_chart(apply_altair_dark_theme(chart_vol), use_container_width=True)
        else:
            st.info("Not enough daily data yet.")

        st.markdown("**Filter Usage Log**")
        fil_rows = analytics_data.get("filter_usage", [])
        if fil_rows:
            st.dataframe(pd.DataFrame(fil_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No filter usage recorded yet.")


# ==============================================================================
# WORKSPACE 10: USER PROFILE SETTINGS
# ==============================================================================
def page_profile_settings():
    render_header(
        "settings",
        "Settings & Help",
        "Manage your profile, security, and activity, or read plain-English help about the platform.",
        show_currency=False,
    )

    if not is_logged_in():
        st.warning("Please sign in to access your profile settings.")
        if st.button("Go to Sign In", type="primary"):
            st.switch_page(nav_pages["account"])
        return

    uid = st.session_state.auth_user_id
    uname = st.session_state.auth_user
    role = st.session_state.auth_role

    st.success(f"Signed in as **@{uname}** (`{role.upper()}`)")

    tab_profile, tab_password, tab_preferences, tab_activity, tab_help = st.tabs(
        ["My Profile", "Change Password", "Preferences", "My Activity", "Help & Documentation"]
    )

    with tab_profile:
        st.markdown("#### Profile Information")
        with st.form("profile_email_form"):
            st.text_input("Username (cannot be changed):", value=uname, disabled=True)
            st.text_input("Role:", value=role.upper(), disabled=True)
            cur_email = auth.get_user_email(uid)
            new_email = st.text_input("Email Address:", value=cur_email, placeholder="you@example.com", key="profile_email_input")
            if st.form_submit_button("Update Email", type="primary"):
                ok, msg = auth.update_user_email(uid, new_email)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

    with tab_password:
        st.markdown("#### Change Password")
        with st.form("change_password_form"):
            cur_pw = st.text_input("Current Password:", type="password", key="cp_current")
            new_pw = st.text_input("New Password (min 6 chars):", type="password", key="cp_new")
            new_pw2 = st.text_input("Confirm New Password:", type="password", key="cp_confirm")
            if st.form_submit_button("Change Password", type="primary"):
                if new_pw != new_pw2:
                    st.error("New passwords do not match.")
                else:
                    ok, msg = auth.change_user_password(uid, cur_pw, new_pw)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

    with tab_preferences:
        st.markdown("#### Preferences")
        st.markdown("**Billing currency**")
        curr_keys = data.get_available_currencies()
        curr_idx = curr_keys.index(st.session_state.currency) if st.session_state.currency in curr_keys else 0
        pref_currency = st.selectbox(
            "Display prices in:",
            curr_keys,
            index=curr_idx,
            key=f"settings_currency_{st.session_state.currency}",
            help="Applies to model prices, cost estimates, comparisons, and analytics across the whole app.",
        )
        if pref_currency != st.session_state.currency:
            st.session_state.currency = pref_currency
            st.rerun()
        pref_meta = data.get_currency_info(st.session_state.currency)
        if pref_meta["code"] != "USD":
            rate_tag = "Live rate" if pref_meta.get("is_live") else "Fallback rate"
            st.caption(f"{rate_tag}: 1 USD = {pref_meta['rate']:.2f} {pref_meta['code']}")
        else:
            st.caption("Prices are stored in USD and converted to your selected currency in real time.")

    with tab_activity:
        st.markdown(f"#### Reviews Submitted by @{uname}")
        my_reviews = auth.get_user_reviews(uname)
        if my_reviews:
            df_rev = pd.DataFrame(my_reviews)
            df_rev["is_approved"] = df_rev["is_approved"].apply(lambda x: "✅ Approved" if x else "⏳ Pending")
            df_rev = df_rev.rename(columns={
                "version_name": "Model", "rating": "Rating", "title": "Title",
                "review_text": "Review", "is_approved": "Status", "created_at": "Date"
            })
            st.dataframe(df_rev[["Model", "Rating", "Title", "Status", "Date"]], use_container_width=True, hide_index=True)
            _render_export_bar(df_rev[["Model", "Rating", "Title", "Review", "Status", "Date"]], "nexus_my_reviews", "settings_rev_export")
        else:
            st.info("You haven't submitted any reviews yet.")

        st.markdown(f"#### Incidents Reported by @{uname}")
        my_incs = auth.get_user_incidents(uname)
        if my_incs:
            df_inc = pd.DataFrame(my_incs)
            df_inc = df_inc.rename(columns={
                "version_name": "Model", "error_type": "Type", "severity": "Severity",
                "description": "Description", "status": "Status", "created_at": "Date"
            })
            st.dataframe(df_inc[["Model", "Type", "Severity", "Status", "Date"]], use_container_width=True, hide_index=True)
            _render_export_bar(df_inc[["Model", "Type", "Severity", "Description", "Status", "Date"]], "nexus_my_incidents", "settings_inc_export")
        else:
            st.info("You haven't reported any incidents yet.")

    with tab_help:
        _render_help_content()


# ==============================================================================
# WORKSPACE 10B: DEDICATED ABOUT & HELP PAGES (SIDEBAR)
# ==============================================================================
def page_about():
    """Detailed About NEXUS AI page: What, Why, Impact, and How to Use."""
    render_header(
        "about",
        "About NEXUS AI",
        "What we built, why it matters, its real-world impact, and how to get the most out of every workspace.",
        show_currency=False,
    )

    kpi = data.get_kpis(st.session_state.currency)
    render_html(f"""
    <div class="nexus-verdict-box" style="margin-top: 4px;">
        <div class="nexus-verdict-tag">OUR MISSION</div>
        <div class="nexus-verdict-title" style="margin-bottom: 8px;">Clarity for every AI decision.</div>
        <div class="nexus-verdict-body">
            NEXUS AI is an intelligent AI Model Registry &amp; Cost Estimator tracking <b>{kpi['total_models']}</b> models
            across <b>{kpi['total_providers']}</b> AI labs, with real-time conversion in <b>166</b> currencies and up to
            <b>{kpi['max_context_str']}</b> tokens of reading memory.
        </div>
    </div>
    """)

    render_html("""
    <div class="nx-section-title" style="margin-top: 24px; margin-bottom: 12px;">The full story.</div>
    <div class="nexus-onboard-grid" style="margin-top: 0;">
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">1. What is NEXUS AI?</span>
            </div>
            <div class="nexus-onboard-card-desc">
                A unified platform where you can describe what you need in plain English, browse verified capabilities
                (coding, reasoning, vision, tool calling, image generation), compare up to 4 models side-by-side,
                and forecast exact monthly bills before committing to a provider.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">2. Why we built this</span>
            </div>
            <div class="nexus-onboard-card-desc">
                AI pricing changes constantly, providers measure tokens differently, and marketing claims rarely show
                real-world trade-offs. We built NEXUS AI to replace dozens of open tabs and spreadsheets with one
                transparent, honest registry backed by verified catalog and benchmark records.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">3. What is the impact?</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Students find free or low-cost coding &amp; study assistants; engineers pick the best price-to-performance
                model for production workloads; and teams avoid surprise API bills by testing request volumes and
                reading-memory requirements upfront.
            </div>
        </div>
        <div class="nexus-onboard-card">
            <div class="nexus-onboard-card-hdr">
                <span class="nexus-onboard-card-title">4. Transparent by design</span>
            </div>
            <div class="nexus-onboard-card-desc">
                Every benchmark clearly labels <b>Official</b> leaderboard results vs. <b>Seeded Sample</b> baselines,
                every recommendation explains <i>why</i> it matched your constraints, and community reviews &amp; outage
                reports highlight real-world reliability.
            </div>
        </div>
    </div>
    """)

    render_html("""
    <div class="nx-section-title" style="margin-top: 28px; margin-bottom: 10px;">How to use NEXUS AI.</div>
    <p class="nx-section-sub" style="margin-bottom: 16px;">Follow these four steps to go from an idea to the right model.</p>
    """)

    s1, s2, s3, s4 = st.columns(4)
    with s1:
        render_html("""
        <div class="nexus-onboard-card nx-eq-card" style="min-height: 150px;">
            <div class="nexus-onboard-card-title" style="margin-bottom: 6px;">Step 1 · Describe</div>
            <div class="nexus-onboard-card-desc">Open <b>Find a Model</b> and type your goal, budget, and daily volume in plain English.</div>
        </div>
        """)
        if st.button("Open Find a Model", key="about_goto_matcher", use_container_width=True):
            st.switch_page(nav_pages["matcher"])
    with s2:
        render_html("""
        <div class="nexus-onboard-card nx-eq-card" style="min-height: 150px;">
            <div class="nexus-onboard-card-title" style="margin-bottom: 6px;">Step 2 · Explore</div>
            <div class="nexus-onboard-card-desc">Filter all models in <b>Explore Models</b> by provider, price tier, or reading memory.</div>
        </div>
        """)
        if st.button("Explore Models", key="about_goto_dir", use_container_width=True):
            st.switch_page(nav_pages["directory"])
    with s3:
        render_html("""
        <div class="nexus-onboard-card nx-eq-card" style="min-height: 150px;">
            <div class="nexus-onboard-card-title" style="margin-bottom: 6px;">Step 3 · Compare</div>
            <div class="nexus-onboard-card-desc">Put 2 to 4 finalists side-by-side in <b>Compare Models</b> to spot the winner.</div>
        </div>
        """)
        if st.button("Compare Models", key="about_goto_cmp", use_container_width=True):
            st.switch_page(nav_pages["compare"])
    with s4:
        render_html("""
        <div class="nexus-onboard-card nx-eq-card" style="min-height: 150px;">
            <div class="nexus-onboard-card-title" style="margin-bottom: 6px;">Step 4 · Budget</div>
            <div class="nexus-onboard-card-desc">Use <b>Cost Calculator</b> to preview monthly spend in your local currency.</div>
        </div>
        """)
        if st.button("Cost Calculator", key="about_goto_calc", use_container_width=True):
            st.switch_page(nav_pages["calculator"])


def page_help():
    """Dedicated Help & Plain-English FAQ page."""
    render_header(
        "help",
        "Help & Guide",
        "Plain-English answers on pricing, tokens, reading memory, benchmarks, and your account.",
        show_currency=False,
    )
    _render_help_content()


# ==============================================================================
# WORKSPACE 11: COST CALCULATOR SIMULATOR
# ==============================================================================
def _apply_calc_preset() -> None:
    preset = st.session_state.get("calc_preset_sel", "Custom")
    presets_map = {
        "1,000 req/mo (~33/day)": (33, 500, 200),
        "10,000 req/mo (~333/day)": (333, 500, 200),
        "100,000 req/mo (~3,333/day)": (3333, 800, 300),
    }
    if preset in presets_map:
        d_req, in_t, out_t = presets_map[preset]
        st.session_state["calc_daily_requests"] = d_req
        st.session_state["calc_avg_in_tokens"] = in_t
        st.session_state["calc_avg_out_tokens"] = out_t


def page_calculator():
    render_header(
        "calculator",
        "Monthly Cost Calculator",
        "Estimate your per-request, monthly, and yearly AI costs in plain numbers. Pick a quick scenario or enter your own daily usage.",
        help_title="How Cost Calculator Works",
        help_desc="Enter your expected daily messages and message length (about 1.3 words per token) to compare monthly AI bills."
    )

    # ---- Scenario Presets ----
    st.markdown("#### 1. Choose Your Usage")
    sel_preset = st.selectbox(
        "Quick Usage Scenario:",
        ["1,000 req/mo (~33/day)", "10,000 req/mo (~333/day)", "100,000 req/mo (~3,333/day)", "Custom"],
        index=1,
        key="calc_preset_sel",
        on_change=_apply_calc_preset,
        help="Pick a common monthly traffic tier — or select Custom to enter your exact daily messages and length.",
    )
    if "calc_daily_requests" not in st.session_state:
        _apply_calc_preset()
    # Seed widget defaults via session state only (avoids "default + session state" warning).
    st.session_state.setdefault("calc_daily_requests", 333)
    st.session_state.setdefault("calc_avg_in_tokens", 500)
    st.session_state.setdefault("calc_avg_out_tokens", 200)

    with st.expander("Fine-tune daily messages & message length (optional)", expanded=(sel_preset == "Custom")):
        c1, c2, c3 = st.columns(3)
        with c1:
            daily_requests = st.number_input(
                "Messages per day",
                min_value=1, max_value=10_000_000, step=50,
                key="calc_daily_requests",
                help="How many API calls or messages you expect per day (monthly total = Daily × 30)"
            )
        with c2:
            avg_input_tokens = st.number_input(
                "Avg Input Tokens / Message",
                min_value=10, max_value=200_000, step=100,
                key="calc_avg_in_tokens",
                help="Average text you send per message (~750 words per 1,000 tokens)"
            )
        with c3:
            avg_output_tokens = st.number_input(
                "Avg Output Tokens / Message",
                min_value=10, max_value=50_000, step=50,
                key="calc_avg_out_tokens",
                help="Average reply length generated per message"
            )

    f1, f2, f3 = st.columns([2.0, 2.5, 1.7])
    with f1:
        all_providers, _, _ = data.get_filter_options()
        sel_provider = st.selectbox("Filter by Provider (optional):", ["All"] + all_providers, help="Narrow cost estimates to one AI company (or view all providers).", key="calc_provider_sel")
    with f3:
        st.write("")
        st.write("")
        free_only = st.checkbox("Free models only", value=False, help="Show only models with zero token cost.", key="calc_free_toggle")

    # ---- Calculation (delegated to backend data_layer) ----
    calc_currency = st.session_state.get("currency", "USD ($)")
    all_rows = data.calculate_model_costs(
        daily_requests=daily_requests,
        avg_input_tokens=avg_input_tokens,
        avg_output_tokens=avg_output_tokens,
        currency=calc_currency,
        provider_filter=sel_provider,
        free_only=free_only,
    )

    with f2:
        model_names_avail = [r["Model"] for r in all_rows]
        sel_models_cmp = st.multiselect(
            "Compare Specific Models (optional):",
            model_names_avail,
            default=[],
            placeholder="All matching models",
            help="Pick 2 or more specific models to compare their per-request and monthly bills directly.",
            key="calc_specific_models",
        )

    rows = [r for r in all_rows if r["Model"] in sel_models_cmp] if sel_models_cmp else all_rows

    st.divider()

    if not rows:
        render_html(empty_state_html("Nothing here yet."))
        st.info("No models match the selected filters.")
        return

    monthly_reqs = int(daily_requests) * 30
    st.markdown(f"#### Cost Estimates ({calc_currency}) — {len(rows)} Models  ·  {monthly_reqs:,} req/mo ({daily_requests:,}/day)  ·  {avg_input_tokens:,} in / {avg_output_tokens:,} out")

    # ---- Summary KPIs ----
    cheapest = rows[0]
    most_exp = rows[-1]
    free_count = sum(1 for r in rows if r["_is_free"])
    summary_cards = [
        ("Cheapest / month", cheapest["Monthly Cost"], cheapest["Model"]),
        ("Highest / month", most_exp["Monthly Cost"], most_exp["Model"]),
        ("Free models", str(free_count), "Zero token cost"),
        ("Models compared", str(len(rows)), "Matching current filters"),
    ]
    k_cols = st.columns(4)
    for idx, (col, (label, value, subtext)) in enumerate(zip(k_cols, summary_cards)):
        with col:
            render_html(f"""
            <div class="nexus-kpi-card nexus-accent-{idx % 6}" style="min-height: 118px;">
                <div class="nexus-kpi-label">{html.escape(label)}</div>
                <div class="nexus-kpi-val" style="font-size: 1.55rem; line-height: 1.2;">{html.escape(str(value))}</div>
                <div style="font-size: 0.72rem; color: #8A98AC; margin-top: 6px; line-height: 1.35;">{html.escape(str(subtext))}</div>
            </div>
            """)

    # ---- Bar Chart ----
    chart_rows = rows[:25]  # top 25 cheapest
    df_chart = pd.DataFrame(chart_rows)
    bar = (
        alt.Chart(df_chart)
        .mark_bar()
        .encode(
            x=alt.X("_monthly_num:Q", title=f"Monthly Cost ({calc_currency.split()[0]})"),
            y=alt.Y(
                "Model:N",
                sort="x",
                title="",
                axis=alt.Axis(labelLimit=350, labelOverlap=False),
            ),
            color=alt.condition(
                alt.datum["_is_free"] == True,
                alt.value("#1a7f37"),
                alt.value("#0071e3"),
            ),
            tooltip=["Model", "Provider", "Cost / Request", "Input Cost / mo", "Output Cost / mo", "Monthly Cost", "Yearly Cost"],
        )
        .properties(height=max(320, len(chart_rows) * 28), title="Monthly Cost (cheapest 25)")
    )
    st.altair_chart(apply_altair_dark_theme(bar), use_container_width=True)
    st.caption(
        "🩵 Mint Teal = Free tier  ·  💙 Electric Cyan = Paid  ·  "
        "Assumes 30 days/month. Actual provider invoices vary with prompt length, caching, and tier limits."
    )

    # ---- Full Table ----
    st.markdown("#### Full Results Table")
    table_cols = ["Model", "Provider", "Input / 1M", "Output / 1M", "Cost / Request", "Input Cost / mo", "Output Cost / mo", "Monthly Cost", "Yearly Cost"]
    df_table = pd.DataFrame(rows)[[c for c in table_cols if c in rows[0]]]
    st.dataframe(df_table, use_container_width=True, hide_index=True)

    # ---- Export (login required) ----
    st.write("")
    ec1, ec2, _ = st.columns([1.5, 1.5, 4])
    if is_logged_in():
        with ec1:
            csv_dl = df_table.to_csv(index=False).encode("utf-8")
            st.download_button("Export CSV", data=csv_dl, file_name="nexus_cost_estimate.csv", mime="text/csv", key="calc_csv_dl")
        with ec2:
            json_dl = df_table.to_json(orient="records", indent=2)
            st.download_button("Export JSON", data=json_dl, file_name="nexus_cost_estimate.json", mime="application/json", key="calc_json_dl")
    else:
        with ec1:
            if st.button("Sign In to Export CSV", key="calc_csv_gate_btn", use_container_width=True):
                st.switch_page(nav_pages["account"])
        with ec2:
            if st.button("Sign In to Export JSON", key="calc_json_gate_btn", use_container_width=True):
                st.switch_page(nav_pages["account"])


# ==============================================================================
# TOP NAVIGATION SETUP & ENTRYPOINT (MANDATORY AUTHENTICATION — NO GUEST MODE)
# ==============================================================================
if not is_logged_in():
    nav_pages = {
        "welcome": st.Page(page_welcome, title="Welcome to NEXUS AI", icon=":material/auto_awesome:", default=True),
    }
    pg = st.navigation(list(nav_pages.values()), position="hidden")
    pg.run()
else:
    nav_pages = {
        "home": st.Page(page_home, title="Home", icon=":material/home:", default=True),
        "matcher": st.Page(page_matcher, title="Find a Model", icon=":material/search:"),
        "directory": st.Page(page_directory, title="Explore Models", icon=":material/view_list:"),
        "compare": st.Page(page_compare, title="Compare Models", icon=":material/compare_arrows:"),
        "calculator": st.Page(page_calculator, title="Cost Calculator", icon=":material/calculate:"),
        "profile": st.Page(page_profile, title="Model Details", icon=":material/psychology:"),
        "reviews": st.Page(page_reviews, title="Reviews & Incidents", icon=":material/rate_review:"),
        "leaderboard": st.Page(page_leaderboard, title="Leaderboards", icon=":material/leaderboard:"),
        "analytics": st.Page(page_analytics, title="Analytics & Reports", icon=":material/analytics:"),
        "account": st.Page(page_account, title="Account", icon=":material/person:"),
        "settings": st.Page(page_profile_settings, title="Profile & Settings", icon=":material/manage_accounts:"),
        "about": st.Page(page_about, title="About", icon=":material/info:"),
        "help": st.Page(page_help, title="Help", icon=":material/help:"),
    }

    account_pages = [nav_pages["account"], nav_pages["settings"]]

    if is_admin():
        nav_pages["admin"] = st.Page(page_admin, title="Admin Panel", icon=":material/admin_panel_settings:")
        account_pages.append(nav_pages["admin"])

    # Grouped sidebar navigation (every page kept; grouped by job-to-be-done)
    nav_sections = {
        "Discover": [nav_pages["home"], nav_pages["matcher"], nav_pages["directory"]],
        "Compare": [nav_pages["compare"], nav_pages["calculator"]],
        "Insights": [nav_pages["leaderboard"], nav_pages["analytics"], nav_pages["profile"]],
        "Community": [nav_pages["reviews"]],
        "Account": account_pages,
        "About & Help": [nav_pages["about"], nav_pages["help"]],
    }

    st.logo(BRAND_MARK_PATH, size="large", icon_image=BRAND_MARK_PATH)
    pg = st.navigation(nav_sections, position="sidebar", expanded=True)
    with st.sidebar:
        render_theme_control("sidebar")
    render_recent_history_sidebar()
    pg.run()
