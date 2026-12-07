"""
NEXUS AI — small UI kit (provider logos + Apple-style HTML helpers).
Frontend only. Logos live in frontend/assets/logos/ (see SOURCES.md there).
"""

import base64
import html as _html
from functools import lru_cache
from pathlib import Path

_LOGO_DIR = Path(__file__).resolve().parent / "assets" / "logos"

# provider name fragment (lowercase) -> logo file stem
_ALIASES = {
    "openai": "openai",
    "anthropic": "anthropic",
    "google": "google",
    "gemini": "google",
    "deepmind": "google",
    "meta": "meta",
    "llama": "meta",
    "mistral": "mistral",
    "deepseek": "deepseek",
    "qwen": "qwen",
    "alibaba": "qwen",
    "xai": "xai",
    "x.ai": "xai",
    "grok": "xai",
    "cohere": "cohere",
}

_MONO_COLORS = ["#0071e3", "#5e5ce6", "#1a7f37", "#b25000", "#bf4800", "#6e6e73"]


def _stem_for(name: str):
    key = (name or "").strip().lower()
    if not key:
        return None
    if key in _ALIASES:
        return _ALIASES[key]
    for frag, stem in _ALIASES.items():
        if frag in key:
            return stem
    return None


@lru_cache(maxsize=64)
def _file_data_uri(stem: str):
    for ext, mime in (("svg", "image/svg+xml"), ("png", "image/png")):
        p = _LOGO_DIR / f"{stem}.{ext}"
        if p.exists():
            raw = p.read_bytes()
            return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"
    return None


def _monogram_uri(name: str) -> str:
    letters = "".join(w[0] for w in (name or "?").split()[:2]).upper() or "?"
    color = _MONO_COLORS[sum(ord(c) for c in (name or "?")) % len(_MONO_COLORS)]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
        f'<rect width="48" height="48" rx="12" fill="{color}" fill-opacity="0.12"/>'
        f'<text x="24" y="31" text-anchor="middle" font-family="-apple-system,Inter,Helvetica,Arial,sans-serif" '
        f'font-size="20" font-weight="600" fill="{color}">{_html.escape(letters)}</text></svg>'
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def provider_logo(name: str) -> str:
    """Return a data URI for a provider's logo, or a neutral monogram fallback."""
    stem = _stem_for(name)
    uri = _file_data_uri(stem) if stem else None
    return uri or _monogram_uri(name)


def has_logo(name: str) -> bool:
    stem = _stem_for(name)
    return bool(stem and _file_data_uri(stem))


def is_mono_logo(name: str) -> bool:
    """Official provider logos are full-color and must never be inverted or recolored."""
    return False


def logo_img(name: str, size: int = 28, extra_style: str = "") -> str:
    """<img> tag for the provider logo inside a soft rounded tile."""
    alt = _html.escape(name or "Provider")
    pad = max(4, size // 5)
    mono = ' class="nx-mono"' if is_mono_logo(name) else ""
    return (
        f'<span class="nx-logo" style="width:{size + pad * 2}px;height:{size + pad * 2}px;{extra_style}">'
        f'<img{mono} src="{provider_logo(name)}" alt="{alt} logo" width="{size}" height="{size}"/></span>'
    )


def logo_strip(names, size: int = 26, info=None) -> str:
    """Horizontal strip of provider logos with names, for hero sections.

    info: optional {provider: {"count": int, "cheapest": str, "price": str}}; when given, each logo
    reveals a small card on hover / tap / keyboard focus (pure CSS).
    """
    info = info or {}
    items = []
    for n in names:
        meta = info.get(n)
        pop = ""
        attrs = ""
        if meta:
            cnt = int(meta.get("count") or 0)
            lines = f'<span class="nx-pop-count">{cnt} model{"s" if cnt != 1 else ""}</span>'
            if meta.get("cheapest"):
                price = f' · {_html.escape(meta["price"])}' if meta.get("price") else ""
                lines += f'<span class="nx-pop-line">Cheapest: <b>{_html.escape(meta["cheapest"])}</b>{price}</span>'
            pop = f'<span class="nx-pop" role="tooltip">{lines}</span>'
            attrs = f' tabindex="0" aria-label="{_html.escape(n)}: {cnt} models"'
        items.append(
            f'<div class="nx-logo-strip-item"{attrs}>{logo_img(n, size)}<span>{_html.escape(n)}</span>{pop}</div>'
        )
    return f'<div class="nx-logo-strip">{"".join(items)}</div>'


# ---------------------------------------------------------------------------
# 3D clay illustrations (frontend/assets/illustrations/*.webp, ~400px, <60KB)
# ---------------------------------------------------------------------------
_ILLUS_DIR = Path(__file__).resolve().parent / "assets" / "illustrations"

# Use case (backend USE_CASE_LABELS key) -> (illustration stem, tint key, short label)
USE_CASE_ART = {
    "Software Engineering & Coding": ("uc_coding", "coding", "Coding"),
    "Creative Writing & Scriptwriting": ("uc_writing", "writing", "Writing"),
    "Academic Research & Literature Review": ("uc_research", "research", "Research"),
    "Financial Data Extraction & Analysis": ("uc_data", "data", "Math & Data"),
    "Customer Support Agent": ("uc_support", "support", "Support"),
    "Image Generation & Visual Creation": ("uc_images", "images", "Images"),
    "Autonomous Task Execution": ("uc_automation", "automation", "Automation"),
}


@lru_cache(maxsize=16)
def illustration_uri(stem: str):
    """data: URI for an illustration, or None if the file is missing."""
    p = _ILLUS_DIR / f"{stem}.webp"
    if not p.exists():
        return None
    return "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def illustration_img(stem: str, size: int = 160, cls: str = "nx-illus", alt: str = "") -> str:
    """<img> tag for an illustration (decorative by default: empty alt)."""
    uri = illustration_uri(stem)
    if not uri:
        return ""
    return (
        f'<img class="{_html.escape(cls)}" src="{uri}" alt="{_html.escape(alt)}" '
        f'width="{size}" height="{size}" loading="lazy" decoding="async"/>'
    )


def empty_state_html(title: str, line: str = "") -> str:
    """Friendly empty state: illustration + one short line (used above existing messages)."""
    sub = f'<div class="nx-empty-sub">{_html.escape(line)}</div>' if line else ""
    return (
        f'<div class="nx-empty">{illustration_img("empty", 132, "nx-empty-art")}'
        f'<div class="nx-empty-title">{_html.escape(title)}</div>{sub}</div>'
    )


# ---------------------------------------------------------------------------
# NEXUS AI brand (frontend/assets/brand/*.svg, hand-written SVG)
# ---------------------------------------------------------------------------
_BRAND_DIR = Path(__file__).resolve().parent / "assets" / "brand"
BRAND_MARK_PATH = str(_BRAND_DIR / "logo_mark.svg")
BRAND_MARK_PNG = str(_BRAND_DIR / "logo_mark.png")
BRAND_TAGLINE = "AI model registry & cost estimator"


@lru_cache(maxsize=8)
def _brand_svg(name: str) -> str:
    p = _BRAND_DIR / name
    return p.read_text(encoding="utf-8") if p.exists() else ""


@lru_cache(maxsize=4)
def brand_mark_uri(name: str = "logo_mark.svg") -> str:
    """data: URI for a brand SVG (st.html sanitises inline <svg>, so marks render as <img>)."""
    svg = _brand_svg(name)
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii") if svg else ""


def brand_mark(size: int = 28) -> str:
    """The NEXUS AI app-icon mark (gradient rounded square, white network N)."""
    uri = brand_mark_uri()
    if not uri:
        return ""
    return (f'<img class="nx-brand-mark" src="{uri}" alt="" aria-hidden="true" '
            f'width="{size}" height="{size}" style="width:{size}px;height:{size}px"/>')


def brand_wordmark(height: int = 28) -> str:
    """Mark + 'NEXUS AI' (same layout as logo_wordmark.svg). The name is live text in the
    page's ink colour (currentColor), so it follows light/dark mode."""
    fs = round(height * 0.68, 1)
    return (
        f'<span class="nx-wordmark" role="img" aria-label="NEXUS AI" style="height:{height}px;gap:{round(height * 0.3)}px">'
        f'{brand_mark(height)}<span class="nx-wordmark-text" style="font-size:{fs}px">NEXUS<span>AI</span></span></span>'
    )
