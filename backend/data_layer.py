"""
NEXUS AI — Data Access Layer (data.py)
======================================
Unified, cached data access interface for NEXUS AI Streamlit platform.
Exclusively encapsulates calls to BackendService (MySQL relational engine)
and dsa_manager (pure-Python data structures & algorithms).

Required API contract:
- get_models(filters, sort, currency)
- get_model(id, currency)
- get_benchmarks(ids, suite_id, currency)
- get_incidents(filters)
- get_leaderboard(metric, filters, currency)
- compare_models(ids, currency, est_input_m, est_output_m)
- convert_price(value, currency)
"""

from typing import List, Dict, Any, Tuple, Optional
import re
import time
import requests
import numpy as np
import pandas as pd
import streamlit as st
from backend.services import BackendService, dsa_manager
from backend.currencies import CURRENCIES
from frontend.styles import format_country, format_context
import db


def is_cloud_mysql() -> bool:
    """Return True if the active database backend is Cloud MySQL (not local SQLite fallback)."""
    return db.is_mysql()


# -----------------------------------------------------------------------------
# CURRENCY CONVERSION & FORMATTING
# -----------------------------------------------------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_live_rates() -> Dict[str, float]:
    """
    Fetches live USD-based exchange rates from open.er-api.com (cached for 1 hour).
    Returns an empty dict on network/API failure so static fallback rates are used.
    """
    try:
        resp = requests.get("https://open.er-api.com/v6/latest/USD", timeout=2)
        if resp.status_code == 200:
            payload = resp.json()
            if payload.get("result") == "success" and isinstance(payload.get("rates"), dict):
                return payload["rates"]
    except Exception:
        pass
    return {}


def get_available_currencies() -> List[str]:
    """Return primary curated currencies plus all additional live ISO codes from open.er-api.com."""
    keys = list(CURRENCIES.keys())
    known_codes = {v["code"] for v in CURRENCIES.values()}
    live_rates = fetch_live_rates()
    extra = sorted(
        f"{code} ({code})"
        for code in live_rates.keys()
        if code not in known_codes and isinstance(live_rates.get(code), (int, float)) and live_rates[code] > 0
    )
    return keys + extra


def get_currency_info(currency: str = "USD ($)") -> Dict[str, Any]:
    """Returns currency metadata (symbol, live or fallback exchange rate, ISO code, display name)."""
    live_rates = fetch_live_rates()
    if currency in CURRENCIES:
        base = dict(CURRENCIES[currency])
    else:
        code = currency.split()[0].strip().upper() if currency else "USD"
        base = {"symbol": f"{code} ", "rate": 1.0, "code": code, "name": code}

    code = base.get("code", "USD")
    is_live = False
    if code in live_rates and isinstance(live_rates[code], (int, float)) and live_rates[code] > 0:
        base["rate"] = float(live_rates[code])
        is_live = True
    base["is_live"] = is_live
    base["live_count"] = len(live_rates)
    return base


def convert_price(value: Optional[float], currency: str = "USD ($)") -> Optional[float]:
    """
    Converts a USD price value into the selected target currency as a raw numeric float.
    Never returns formatted strings.
    """
    if value is None:
        return None
    info = get_currency_info(currency)
    return round(float(value) * info["rate"], 4)


def format_price_display(value_conv: Optional[float], currency: str = "USD ($)", decimals: int = 2) -> str:
    """Formats an already-converted price into a display string for cards and summaries."""
    if value_conv is None or value_conv == 0:
        return "Free"
    info = get_currency_info(currency)
    return f"{info['symbol']}{value_conv:.{decimals}f}"


# -----------------------------------------------------------------------------
# PLATFORM KPIS & SYSTEM STATUS
# -----------------------------------------------------------------------------

@st.cache_data(ttl=120, show_spinner=False)
def get_kpis(currency: str = "USD ($)") -> Dict[str, Any]:
    """Retrieves live platform-wide KPIs with currency-converted average price."""
    raw_kpis = BackendService.get_kpi_metrics()
    info = get_currency_info(currency)
    avg_usd = float(raw_kpis.get('avg_input_price', 1.58))
    converted_avg = avg_usd * info["rate"]
    max_ctx = int(raw_kpis.get('max_context', 2000000))

    return {
        "total_models": int(raw_kpis.get('total_models', 100)),
        "active_models": int(raw_kpis.get('active_models', 100)),
        "total_providers": int(raw_kpis.get('total_providers', 9)),
        "avg_input_price_usd": avg_usd,
        "avg_input_price_converted": converted_avg,
        "avg_input_price_str": f"{info['symbol']}{converted_avg:.2f}",
        "max_context": max_ctx,
        "max_context_str": format_context(max_ctx),
        "total_benchmarks": int(raw_kpis.get('total_benchmarks', 1000)),
        "currency_symbol": info["symbol"]
    }


@st.cache_data(ttl=120, show_spinner=False)
def get_filter_options() -> Tuple[List[str], List[str], List[str]]:
    """Returns sorted provider names, countries, and available enterprise use cases."""
    providers, countries = BackendService.get_providers_and_countries()
    use_cases = BackendService.get_all_use_cases()
    return providers, countries, use_cases


# -----------------------------------------------------------------------------
# 1. MODELS DIRECTORY: get_models
# -----------------------------------------------------------------------------

def get_models(
    filters: Optional[Dict[str, Any]] = None,
    sort: str = "Cost: Low to High",
    currency: str = "USD ($)",
    algorithm: str = "merge"
) -> List[Dict[str, Any]]:
    """
    Retrieves, filters, and sorts foundation models.
    Returns dictionaries with raw numeric fields for dataframe column_config formatting.
    """
    filters = filters or {}
    raw_models = BackendService.get_all_models_for_catalog()
    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]

    q = (filters.get("q") or "").strip().lower()
    sel_providers = filters.get("providers") or []
    sel_countries = filters.get("countries") or []
    min_ctx = int(filters.get("min_ctx") or 0)
    raw_budget = filters.get("max_budget")
    if raw_budget is not None and float(raw_budget) > 0:
        max_budget_usd = float(raw_budget) / rate if rate > 0 else 999999.0
    else:
        max_budget_usd = 999999.0

    capabilities = filters.get("capabilities") or []
    free_only = bool(filters.get("free", False) or "Free" in capabilities)
    tool_only = bool(filters.get("tools", False) or "Tool Calling" in capabilities)
    reasoning_only = bool(filters.get("reasoning", False) or "Reasoning" in capabilities)
    vision_only = bool(filters.get("vision", False) or "Vision" in capabilities)
    image_gen_only = bool(filters.get("image_gen", False) or "Image Gen" in capabilities or "Image Generation" in capabilities)

    filtered = []
    for m in raw_models:
        v_name = (m.get("version_name") or "").lower()
        f_name = (m.get("family_name") or "").lower()
        p_name = (m.get("provider_name") or "").lower()

        # Multi-term, punctuation-resilient search
        if q:
            full_haystack = f"{v_name} {f_name} {p_name}"
            norm_haystack = full_haystack.replace("-", " ").replace(".", " ").replace("_", " ").replace("/", " ")
            norm_q = q.replace("-", " ").replace(".", " ").replace("_", " ").replace("/", " ")

            q_words = norm_q.split()
            direct_match = q in full_haystack or norm_q in norm_haystack
            token_match = bool(q_words and all(w in norm_haystack for w in q_words))

            if not (direct_match or token_match):
                continue

            # Rank direct version_name prefix matches first (e.g. 'd' -> DeepSeek, DBRX)
            norm_v_name = v_name.replace("-", " ").replace(".", " ").replace("_", " ").replace("/", " ")
            v_words = norm_v_name.split()
            if v_name.startswith(q) or norm_v_name.startswith(norm_q):
                search_rank = 0
            elif any(w.startswith(norm_q) for w in v_words):
                search_rank = 1
            elif p_name.startswith(q) or f_name.startswith(q):
                search_rank = 2
            elif q in v_name or norm_q in norm_v_name:
                search_rank = 3
            else:
                search_rank = 4
            m["_search_rank"] = search_rank
        else:
            m["_search_rank"] = 0

        if sel_providers and m["provider_name"] not in sel_providers:
            continue

        if sel_countries and m.get("headquarters_country") not in sel_countries:
            continue

        in_price_usd = float(m.get("input_price_per_1m_tokens") or 0.0)
        is_free = bool(m.get("is_free")) or in_price_usd == 0.0

        if free_only and not is_free:
            continue

        if not free_only and in_price_usd > max_budget_usd:
            continue

        ctx_len = int(m.get("context_length") or 0)
        if min_ctx > 0 and ctx_len < min_ctx:
            continue

        if tool_only and not bool(m.get("supports_tool_use")):
            continue

        if reasoning_only and not bool(m.get("supports_reasoning")):
            continue

        if vision_only and "image" not in (m.get("input_modalities") or "").lower():
            continue

        if image_gen_only and "image" not in (m.get("output_modalities") or "").lower():
            continue

        filtered.append(m)

    # In-memory sorting via DSA (Merge Sort / Quick Sort)
    sort_map = {
        "Cost: Low to High": ("price", "asc"),
        "Cost: High to Low": ("price", "desc"),
        "Input: Low to High": ("price", "asc"),
        "Input: High to Low": ("price", "desc"),
        "Context Window": ("context_length", "desc"),
        "Context: High to Low": ("context_length", "desc"),
        "Context: Low to High": ("context_length", "asc"),
        "Model Rating": ("avg_rating", "desc"),
        "Rating: High to Low": ("avg_rating", "desc"),
        "Rating: Low to High": ("avg_rating", "asc"),
        "Output: Low to High": ("output_price", "asc"),
        "Output: High to Low": ("output_price", "desc"),
        "Release Date": ("release_date", "desc"),
        "Model Name": ("name", "asc"),
        "Model Name: A to Z": ("name", "asc"),
        "Model Name: Z to A": ("name", "desc"),
        "AI Lab: A to Z": ("lab", "asc"),
        "AI Lab: Z to A": ("lab", "desc"),
    }
    field, direction = sort_map.get(sort, ("price", "asc"))
    algo = algorithm if algorithm in ("merge", "quick") else "merge"
    sorted_models = dsa_manager.sort_models(filtered, sort_by=field, order=direction, algorithm=algo)

    # If query is active, prioritize prefix matches first while preserving sort ties
    if q:
        sorted_models.sort(key=lambda x: x.get("_search_rank", 0))

    # Format into normalized rows with raw numeric types
    result = []
    for m in sorted_models:
        in_usd = float(m.get('input_price_per_1m_tokens') or 0.0)
        out_usd = float(m.get('output_price_per_1m_tokens') or 0.0)
        in_conv = round(in_usd * rate, 3)
        out_conv = round(out_usd * rate, 3)
        rating_val = float(m['avg_rating']) if m.get('avg_rating') is not None else None
        ctx = int(m.get("context_length") or 0)

        caps = []
        if m.get("supports_tool_use"):
            caps.append("Tools")
        if m.get("supports_reasoning"):
            caps.append("Reasoning")
        if "image" in (m.get("input_modalities") or "").lower():
            caps.append("Vision")
        if "image" in (m.get("output_modalities") or "").lower():
            caps.append("Image Gen")
        caps_str = " · ".join(caps) if caps else "—"

        c_code = format_country(m.get("headquarters_country"))

        result.append({
            "version_id": m["version_id"],
            "Model": m["version_name"],
            "Lab": f"{m['provider_name']} ({c_code})",
            "Context": ctx,
            "Input / 1M": in_conv,
            "Output / 1M": out_conv,
            "Rating": rating_val,
            "Capabilities": caps_str,
            "is_free": bool(m.get("is_free") or in_usd == 0.0),
            "provider_name": m["provider_name"],
            "headquarters_country": m.get("headquarters_country"),
            "family_name": m.get("family_name", ""),
            "max_output_tokens": int(m.get("max_output_tokens") or 0),
            "input_modalities": m.get("input_modalities", "text"),
            "release_date": str(m.get("release_date", ""))[:10],
            "description": m.get("description", ""),
            "input_price_usd": in_usd,
            "output_price_usd": out_usd,
            "supports_tool_use": bool(m.get("supports_tool_use")),
            "supports_reasoning": bool(m.get("supports_reasoning")),
        })

    return result


def autocomplete_suggestions(prefix: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Retrieves fast Trie prefix autocomplete suggestions."""
    if not prefix or not prefix.strip():
        return []
    if len(dsa_manager.autocomplete_trie) == 0:
        models = BackendService.get_all_models_for_catalog()
        if models:
            dsa_manager.build_autocomplete(models)
            dsa_manager.build_sorted_index(models)
    return dsa_manager.autocomplete(prefix.strip(), limit=limit)


def push_filter_state(session_id: str, state: Dict[str, Any]) -> None:
    """Pushes a filter snapshot onto the session filter Stack DSA."""
    dsa_manager.push_filter(session_id, state)


def undo_filter_state(session_id: str) -> Optional[Dict[str, Any]]:
    """Pops and returns the previous filter snapshot from the session Stack DSA."""
    return dsa_manager.undo_filter(session_id)


# -----------------------------------------------------------------------------
# 2. COMPARE MODELS: compare_models
# -----------------------------------------------------------------------------

def compare_models(
    model_ids: List[int],
    currency: str = "USD ($)",
    est_input_m: float = 10.0,
    est_output_m: float = 2.0
) -> Dict[str, Any]:
    """
    Compares 2 to 4 models side-by-side.
    Returns:
    - models_data: list of dicts for each model
    - spec_rows: list of dicts with each spec, values per model, and advantage/winner
    - monthly_costs: spend simulation for each model in active currency
    - winners: dict identifying cheapest, largest context, best rated
    - benchmark_chart_rows: normalized horizontal grouped bar chart rows
    """
    if not model_ids:
        model_ids = [1, 2]
    # Restrict to maximum 4 models per spec
    model_ids = model_ids[:4]

    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]
    sym = curr_info["symbol"]

    models_data = []
    for vid in model_ids:
        m = BackendService.get_model_deep_profile(vid)
        if not m:
            continue
        in_usd = float(m.get("input_price_per_1m_tokens") or 0.0)
        out_usd = float(m.get("output_price_per_1m_tokens") or 0.0)
        in_conv = round(in_usd * rate, 3)
        out_conv = round(out_usd * rate, 3)
        ctx = int(m.get("context_length") or 0)
        max_out = int(m.get("max_output_tokens") or 0)
        rate_val = float(m.get("avg_rating") or 0.0)
        rev_cnt = int(m.get("review_count") or 0)
        inc_cnt = int(m.get("incident_count") or 0)
        in_mod = str(m.get("input_modalities") or "text")
        out_mod = str(m.get("output_modalities") or "text")
        is_free_flag = bool(m.get("is_free") or (in_usd == 0 and out_usd == 0))
        has_free_flag = bool(m.get("has_free_tier") or is_free_flag)

        # Monthly spend simulation
        monthly_cost = (est_input_m * in_conv) + (est_output_m * out_conv)

        # Honest factual limitations
        lims: List[str] = []
        if not has_free_flag:
            lims.append("No free tier")
        if ctx > 0 and ctx < 64_000:
            lims.append(f"Smaller {format_context(ctx)} context")
        if not bool(m.get("supports_reasoning")):
            lims.append("No dedicated reasoning mode")
        if rev_cnt == 0:
            lims.append("No user reviews yet")
        if inc_cnt > 0:
            lims.append(f"{inc_cnt} logged incident(s)")

        raw_caps = m.get("capabilities")
        if raw_caps is None and hasattr(BackendService, "get_model_capabilities"):
            raw_caps = BackendService.get_model_capabilities(vid)
        cap_names = sorted({
            str(c.get("name") if isinstance(c, dict) else c or "").strip()
            for c in (raw_caps or [])
            if str(c.get("name") if isinstance(c, dict) else c or "").strip()
        })
        if not cap_names:
            if m.get("supports_tool_use"):
                cap_names.append("Tool Calling")
            if m.get("supports_reasoning"):
                cap_names.append("Reasoning")
            if "image" in in_mod.lower():
                cap_names.append("Vision")

        models_data.append({
            "version_id": vid,
            "version_name": m.get("version_name", f"Model {vid}"),
            "provider_name": m.get("provider_name", "Unknown"),
            "headquarters_country": format_country(m.get("headquarters_country")),
            "input_price_usd": in_usd,
            "output_price_usd": out_usd,
            "input_price_conv": in_conv,
            "output_price_conv": out_conv,
            "context_length": ctx,
            "max_output_tokens": max_out,
            "avg_rating": round(rate_val, 2) if rev_cnt > 0 else 0.0,
            "review_count": rev_cnt,
            "incident_count": inc_cnt,
            "input_modalities": in_mod,
            "output_modalities": out_mod,
            "is_free": is_free_flag,
            "has_free_tier": has_free_flag,
            "supports_tool_use": bool(m.get("supports_tool_use")),
            "supports_reasoning": bool(m.get("supports_reasoning")),
            "supports_vision": "image" in in_mod.lower(),
            "capabilities": cap_names,
            "monthly_cost": monthly_cost,
            "limitations": lims,
        })

    if not models_data:
        return {}

    # Identify winners honestly
    cheapest = min(models_data, key=lambda x: x["monthly_cost"])
    largest_ctx = max(models_data, key=lambda x: x["context_length"])
    rated_models = [x for x in models_data if x["review_count"] > 0]
    best_rated = max(rated_models, key=lambda x: x["avg_rating"]) if rated_models else None

    winners = {
        "cheapest": cheapest["version_name"],
        "cheapest_cost": cheapest["monthly_cost"],
        "largest_ctx": largest_ctx["version_name"],
        "largest_ctx_val": largest_ctx["context_length"],
        "best_rated": best_rated["version_name"] if best_rated else "No reviews yet",
        "best_rated_val": best_rated["avg_rating"] if best_rated else 0.0,
    }

    # Best values for highlighting
    min_in = min(m["input_price_conv"] for m in models_data)
    min_out = min(m["output_price_conv"] for m in models_data)
    max_c = max(m["context_length"] for m in models_data)
    max_o = max(m["max_output_tokens"] for m in models_data)
    max_r = max((m["avg_rating"] for m in rated_models), default=None)

    # Build side-by-side spec rows
    spec_rows = []

    def make_row(spec_name, getter_fn, best_val=None, is_min=False):
        row = {"Specification": spec_name}
        vals = [getter_fn(m) for m in models_data]
        for m, v in zip(models_data, vals):
            row[m["version_name"]] = v
        # Determine advantage
        if best_val is not None:
            best_models = [m["version_name"] for m in models_data if getter_fn(m) == best_val]
            row["Best"] = ", ".join(best_models) if len(best_models) < len(models_data) else "Tie"
        else:
            row["Best"] = "—"
        return row

    spec_rows.append(make_row("Provider / Lab", lambda m: f"{m['provider_name']} ({m['headquarters_country']})"))
    spec_rows.append(make_row(f"Input Price / 1M ({sym})", lambda m: f"{sym}{m['input_price_conv']:.3f}", best_val=f"{sym}{min_in:.3f}"))
    spec_rows.append(make_row(f"Output Price / 1M ({sym})", lambda m: f"{sym}{m['output_price_conv']:.3f}", best_val=f"{sym}{min_out:.3f}"))
    spec_rows.append(make_row("Context Window", lambda m: f"{format_context(m['context_length'])} Tokens", best_val=f"{format_context(max_c)} Tokens"))
    spec_rows.append(make_row("Max Output Tokens", lambda m: f"{format_context(m['max_output_tokens'])} Tokens", best_val=f"{format_context(max_o)} Tokens"))
    spec_rows.append(make_row("Multimodal Input", lambda m: str(m["input_modalities"]).upper()))
    spec_rows.append(make_row("Tool Calling", lambda m: "Supported" if m['supports_tool_use'] else "No"))
    spec_rows.append(make_row("Step Reasoning (CoT)", lambda m: "Supported" if m['supports_reasoning'] else "No"))
    spec_rows.append(make_row("Rating", lambda m: f"★ {m['avg_rating']:.2f} ({m['review_count']})" if m['review_count'] > 0 else "No reviews yet", best_val=f"★ {max_r:.2f}" if max_r is not None else None))

    # Benchmark comparisons for horizontal grouped bar chart (only include actual scores, never fabricate 0.0%)
    all_scores = {}
    for m in models_data:
        m_benchs = BackendService.get_model_benchmarks(m["version_id"]) or []
        all_scores[m["version_name"]] = {b.get("benchmark_name") or b.get("benchmark", "Unknown"): b for b in m_benchs}

    all_benchmark_names = sorted(list({bname for sdict in all_scores.values() for bname in sdict}))

    chart_rows = []
    coding_leaders: Dict[str, float] = {}
    for bname in all_benchmark_names:
        for idx, m in enumerate(models_data):
            info = all_scores.get(m["version_name"], {}).get(bname)
            if not info or info.get("score") is None:
                continue
            max_s = float(info.get("max_score") or 100.0)
            raw_s = float(info.get("score") or 0.0)
            pct = round((raw_s / max_s) * 100.0, 1) if max_s > 0 else 0.0
            disp_s = f"{raw_s:.1f} Elo" if "Elo" in bname else f"{raw_s:.1f}%"
            src = str(info.get("source") or "")
            prov = "Official" if "Official" in src else "Seeded Sample"
            chart_rows.append({
                "Benchmark": bname,
                "Model": m["version_name"],
                "Score_Pct": pct,
                "Raw_Score": raw_s,
                "Display_Score": disp_s,
                "Provenance": prov,
                "Model_Index": idx
            })
            if str(info.get("category") or "").lower() == "coding":
                coding_leaders[m["version_name"]] = max(coding_leaders.get(m["version_name"], 0.0), pct)

    # Compute benchmark + capability + balanced winner across all compared models
    bench_scores_by_model: Dict[str, List[float]] = {m["version_name"]: [] for m in models_data}
    for cr in chart_rows:
        bench_scores_by_model.setdefault(cr["Model"], []).append(float(cr["Score_Pct"]))
    avg_bench_by_model = {
        nm: (sum(vals) / len(vals) if vals else 0.0)
        for nm, vals in bench_scores_by_model.items()
    }
    bench_leader_name = max(avg_bench_by_model, key=lambda k: avg_bench_by_model[k]) if any(avg_bench_by_model.values()) else largest_ctx["version_name"]
    bench_leader_score = round(avg_bench_by_model.get(bench_leader_name, 0.0), 1)

    max_cost_val = max(float(m["monthly_cost"]) for m in models_data) or 1.0
    max_ctx_val = max(int(m["context_length"] or 0) for m in models_data) or 1
    balanced_scores: Dict[str, float] = {}
    for m in models_data:
        nm = m["version_name"]
        b_norm = avg_bench_by_model.get(nm, 0.0) / 100.0
        cap_norm = (
            (1.0 if m.get("supports_tool_use") else 0.0)
            + (1.0 if m.get("supports_reasoning") else 0.0)
            + (1.0 if m.get("supports_vision") else 0.0)
        ) / 3.0
        ctx_norm = (int(m.get("context_length") or 0) / max_ctx_val)
        cost_eff = 1.0 - (float(m["monthly_cost"]) / max_cost_val) if max_cost_val > 0 else 1.0
        balanced_scores[nm] = (0.45 * b_norm) + (0.25 * cap_norm) + (0.15 * ctx_norm) + (0.15 * cost_eff)
    balanced_winner_name = max(balanced_scores, key=lambda k: balanced_scores[k])

    winners["bench_leader"] = bench_leader_name
    winners["bench_leader_score"] = bench_leader_score
    winners["balanced_winner"] = balanced_winner_name

    for m in models_data:
        m["avg_benchmark"] = round(avg_bench_by_model.get(m["version_name"], 0.0), 1)

    # Transparent "Which Model Should You Choose?" guidance
    choice_guidance: List[str] = []
    if bench_leader_score > 0 and bench_leader_name != cheapest["version_name"]:
        choice_guidance.append(
            f"**Best overall capability & benchmark quality:** Choose **{bench_leader_name}** "
            f"(avg {bench_leader_score:.1f}% across shared benchmarks) when accuracy and coding/reasoning quality matter most."
        )
    choice_guidance.append(
        f"**Lowest estimated cost ({sym}{cheapest['monthly_cost']:,.2f}/mo):** Choose **{cheapest['version_name']}** "
        f"({sym}{cheapest['input_price_conv']:.3f}/1M in, {sym}{cheapest['output_price_conv']:.3f}/1M out) "
        f"for the lowest spend under your {est_input_m:g}M input / {est_output_m:g}M output estimate."
    )
    if len({m["context_length"] for m in models_data}) > 1:
        choice_guidance.append(
            f"**Largest reading memory ({format_context(largest_ctx['context_length'])} tokens):** Choose **{largest_ctx['version_name']}** "
            f"when working with longer documents, books, or codebases."
        )
    # Find shared coding/general benchmark leader honestly
    for bname in ("SWE-bench Verified", "HumanEval", "LiveCodeBench", "MMLU", "GPQA Diamond", "MATH"):
        shared = [(m["version_name"], all_scores.get(m["version_name"], {}).get(bname)) for m in models_data]
        scored = [(name, float(inf["score"]), str(inf.get("source") or "")) for name, inf in shared if inf and inf.get("score") is not None]
        if len(scored) >= 2:
            top_name, top_val, top_src = max(scored, key=lambda x: x[1])
            src_tag = "Official" if "Official" in top_src else "Seeded Sample"
            choice_guidance.append(
                f"**Higher {bname} score ({top_val:.1f}% · {src_tag}):** **{top_name}** leads among the compared models that have verified {bname} results."
            )
            break
    reasoning_models = [m["version_name"] for m in models_data if m["supports_reasoning"]]
    if reasoning_models and len(reasoning_models) < len(models_data):
        choice_guidance.append(f"**Step-by-step reasoning support:** Only **{', '.join(reasoning_models)}** include dedicated reasoning support.")

    return {
        "models_data": models_data,
        "spec_rows": spec_rows,
        "winners": winners,
        "benchmark_chart_rows": chart_rows,
        "currency_symbol": sym,
        "choice_guidance": choice_guidance,
    }


# -----------------------------------------------------------------------------
# 3. PERFORMANCE LEADERBOARDS: get_leaderboard & get_benchmarks
# -----------------------------------------------------------------------------

def get_benchmark_suites() -> List[Dict[str, Any]]:
    """Returns all verified benchmark suites."""
    return BackendService.get_all_benchmark_suites()


def get_benchmarks(
    model_ids: Optional[List[int]] = None,
    suite_id: Optional[int] = None,
    currency: str = "USD ($)"
) -> Any:
    """Retrieves benchmark scores for specified models or suite."""
    if suite_id is not None:
        return BackendService.get_leaderboard_for_suite(suite_id)
    if model_ids:
        res = {}
        for mid in model_ids:
            res[mid] = BackendService.get_model_benchmarks(mid)
        return res
    return BackendService.get_all_benchmark_suites()


def get_leaderboard(
    metric: str = "score",
    filters: Optional[Dict[str, Any]] = None,
    currency: str = "USD ($)"
) -> List[Dict[str, Any]]:
    """
    Returns ranked leaderboard data for:
    - metric="score": Benchmark suite evaluation scores (normalized % scaled to TOP score)
    - metric="cost": Ingestion price leaderboard (lowest first)
    - metric="context": Context capacity leaderboard (highest first)
    - metric="rating": Developer satisfaction leaderboard (highest first)
    """
    filters = filters or {}
    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]

    rows = []

    if metric == "score":
        suite_id = int(filters.get("suite_id") or 1)
        lab_filter = filters.get("labs") or []
        reasoning_only = bool(filters.get("reasoning_only", False))
        verified_only = bool(filters.get("verified_only", False))
        cap_filter = str(filters.get("capability") or "All")
        max_price_conv = filters.get("max_price")
        max_price_usd = (float(max_price_conv) / rate) if (max_price_conv is not None and float(max_price_conv) > 0 and rate > 0) else None

        board_records = BackendService.get_leaderboard_for_suite(suite_id, limit=250)
        if not board_records:
            return []

        # Find top score for scaling (best = 100%)
        valid_scores = [float(r.get("score") or 0.0) for r in board_records]
        top_score = max(valid_scores) if valid_scores else 100.0
        if top_score <= 0:
            top_score = 100.0

        rank = 1
        for r in board_records:
            if lab_filter and r["provider_name"] not in lab_filter:
                continue
            if reasoning_only and not bool(r.get("supports_reasoning")):
                continue
            src_str = str(r.get("source") or "")
            is_official = "Official" in src_str
            if verified_only and not is_official:
                continue
            if cap_filter == "Tool Calling" and not bool(r.get("supports_tool_use")):
                continue
            if cap_filter == "Vision" and "image" not in str(r.get("input_modalities") or "").lower():
                continue

            sc = float(r.get("score") or 0.0)
            in_p_usd = r.get("price_per_1m") if r.get("price_per_1m") is not None else r.get("input_price_per_1m_tokens")
            if max_price_usd is not None and in_p_usd is not None and float(in_p_usd) > max_price_usd:
                continue
            in_p_conv = round(float(in_p_usd) * rate, 3) if in_p_usd is not None else 0.0

            # Scale to top score (best = 100%)
            rel_score = round(min(100.0, (sc / top_score) * 100.0), 1)

            # Rank label with special medal styling identifier
            rank_label = f"#{rank}"
            if rank == 1:
                rank_style = "gold"
            elif rank in (2, 3):
                rank_style = "silver"
            else:
                rank_style = "plain"

            eval_date = str(r.get("evaluated_date") or "")[:10] or "Not recorded"
            rows.append({
                "Rank": rank_label,
                "Rank_Style": rank_style,
                "Model": r["version_name"],
                "Lab": r["provider_name"],
                "Score": sc,
                "Relative Score": rel_score,
                "Price": in_p_conv,
                "Evaluation Date": eval_date,
                "Source": src_str or "Not recorded",
                "Provenance": "Official" if is_official else "Seeded Sample",
                "version_id": r["version_id"]
            })
            rank += 1
            if len(rows) >= 50:
                break

    elif metric == "cost":
        cat_models = BackendService.get_all_models_for_catalog()
        sorted_models = sorted(cat_models, key=lambda x: (x.get("input_price_per_1m_tokens") or 999.0))[:25]
        for i, m in enumerate(sorted_models):
            in_usd = float(m.get("input_price_per_1m_tokens") or 0.0)
            out_usd = float(m.get("output_price_per_1m_tokens") or 0.0)
            rank_style = "gold" if i == 0 else ("silver" if i in (1, 2) else "plain")
            rows.append({
                "Rank": f"#{i+1}",
                "Rank_Style": rank_style,
                "Model": m["version_name"],
                "Lab": m["provider_name"],
                "Input / 1M": round(in_usd * rate, 3),
                "Output / 1M": round(out_usd * rate, 3),
                "Context": int(m.get("context_length") or 0),
                "version_id": m["version_id"]
            })

    elif metric == "context":
        cat_models = BackendService.get_all_models_for_catalog()
        sorted_models = sorted(cat_models, key=lambda x: (x.get("context_length") or 0), reverse=True)[:25]
        for i, m in enumerate(sorted_models):
            in_usd = float(m.get("input_price_per_1m_tokens") or 0.0)
            rank_style = "gold" if i == 0 else ("silver" if i in (1, 2) else "plain")
            rows.append({
                "Rank": f"#{i+1}",
                "Rank_Style": rank_style,
                "Model": m["version_name"],
                "Lab": m["provider_name"],
                "Context Window": int(m.get("context_length") or 0),
                "Max Output": int(m.get("max_output_tokens") or 0),
                "Input / 1M": round(in_usd * rate, 3),
                "version_id": m["version_id"]
            })

    elif metric == "rating":
        cat_models = BackendService.get_all_models_for_catalog()
        sorted_models = sorted(cat_models, key=lambda x: (x.get("avg_rating") or 0.0), reverse=True)[:25]
        for i, m in enumerate(sorted_models):
            in_usd = float(m.get("input_price_per_1m_tokens") or 0.0)
            rank_style = "gold" if i == 0 else ("silver" if i in (1, 2) else "plain")
            rows.append({
                "Rank": f"#{i+1}",
                "Rank_Style": rank_style,
                "Model": m["version_name"],
                "Lab": m["provider_name"],
                "Rating": round(float(m.get("avg_rating") or 0.0), 2),
                "Input / 1M": round(in_usd * rate, 3),
                "Context": int(m.get("context_length") or 0),
                "version_id": m["version_id"]
            })

    return rows


def get_value_rankings(
    suite_id: int = 1,
    labs: Optional[List[str]] = None,
    max_price: Optional[float] = None,
    reasoning_only: bool = False,
    verified_only: bool = False,
    capability: str = "All",
    est_input_m: float = 5.0,
    est_output_m: float = 1.5,
    currency: str = "USD ($)",
) -> Dict[str, Any]:
    """
    Computes transparent Value-for-Money rankings within ONE comparable benchmark suite.
    Documented Formula:
      Value Index = Normalized_Benchmark_% / max(USD_Input_per_1M + USD_Output_per_1M, 0.05)
    Only evaluates models with verified scores in the selected suite; never cross-mixes suites.
    """
    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]
    sym = curr_info["symbol"]

    suites = {int(s["benchmark_id"]): s for s in (BackendService.get_all_benchmark_suites() or [])}
    suite_meta = suites.get(int(suite_id)) or {"name": f"Suite #{suite_id}", "max_score": 100.0, "category": "general"}
    records = BackendService.get_leaderboard_for_suite(int(suite_id), limit=250) or []

    max_price_usd = (float(max_price) / rate) if (max_price is not None and float(max_price) > 0 and rate > 0) else None
    ranked: List[Dict[str, Any]] = []

    for r in records:
        if labs and r["provider_name"] not in labs:
            continue
        if reasoning_only and not bool(r.get("supports_reasoning")):
            continue
        src = str(r.get("source") or "")
        is_off = "Official" in src
        if verified_only and not is_off:
            continue
        if capability == "Tool Calling" and not bool(r.get("supports_tool_use")):
            continue
        if capability == "Vision" and "image" not in str(r.get("input_modalities") or "").lower():
            continue

        in_usd = float(r.get("input_price_per_1m_tokens") or 0.0)
        out_usd = float(r.get("output_price_per_1m_tokens") or 0.0)
        if max_price_usd is not None and in_usd > max_price_usd:
            continue

        pct_score = float(r.get("pct_score") or 0.0)
        combined_usd = in_usd + out_usd
        # Documented value floor of $0.05/1M prevents division by zero on free tiers while still ranking free tiers top
        value_index = round(pct_score / max(combined_usd, 0.05), 1)
        in_conv = round(in_usd * rate, 3)
        out_conv = round(out_usd * rate, 3)
        est_mo = round((est_input_m * in_conv) + (est_output_m * out_conv), 2)

        ranked.append({
            "version_id": r["version_id"],
            "Model": r["version_name"],
            "Lab": r["provider_name"],
            "Score": float(r.get("score") or 0.0),
            "Normalized %": round(pct_score, 1),
            f"Input / 1M ({sym})": in_conv,
            f"Output / 1M ({sym})": out_conv,
            f"Est. Monthly ({sym})": est_mo,
            "Value Index": value_index,
            "Tier": "Free" if combined_usd == 0 else "Paid",
            "Provenance": "Official" if is_off else "Seeded Sample",
            "Evaluation Date": str(r.get("evaluated_date") or "")[:10] or "Not recorded",
        })

    ranked.sort(key=lambda x: (-x["Value Index"], -x["Normalized %"], x[f"Est. Monthly ({sym})"]))
    for i, item in enumerate(ranked):
        item["Rank"] = f"#{i + 1}"

    return {
        "rows": ranked,
        "suite_meta": suite_meta,
        "formula": "Value Index = Suite Normalized Score (%) ÷ max(Input_USD/1M + Output_USD/1M, $0.05 floor)",
        "assumptions": f"Monthly spend assumes {est_input_m:g}M input + {est_output_m:g}M output tokens in {currency}. Models with $0 pricing use a $0.05/1M floor so free tiers do not divide by zero.",
        "limitations": f"Compares ONLY the {len(ranked)} model(s) that have scores in {suite_meta.get('name')}. Models lacking scores in this suite are omitted rather than estimated.",
    }


# -----------------------------------------------------------------------------
# 4. DEEP MODEL PROFILE: get_model
# -----------------------------------------------------------------------------

@st.cache_data(ttl=120, show_spinner=False)
def get_model_selection_list() -> List[Dict[str, Any]]:
    """Returns dropdown options for selecting models."""
    return BackendService.get_model_selection_list()


def get_model(model_id: int, currency: str = "USD ($)") -> Optional[Dict[str, Any]]:
    """
    Fetches full specifications, capabilities, pricing history, benchmarks,
    reviews, and operational incidents for a single model.
    All prices converted into the selected currency.
    """
    profile = BackendService.get_model_deep_profile(model_id)
    if not profile:
        return None

    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]

    caps = BackendService.get_model_capabilities(model_id)
    pricing_raw = BackendService.get_model_pricing_history(model_id)
    benchmarks = BackendService.get_model_benchmarks(model_id)
    use_cases = BackendService.get_model_use_cases(model_id)
    reviews = BackendService.get_model_reviews(model_id)
    incidents = BackendService.get_model_incidents(model_id)
    api_gateway = BackendService.get_model_api_gateway(model_id)

    pricing_history = []
    n_ph = len(pricing_raw)
    for idx, r in enumerate(pricing_raw):
        in_usd = float(r.get("input_price_per_1m_tokens") or 0.0)
        out_usd = float(r.get("output_price_per_1m_tokens") or 0.0)

        # Compute % change compared to the chronologically older snapshot (next row since sorted DESC)
        in_chg = "Initial"
        out_chg = "Initial"
        if idx + 1 < n_ph:
            prev_in = float(pricing_raw[idx + 1].get("input_price_per_1m_tokens") or 0.0)
            prev_out = float(pricing_raw[idx + 1].get("output_price_per_1m_tokens") or 0.0)
            if prev_in > 0:
                pct_in = ((in_usd - prev_in) / prev_in) * 100.0
                in_chg = f"{pct_in:+.1f}%"
            elif in_usd > 0:
                in_chg = "Paid"
            else:
                in_chg = "0.0%"
            if prev_out > 0:
                pct_out = ((out_usd - prev_out) / prev_out) * 100.0
                out_chg = f"{pct_out:+.1f}%"
            elif out_usd > 0:
                out_chg = "Paid"
            else:
                out_chg = "0.0%"

        pricing_history.append({
            "Status": "Current" if idx == 0 else "Previous",
            "Effective Date": str(r.get("effective_date", ""))[:10],
            "Input / 1M": round(in_usd * rate, 4),
            "Output / 1M": round(out_usd * rate, 4),
            "Input Change": in_chg,
            "Output Change": out_chg,
            "Input (USD Base)": round(in_usd, 4),
            "Output (USD Base)": round(out_usd, 4),
        })

    in_price_usd = float(profile.get("input_price_per_1m_tokens") or 0.0)
    out_price_usd = float(profile.get("output_price_per_1m_tokens") or 0.0)
    in_price_conv = round(in_price_usd * rate, 3)
    out_price_conv = round(out_price_usd * rate, 3)

    return {
        "profile": profile,
        "input_price_converted": in_price_conv,
        "output_price_converted": out_price_conv,
        "currency_symbol": curr_info["symbol"],
        "capabilities": caps,
        "pricing_history": pricing_history,
        "benchmarks": benchmarks,
        "use_cases": use_cases,
        "reviews": reviews,
        "incidents": incidents,
        "api_gateway": api_gateway
    }


def add_recent_view(session_id: str, version_id: int, version_name: str) -> None:
    """Enqueues model to Circular Queue DSA for recent browsing tracking."""
    dsa_manager.add_recent_view(session_id, {"version_id": version_id, "version_name": version_name})


def get_recent_views(session_id: str) -> List[Dict[str, Any]]:
    """Retrieves recent models from Circular Queue DSA."""
    return dsa_manager.get_recently_viewed(session_id)


# -----------------------------------------------------------------------------
# 5. SMART COST & TASK MATCHER: get_recommendations
# -----------------------------------------------------------------------------

def get_recommendations(
    use_case: str,
    budget_cap: float,
    min_context: int,
    currency: str = "USD ($)",
    required_capabilities: Optional[List[str]] = None,
    est_input_m: float = 5.0,
    est_output_m: float = 1.5,
) -> List[Dict[str, Any]]:
    """
    Executes constraint-based matching using stored procedure sp_recommend_model
    and enriches each match with verified pricing estimates, capabilities,
    benchmark provenance (Official vs Seeded Sample), and transparent match reasons.
    """
    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]
    budget_cap_usd = budget_cap / rate if rate > 0 else budget_cap

    raw_matches = BackendService.get_model_recommendations(use_case, budget_cap_usd, min_context)
    catalog_by_id = {m.get("version_id"): m for m in BackendService.get_all_models_for_catalog()}
    top_bench_map = BackendService.get_top_benchmarks_map()
    notes_map = BackendService.get_use_case_notes_map(use_case)
    req_caps = set(required_capabilities or [])

    results = []

    for m in raw_matches:
        vid = m.get("version_id")
        cat = catalog_by_id.get(vid, {})

        # Extract authentic capabilities
        caps: List[str] = []
        if cat.get("supports_tool_use"):
            caps.append("Tool Calling")
        if cat.get("supports_reasoning"):
            caps.append("Reasoning")
        in_mod = str(cat.get("input_modalities") or "")
        out_mod = str(cat.get("output_modalities") or "")
        if "image" in in_mod.lower():
            caps.append("Vision")
        if "image" in out_mod.lower():
            caps.append("Image Gen")
        if cat.get("is_free") or cat.get("has_free_tier"):
            caps.append("Free")

        # Apply optional user requirement filters transparently
        if "Tool Calling" in req_caps and "Tool Calling" not in caps:
            continue
        if "Reasoning" in req_caps and "Reasoning" not in caps:
            continue
        if "Vision" in req_caps and "Vision" not in caps:
            continue
        if "Image Gen" in req_caps and "Image Gen" not in caps:
            continue
        if "Free Only" in req_caps and "Free" not in caps:
            continue

        in_val = m.get("input_price_per_1m_tokens") or m.get("input_price") or 0.0
        out_val = m.get("output_price_per_1m_tokens") or m.get("output_price") or 0.0
        suitability = float(m.get("suitability_score") or 0.0)
        in_conv = round(float(in_val) * rate, 3)
        out_conv = round(float(out_val) * rate, 3)
        ctx_len = int(m.get("context_length") or 0)
        est_monthly = round((float(est_input_m) * in_conv) + (float(est_output_m) * out_conv), 2)

        tb = top_bench_map.get(vid)
        if tb:
            max_s = tb["max_score"]
            score_fmt = f"{tb['score']:.0f}" if max_s > 100 else f"{tb['score']:.1f}"
            top_bench_str = f"{tb['benchmark_name']}: {score_fmt} / {max_s:.0f}"
            bench_official = bool(tb["is_official"])
            bench_prov = "Official" if bench_official else "Seeded Sample"
        else:
            top_bench_str = "Not benchmarked yet"
            bench_official = False
            bench_prov = "Unavailable"

        avg_rating = float(cat.get("avg_rating") or 0.0)
        uc_note = notes_map.get(vid, "")

        # Compose transparent, factual match explanation (zero invented claims)
        reasons = [f"{int(round(suitability * 100))}% match for {use_case}"]
        if in_conv == 0 and out_conv == 0:
            reasons.append("free usage tier")
        elif budget_cap > 0:
            reasons.append("within your price limit")
        if ctx_len >= 128_000:
            reasons.append(f"large {format_context(ctx_len)} reading window")
        elif ctx_len > 0:
            reasons.append(f"{format_context(ctx_len)} reading window")
        if uc_note:
            reasons.append(uc_note)

        results.append({
            "version_id": vid,
            "Model": m.get("version_name"),
            "Provider": m.get("provider_name"),
            "Input / 1M": in_conv,
            "Output / 1M": out_conv,
            "Estimated Monthly Cost": est_monthly,
            "Context": ctx_len,
            "Suitability Score": suitability,
            "Capabilities": caps,
            "Avg Rating": round(avg_rating, 2) if avg_rating > 0 else None,
            "Top Benchmark": top_bench_str,
            "Benchmark Official": bench_official,
            "Benchmark Provenance": bench_prov,
            "Use Case Note": uc_note,
            "Match Reason": " · ".join(reasons),
            "Is Free": bool(in_conv == 0 and out_conv == 0),
            "Has Free Tier": bool(cat.get("has_free_tier") or (in_conv == 0 and out_conv == 0)),
        })

    # Sort candidates by suitability score DESC, then cost ASC
    results.sort(key=lambda x: (-x["Suitability Score"], x["Input / 1M"]))

    # Tag top recommendation as "Best Value"
    if results:
        results[0]["is_best_value"] = True

    return results


def discover_models(
    intended_task: str,
    budget_currency: str = "USD ($)",
    monthly_budget: Optional[float] = None,
    max_price_per_1m: Optional[float] = None,
    min_context_tokens: int = 0,
    required_capabilities: Optional[List[str]] = None,
    reasoning_required: bool = False,
    priority: str = "balanced",
    daily_requests: int = 100,
    avg_input_tokens: int = 1500,
    avg_output_tokens: int = 500,
    search_keywords: Optional[List[str]] = None,
    suggested_model_names: Optional[List[str]] = None,
    limit: int = 5,
) -> Dict[str, Any]:
    """
    Intelligent Discovery Engine grounded 100% in the real 209-model database.
    Uses get_recommendations() + verified benchmark scores, pricing, context limits,
    and factual advantages/limitations — zero fabricated metrics.
    """
    curr_info = get_currency_info(budget_currency)
    rate = curr_info["rate"]
    sym = curr_info["symbol"]

    est_in_m = (max(1, int(daily_requests)) * 30 * max(1, int(avg_input_tokens))) / 1_000_000.0
    est_out_m = (max(1, int(daily_requests)) * 30 * max(1, int(avg_output_tokens))) / 1_000_000.0

    req_caps = list(required_capabilities or [])
    if reasoning_required and "Reasoning" not in req_caps:
        req_caps.append("Reasoning")

    # Determine budget cap per 1M tokens for the SQL stored procedure query
    is_free_search = (monthly_budget is not None and monthly_budget <= 0) or ("Free Only" in req_caps)
    if max_price_per_1m is not None and not is_free_search:
        proc_budget = float(max_price_per_1m)
    elif is_free_search:
        # Allow free-tier (paid after quota) models to be fetched too; filtered cleanly below
        proc_budget = float(round(50.0 * rate, 2))
    elif monthly_budget is not None:
        eff_w = max(est_in_m + 2.5 * est_out_m, 0.5)
        proc_budget = round(min(max(monthly_budget / eff_w, 0.5), 50.0 * rate), 2)
    else:
        proc_budget = float(round(25.0 * rate, 2))

    # First query stored-procedure-backed recommendations
    candidates = get_recommendations(
        use_case=intended_task,
        budget_cap=proc_budget,
        min_context=int(min_context_tokens or 0),
        currency=budget_currency,
        required_capabilities=req_caps,
        est_input_m=est_in_m,
        est_output_m=est_out_m,
    )

    # Filter strictly against monthly budget ceiling if user set an explicit monthly budget
    if is_free_search:
        tight = [
            c for c in candidates
            if c.get("Is Free") or c.get("Has Free Tier") or float(c.get("Estimated Monthly Cost") or 0.0) <= 0.0
        ]
        if tight:
            candidates = tight
        else:
            candidates = []
    elif monthly_budget is not None:
        tight = [c for c in candidates if float(c.get("Estimated Monthly Cost") or 0.0) <= float(monthly_budget)]
        if tight:
            candidates = tight
        else:
            for c in candidates:
                c["fits_budget"] = False

    # Catalog fallback when strict use_case + free/budget leaves 0 candidates (e.g. free study models)
    all_cat_list = BackendService.get_all_models_for_catalog() or []
    all_cat = {m.get("version_id"): m for m in all_cat_list}
    if not candidates:
        top_bench_map = BackendService.get_top_benchmarks_map()
        for cat in all_cat_list:
            vid = cat.get("version_id")
            in_usd = float(cat.get("input_price_per_1m_tokens") or 0.0)
            out_usd = float(cat.get("output_price_per_1m_tokens") or 0.0)
            is_f = bool(cat.get("is_free") or (in_usd == 0.0 and out_usd == 0.0))
            has_ft = bool(cat.get("has_free_tier") or is_f)
            if is_free_search and not (is_f or has_ft):
                continue
            ctx_len = int(cat.get("context_length") or 0)
            if min_context_tokens and ctx_len < int(min_context_tokens):
                continue
            caps = []
            if cat.get("supports_tool_use"):
                caps.append("Tool Calling")
            if cat.get("supports_reasoning"):
                caps.append("Reasoning")
            if "image" in str(cat.get("input_modalities") or "").lower():
                caps.append("Vision")
            if "image" in str(cat.get("output_modalities") or "").lower():
                caps.append("Image Gen")
            if is_f or has_ft:
                caps.append("Free")
            if "Tool Calling" in req_caps and "Tool Calling" not in caps:
                continue
            if "Reasoning" in req_caps and "Reasoning" not in caps:
                continue
            if "Vision" in req_caps and "Vision" not in caps:
                continue
            if "Image Gen" in req_caps and "Image Gen" not in caps:
                continue
            in_conv = round(in_usd * rate, 3)
            out_conv = round(out_usd * rate, 3)
            est_mo = round((est_in_m * in_conv) + (est_out_m * out_conv), 2)
            if monthly_budget is not None and monthly_budget > 0 and est_mo > float(monthly_budget):
                continue
            tb = top_bench_map.get(vid)
            if tb:
                max_s = tb["max_score"]
                score_fmt = f"{tb['score']:.0f}" if max_s > 100 else f"{tb['score']:.1f}"
                top_bench_str = f"{tb['benchmark_name']}: {score_fmt} / {max_s:.0f}"
                bench_official = bool(tb["is_official"])
                bench_prov = "Official" if bench_official else "Seeded Sample"
            else:
                top_bench_str = "Not benchmarked yet"
                bench_official = False
                bench_prov = "Unavailable"
            avg_r = float(cat.get("avg_rating") or 0.0)
            suit = 0.85 if is_f else 0.78
            if ctx_len >= 128_000:
                suit = min(0.95, suit + 0.05)
            reason_parts = [
                "100% free model in registry" if is_f else "free tier available (paid after quota)",
                f"{format_context(ctx_len)} reading window" if ctx_len > 0 else "general context",
            ]
            candidates.append({
                "version_id": vid,
                "Model": cat.get("version_name"),
                "Provider": cat.get("provider_name"),
                "Input / 1M": in_conv,
                "Output / 1M": out_conv,
                "Estimated Monthly Cost": est_mo,
                "Context": ctx_len,
                "Suitability Score": suit,
                "Capabilities": caps,
                "Avg Rating": round(avg_r, 2) if avg_r > 0 else None,
                "Top Benchmark": top_bench_str,
                "Benchmark Official": bench_official,
                "Benchmark Provenance": bench_prov,
                "Use Case Note": "",
                "Match Reason": " · ".join(reason_parts),
                "Is Free": is_f,
                "Has Free Tier": has_ft,
            })

    # Load verified incidents & cross-check any Gemini-suggested model names against our real DB
    incidents_raw = BackendService.get_all_recent_incidents(limit=200) or []
    inc_by_model: Dict[str, int] = {}
    for inc in incidents_raw:
        vn = str(inc.get("version_name") or "")
        if vn:
            inc_by_model[vn] = inc_by_model.get(vn, 0) + 1

    suggested_vids: set = set()
    not_in_db_models: List[str] = []
    if suggested_model_names:
        top_bench_map_s = BackendService.get_top_benchmarks_map()
        existing_vids = {c.get("version_id") for c in candidates}
        for raw_name in suggested_model_names:
            q_norm = re.sub(r"[^a-z0-9]+", " ", str(raw_name).lower()).strip()
            if not q_norm:
                continue
            matched_cat = None
            for cat in all_cat_list:
                vn_norm = re.sub(r"[^a-z0-9]+", " ", str(cat.get("version_name") or "").lower()).strip()
                ext_norm = re.sub(r"[^a-z0-9]+", " ", str(cat.get("external_id") or "").lower()).strip()
                if q_norm == vn_norm or q_norm == ext_norm or (len(q_norm) >= 4 and (q_norm in vn_norm or vn_norm in q_norm)):
                    matched_cat = cat
                    break
            if not matched_cat:
                not_in_db_models.append(str(raw_name))
                continue
            m_vid = matched_cat.get("version_id")
            suggested_vids.add(m_vid)
            if m_vid not in existing_vids:
                in_usd = float(matched_cat.get("input_price_per_1m_tokens") or 0.0)
                out_usd = float(matched_cat.get("output_price_per_1m_tokens") or 0.0)
                is_f = bool(matched_cat.get("is_free") or (in_usd == 0.0 and out_usd == 0.0))
                has_ft = bool(matched_cat.get("has_free_tier") or is_f)
                if is_free_search and not (is_f or has_ft):
                    continue
                ctx_len = int(matched_cat.get("context_length") or 0)
                in_conv = round(in_usd * rate, 3)
                out_conv = round(out_usd * rate, 3)
                est_mo = round((est_in_m * in_conv) + (est_out_m * out_conv), 2)
                caps_m = []
                if matched_cat.get("supports_tool_use"):
                    caps_m.append("Tool Calling")
                if matched_cat.get("supports_reasoning"):
                    caps_m.append("Reasoning")
                if "image" in str(matched_cat.get("input_modalities") or "").lower():
                    caps_m.append("Vision")
                if "image" in str(matched_cat.get("output_modalities") or "").lower():
                    caps_m.append("Image Gen")
                if is_f or has_ft:
                    caps_m.append("Free")
                tb = top_bench_map_s.get(m_vid)
                if tb:
                    max_s = tb["max_score"]
                    score_fmt = f"{tb['score']:.0f}" if max_s > 100 else f"{tb['score']:.1f}"
                    top_bench_str = f"{tb['benchmark_name']}: {score_fmt} / {max_s:.0f}"
                    bench_official = bool(tb["is_official"])
                    bench_prov = "Official" if bench_official else "Seeded Sample"
                else:
                    top_bench_str = "Not benchmarked yet"
                    bench_official = False
                    bench_prov = "Unavailable"
                avg_r = float(matched_cat.get("avg_rating") or 0.0)
                candidates.append({
                    "version_id": m_vid,
                    "Model": matched_cat.get("version_name"),
                    "Provider": matched_cat.get("provider_name"),
                    "Input / 1M": in_conv,
                    "Output / 1M": out_conv,
                    "Estimated Monthly Cost": est_mo,
                    "Context": ctx_len,
                    "Suitability Score": 0.88,
                    "Capabilities": caps_m,
                    "Avg Rating": round(avg_r, 2) if avg_r > 0 else None,
                    "Top Benchmark": top_bench_str,
                    "Benchmark Official": bench_official,
                    "Benchmark Provenance": bench_prov,
                    "Use Case Note": "",
                    "Match Reason": f"Matched from AI suggestion and verified in registry ({format_context(ctx_len)} reading window)",
                    "Is Free": is_f,
                    "Has Free Tier": has_ft,
                })
                existing_vids.add(m_vid)

    kw_list = [str(k).strip().lower() for k in (search_keywords or []) if len(str(k).strip()) >= 3]
    enriched: List[Dict[str, Any]] = []
    for c in candidates:
        vid = c.get("version_id")
        cat = all_cat.get(vid, {})
        est_mo = float(c.get("Estimated Monthly Cost") or 0.0)
        is_fully_free = bool(c.get("Is Free"))
        has_free_tier = bool(c.get("Has Free Tier") or is_fully_free)
        if monthly_budget is None:
            fits_budget = True
        elif monthly_budget <= 0:
            fits_budget = is_fully_free or has_free_tier or est_mo <= 0.0
        else:
            fits_budget = est_mo <= float(monthly_budget)
        in_p = float(c.get("Input / 1M") or 0.0)
        out_p = float(c.get("Output / 1M") or 0.0)
        ctx = int(c.get("Context") or 0)
        caps = list(c.get("Capabilities") or [])
        suit = float(c.get("Suitability Score") or 0.0)
        avg_r = c.get("Avg Rating")
        bench_prov = c.get("Benchmark Provenance") or "Unavailable"
        bench_str = c.get("Top Benchmark") or "Not benchmarked yet"
        inc_cnt = inc_by_model.get(str(c.get("Model") or ""), 0)

        haystack = " ".join([
            str(c.get("Model") or ""),
            str(c.get("Provider") or ""),
            str(cat.get("description") or ""),
            str(c.get("Use Case Note") or ""),
            " ".join(caps),
        ]).lower()
        kw_hits = sum(1 for kw in kw_list if kw in haystack)

        # Factual advantages
        advantages: List[str] = [f"{int(round(suit * 100))}% task fit for {intended_task}"]
        if is_fully_free:
            advantages.append("100% free token pricing ($0/1M)")
        elif has_free_tier:
            advantages.append("Free tier available (paid rates apply after free quota)")
        elif monthly_budget is not None and fits_budget:
            advantages.append(f"Fits within your {sym}{monthly_budget:,.2f}/mo budget")
        if ctx >= 128_000:
            advantages.append(f"Large {format_context(ctx)} context window")
        if "Reasoning" in caps:
            advantages.append("Built-in step-by-step reasoning")
        if "Tool Calling" in caps:
            advantages.append("Supports tool & API calling")
        if bench_prov == "Official":
            advantages.append(f"Verified official score ({bench_str})")

        # Factual limitations
        limitations: List[str] = []
        if has_free_tier and not is_fully_free:
            limitations.append("Free up to provider limits; paid rates apply after quota")
        elif not fits_budget and monthly_budget is not None:
            limitations.append(f"Estimated {sym}{est_mo:,.2f}/mo exceeds your {sym}{monthly_budget:,.2f} budget")
        if not is_fully_free and not has_free_tier:
            limitations.append("Paid API pricing (no free tier)")
        if ctx > 0 and ctx < 64_000:
            limitations.append(f"Shorter {format_context(ctx)} reading window")
        if "Reasoning" not in caps:
            limitations.append("No dedicated step-reasoning mode")
        if bench_prov == "Seeded Sample":
            limitations.append("Benchmark score comes from seeded baseline (not live official feed)")
        elif bench_prov == "Unavailable":
            limitations.append("No quantitative benchmark scores available yet")
        if avg_r is None:
            limitations.append("No user reviews recorded yet")
        if inc_cnt > 0:
            limitations.append(f"{inc_cnt} community incident report(s) logged")

        enriched.append({
            **c,
            "fits_budget": fits_budget,
            "Has Free Tier": has_free_tier,
            "advantages": advantages[:4],
            "limitations": limitations[:4],
            "incident_count": inc_cnt,
            "kw_hits": kw_hits + (2 if vid in suggested_vids else 0),
            "est_input_m": round(est_in_m, 2),
            "est_output_m": round(est_out_m, 2),
            "badge": "",
        })

    # Re-rank strictly according to user priority (100% Free before Free-Tier when lowest_cost, plus keyword relevance)
    if priority == "lowest_cost":
        enriched.sort(key=lambda x: (0 if x["fits_budget"] else 1, 0 if x["Is Free"] else 1, x["Estimated Monthly Cost"], -x["kw_hits"], -x["Suitability Score"]))
    elif priority == "long_context":
        enriched.sort(key=lambda x: (0 if x["fits_budget"] else 1, -x["kw_hits"], -x["Context"], -x["Suitability Score"]))
    elif priority in ("coding_performance", "best_quality"):
        enriched.sort(key=lambda x: (0 if x["fits_budget"] else 1, -x["kw_hits"], -x["Suitability Score"], -(1 if x["Benchmark Official"] else 0), x["Estimated Monthly Cost"]))
    elif priority == "reasoning":
        enriched.sort(key=lambda x: (0 if x["fits_budget"] else 1, -(1 if "Reasoning" in x["Capabilities"] else 0), -x["kw_hits"], -x["Suitability Score"], x["Estimated Monthly Cost"]))
    else:
        enriched.sort(key=lambda x: (0 if x["fits_budget"] else 1, -x["kw_hits"], -x["Suitability Score"], x["Estimated Monthly Cost"]))

    top_items = enriched[:max(1, min(int(limit), 10))]

    # Assign honest, data-backed badges (never invent unsupported labels)
    if top_items:
        top_items[0]["badge"] = "Best Overall Match"
        budget_pick = min(top_items, key=lambda x: (x["Estimated Monthly Cost"], -x["Suitability Score"]))
        if budget_pick is not top_items[0] and (budget_pick["Is Free"] or budget_pick["Estimated Monthly Cost"] < top_items[0]["Estimated Monthly Cost"]):
            budget_pick["badge"] = "Best Budget Option"
        if "Coding" in intended_task or priority == "coding_performance":
            coding_candidates = [x for x in top_items if not x["badge"] and x["Suitability Score"] >= 0.85]
            if coding_candidates:
                coding_candidates[0]["badge"] = "Best for Coding"
        reasoning_candidates = [x for x in top_items if not x["badge"] and "Reasoning" in x["Capabilities"]]
        if reasoning_candidates:
            reasoning_candidates[0]["badge"] = "Best for Reasoning"

    return {
        "results": top_items,
        "total_candidates": len(enriched),
        "not_in_db_models": not_in_db_models,
        "currency_symbol": sym,
        "est_input_m": round(est_in_m, 2),
        "est_output_m": round(est_out_m, 2),
        "daily_requests": int(daily_requests),
        "avg_input_tokens": int(avg_input_tokens),
        "avg_output_tokens": int(avg_output_tokens),
    }


# -----------------------------------------------------------------------------
# 6. AUDIT & INCIDENTS: get_incidents & get_reviews
# -----------------------------------------------------------------------------

def get_incidents(filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Fetches recent incident and error reports across all models.
    Supports filtering by severity and model.
    Note: Status is omitted per specification.
    """
    filters = filters or {}
    raw = BackendService.get_all_recent_incidents(limit=int(filters.get("limit") or 100))

    sel_severity = (filters.get("severity") or "").lower()
    sel_model = (filters.get("model") or "").lower()

    records = []
    for inc in raw:
        sev = (inc.get("severity") or "medium").lower()
        v_name = (inc.get("version_name") or "").lower()

        if sel_severity and sev != sel_severity:
            continue
        if sel_model and sel_model not in v_name:
            continue

        records.append({
            "report_id": inc.get("report_id"),
            "Severity": sev.upper(),
            "Model": inc.get("version_name", ""),
            "Failure Mode": inc.get("error_type", "hallucination").title(),
            "Description": inc.get("description", ""),
            "Time": str(inc.get("created_at", ""))[:19]
        })
    return records


def get_reviews(model_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """Fetches approved community developer reviews."""
    if model_id:
        raw = BackendService.get_model_reviews(model_id)
    else:
        raw = BackendService.get_all_community_reviews()

    records = []
    for rev in raw:
        records.append({
            "review_id": rev.get("review_id"),
            "Model": rev.get("version_name", ""),
            "Rating": int(rev.get("rating", 5)),
            "Reviewer": rev.get("reviewer_name", "Anonymous"),
            "Title": rev.get("title", ""),
            "Observations": rev.get("review_text", ""),
            "Date": str(rev.get("created_at", ""))[:10]
        })
    return records


def submit_review(version_id: int, reviewer_name: str, rating: int, title: str, review_text: str) -> bool:
    """Submits a user review to the database and moderation queue."""
    success = BackendService.submit_user_review(version_id, reviewer_name, rating, title, review_text)
    if success:
        dsa_manager.cache_clear()
        dsa_manager.submit_review_for_moderation({
            "version_id": version_id,
            "reviewer_name": reviewer_name,
            "rating": rating,
            "title": title
        })
    return success


def log_incident(version_id: int, reporter_name: str, error_type: str, severity: str, description: str) -> bool:
    """Logs an incident or failure report."""
    success = BackendService.log_incident_report(version_id, reporter_name, error_type, severity, description)
    if success:
        dsa_manager.cache_clear()
    return success


def log_search_activity(session_id: str, filters: Dict[str, Any], results_count: int) -> None:
    """Record meaningful search/filter activity into search_logs for Admin analytics."""
    import json
    q_txt = (filters.get("q") or "").strip()
    compact_filters: Dict[str, Any] = {}
    if filters.get("providers"):
        compact_filters["labs"] = list(filters["providers"])
    if filters.get("capabilities"):
        compact_filters["capabilities"] = list(filters["capabilities"])
    if float(filters.get("max_budget") or 0) > 0:
        compact_filters["max_budget"] = round(float(filters["max_budget"]), 2)
    if int(filters.get("min_ctx") or 0) > 0:
        compact_filters["min_ctx"] = int(filters["min_ctx"])

    if not q_txt and not compact_filters:
        return
    filters_json = json.dumps(compact_filters, sort_keys=True) if compact_filters else None
    BackendService.log_search_event(session_id, q_txt, filters_json, results_count)


def log_comparison_activity(
    session_id: str,
    model_ids: List[int],
    winner_id: Optional[int] = None,
    criteria: str = "head-to-head",
) -> None:
    """Record model pair comparison into comparison_logs for Admin analytics."""
    if not model_ids or len(model_ids) < 2:
        return
    v1, v2 = sorted([int(model_ids[0]), int(model_ids[1])])
    BackendService.log_comparison_event(session_id, v1, v2, winner_id, criteria)


# -----------------------------------------------------------------------------
# 7. ENTERPRISE ANALYTICS: get_analytics_report & get_schema_counts
# -----------------------------------------------------------------------------

REPORTS_REGISTRY = {
    "Top 20 Cost-Effective Models": {
        "desc": "Models offering the lowest API token ingestion cost per 1M tokens in active currency.",
        "query": """
            SELECT mv.version_name, p.name AS provider_name, p.headquarters_country,
                   ph.input_price_per_1m_tokens, ph.output_price_per_1m_tokens,
                   mv.context_length, mv.supports_tool_use, mv.supports_reasoning
            FROM model_versions mv
            JOIN model_families mf ON mv.family_id = mf.family_id
            JOIN providers p ON mf.provider_id = p.provider_id
            JOIN pricing_history ph ON ph.pricing_id = (
                SELECT ph2.pricing_id
                FROM pricing_history ph2
                WHERE ph2.version_id = mv.version_id
                ORDER BY ph2.effective_date DESC, ph2.pricing_id DESC
                LIMIT 1
            )
            WHERE ph.input_price_per_1m_tokens IS NOT NULL
            ORDER BY ph.input_price_per_1m_tokens ASC
            LIMIT 20
        """,
        "chart_type": "bar_cost"
    },
    "Chatbot Arena Elo Champions": {
        "desc": "Frontier models ranked by crowdsourced blind human pairwise preference.",
        "query": """
            SELECT mv.version_name, p.name AS provider_name, p.headquarters_country,
                   bs.score AS elo_rating, mv.context_length, ph.input_price_per_1m_tokens
            FROM benchmark_scores bs
            JOIN benchmarks b ON bs.benchmark_id = b.benchmark_id
            JOIN model_versions mv ON bs.version_id = mv.version_id
            JOIN model_families mf ON mv.family_id = mf.family_id
            JOIN providers p ON mf.provider_id = p.provider_id
            LEFT JOIN pricing_history ph ON ph.pricing_id = (
                SELECT ph2.pricing_id
                FROM pricing_history ph2
                WHERE ph2.version_id = mv.version_id
                ORDER BY ph2.effective_date DESC, ph2.pricing_id DESC
                LIMIT 1
            )
            WHERE b.name = 'Chatbot Arena Elo'
            ORDER BY bs.score DESC
            LIMIT 20
        """,
        "chart_type": "bar_elo"
    },
    "SWE-bench Verified Leaders": {
        "desc": "Models ranked on real-world GitHub bug resolution and software engineering tasks.",
        "query": """
            SELECT mv.version_name, p.name AS provider_name, p.headquarters_country,
                   bs.score AS swe_bench_verified_pct, ph.input_price_per_1m_tokens, mv.context_length
            FROM benchmark_scores bs
            JOIN benchmarks b ON bs.benchmark_id = b.benchmark_id
            JOIN model_versions mv ON bs.version_id = mv.version_id
            JOIN model_families mf ON mv.family_id = mf.family_id
            JOIN providers p ON mf.provider_id = p.provider_id
            LEFT JOIN pricing_history ph ON ph.pricing_id = (
                SELECT ph2.pricing_id
                FROM pricing_history ph2
                WHERE ph2.version_id = mv.version_id
                ORDER BY ph2.effective_date DESC, ph2.pricing_id DESC
                LIMIT 1
            )
            WHERE b.name = 'SWE-bench Verified'
            ORDER BY bs.score DESC
            LIMIT 20
        """,
        "chart_type": "bar_swe"
    },
    "Extreme Context Window Leaders": {
        "desc": "Models with maximum context capacity for document ingestion and long-horizon tasks.",
        "query": """
            SELECT mv.version_name, p.name AS provider_name, p.headquarters_country,
                   mv.context_length, mv.max_output_tokens, ph.input_price_per_1m_tokens
            FROM model_versions mv
            JOIN model_families mf ON mv.family_id = mf.family_id
            JOIN providers p ON mf.provider_id = p.provider_id
            LEFT JOIN pricing_history ph ON ph.pricing_id = (
                SELECT ph2.pricing_id
                FROM pricing_history ph2
                WHERE ph2.version_id = mv.version_id
                ORDER BY ph2.effective_date DESC, ph2.pricing_id DESC
                LIMIT 1
            )
            WHERE mv.context_length >= 100000
            ORDER BY mv.context_length DESC
            LIMIT 20
        """,
        "chart_type": "bar_ctx"
    }
}


def get_analytics_report(report_name: str, currency: str = "USD ($)") -> Tuple[List[Dict[str, Any]], float, str]:
    """Executes pre-configured query, converts pricing fields to active currency, and returns rows, latency, chart type."""
    meta = REPORTS_REGISTRY.get(report_name)
    if not meta:
        return [], 0.0, ""

    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]

    t0 = time.perf_counter()
    raw = BackendService.execute_analytical_report(meta["query"])
    latency_ms = (time.perf_counter() - t0) * 1000.0

    processed = []
    for row in raw:
        r_dict = dict(row)
        if "input_price_per_1m_tokens" in r_dict and r_dict["input_price_per_1m_tokens"] is not None:
            r_dict["input_price_converted"] = round(float(r_dict["input_price_per_1m_tokens"]) * rate, 3)
        if "output_price_per_1m_tokens" in r_dict and r_dict["output_price_per_1m_tokens"] is not None:
            r_dict["output_price_converted"] = round(float(r_dict["output_price_per_1m_tokens"]) * rate, 3)
        processed.append(r_dict)

    return processed, latency_ms, meta.get("chart_type", "")


def get_schema_counts() -> Dict[str, int]:
    """Retrieves record counts across all 17 database tables."""
    tables_list = [
        "providers", "model_families", "model_versions", "pricing_history",
        "capabilities", "model_capabilities", "benchmarks", "benchmark_scores",
        "use_cases", "model_use_cases", "tags", "model_tags",
        "user_reviews", "error_reports", "comparison_logs", "search_logs", "api_endpoints"
    ]
    return BackendService.get_table_counts(tables_list)


# -----------------------------------------------------------------------------
# BENCHMARK SUITE MATRIX & PROFILE COMPACT RANKS
# -----------------------------------------------------------------------------

def get_model_benchmark_ranks(version_id: int) -> List[Dict[str, Any]]:
    """
    Returns benchmark scores for a single model along with its relative rank
    (e.g. '#4 of 100') among all evaluated models in each suite.
    """
    benchmarks = BackendService.get_model_benchmarks(version_id) or []
    results = []
    for b in benchmarks:
        b_id = b.get("benchmark_id")
        b_name = b.get("benchmark_name") or b.get("benchmark", "Unknown")
        sc = float(b.get("score") or 0.0)
        max_s = float(b.get("max_score") or 100.0)
        pct = round((sc / max_s) * 100.0, 1) if max_s > 0 else 0.0

        rank_str = "#1 of 100"
        rank_num = 1
        total_eval = 100
        if b_id:
            suite_board = BackendService.get_leaderboard_for_suite(b_id) or []
            total_eval = max(len(suite_board), 1)
            for idx, item in enumerate(suite_board):
                if item.get("version_id") == version_id:
                    rank_num = idx + 1
                    break
            rank_str = f"#{rank_num} of {total_eval}"

        disp_score = f"{sc:.1f} Elo" if "Elo" in b_name else f"{sc:.1f}%"
        src_str = str(b.get("source") or "")
        results.append({
            "suite_id": b_id,
            "suite_name": b_name,
            "category": b.get("category", "General"),
            "score": sc,
            "display_score": disp_score,
            "max_score": max_s,
            "pct_score": pct,
            "rank": rank_num,
            "total": total_eval,
            "rank_str": rank_str,
            "source": src_str,
            "is_official": "Official" in src_str,
        })
    return results


def get_all_benchmarks_matrix(
    filters: Optional[Dict[str, Any]] = None,
    currency: str = "USD ($)"
) -> List[Dict[str, Any]]:
    """
    Generates a dense cross-comparison matrix of all models across all benchmark suites.
    Columns include Model, Lab, each benchmark suite score, average score, and input price.
    """
    filters = filters or {}
    labs_filter = filters.get("labs") or []
    reasoning_only = bool(filters.get("reasoning_only", False))
    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]

    all_models = BackendService.get_all_models_for_catalog() or []
    suites = BackendService.get_all_benchmark_suites() or []
    priority_order = [
        "Chatbot Arena Elo",
        "SWE-bench Verified",
        "MMLU",
        "GPQA Diamond",
        "GSM8K",
        "HumanEval",
        "MATH",
        "AIME 2024",
        "ARC-AGI",
        "LiveCodeBench"
    ]
    suites_sorted = sorted(suites, key=lambda s: priority_order.index(s["name"]) if s["name"] in priority_order else 99)
    suite_names = [s["name"] for s in suites_sorted]

    # Pre-cache leaderboard scores for fast lookup
    suite_scores_map = {}
    for s in suites:
        s_board = BackendService.get_leaderboard_for_suite(s["benchmark_id"], limit=250) or []
        suite_scores_map[s["name"]] = {row["version_id"]: float(row.get("score") or 0.0) for row in s_board}

    matrix_rows = []
    for m in all_models:
        if labs_filter and m["provider_name"] not in labs_filter:
            continue
        if reasoning_only and not bool(m.get("supports_reasoning")):
            continue

        vid = m["version_id"]
        in_usd = float(m.get("input_price_per_1m_tokens") or 0.0)
        in_conv = round(in_usd * rate, 3)

        total_sc = 0.0
        count_sc = 0
        score_entries = {}
        for sname in suite_names:
            sc = suite_scores_map.get(sname, {}).get(vid, None)
            score_entries[sname] = round(sc, 1) if sc is not None else None
            if sc is not None:
                total_sc += sc
                count_sc += 1

        avg_score = round(total_sc / count_sc, 1) if count_sc > 0 else 0.0

        row = {
            "version_id": vid,
            "Model": m["version_name"],
            "Lab": m["provider_name"],
            "Average Score": avg_score,
            "Input / 1M": in_conv,
            "Rating": float(m.get("avg_rating") or 0.0),
        }
        row.update(score_entries)
        matrix_rows.append(row)

    # Default sort by Average Score descending
    matrix_rows.sort(key=lambda x: x["Average Score"], reverse=True)
    return matrix_rows


# -----------------------------------------------------------------------------
# ENTERPRISE ANALYTICS & ADVANCED REPORT BUILDER
# -----------------------------------------------------------------------------

ANALYTICS_REPORTS = {
    "Cost Overview": "Token pricing analysis, median rates, and cost spread across all models",
    "Historical Pricing Trends": "Verified price changes, reductions, and increases across historical snapshots",
    "Cost vs Performance": "Scatter analysis of pricing vs. real benchmark accuracy on one comparable suite",
    "Lab Market Share": "Foundation model catalog concentration by AI laboratory",
    "Context Window Distribution": "Context window tiers and memory capacity spread",
    "Capability Coverage": "Adoption rates of tool use, step reasoning, and vision",
    "Price Tier Breakdown": "Categorization of models into Free, Budget, Mid, and Premium tiers",
    "Rating Distribution": "Developer satisfaction and community rating metrics",
    "Incident Trends": "Production failure mode and severity analysis",
    "Model Risk Score": "Operational risk index based on incident counts and verified user reviews",
    "Country/Region Breakdown": "Geographic dispersion of frontier AI model providers",
}


def get_analytics(
    report_type: str,
    filters: Optional[Dict[str, Any]] = None,
    currency: str = "USD ($)"
) -> Tuple[List[Dict[str, Any]], List[Dict[str, str]], Dict[str, Any]]:
    """
    Executes dynamic analytics across the catalog and telemetry tables.
    Returns:
    - rows: list of dicts for charting and data display
    - kpis: list of 4 metric summary dicts: {"label": ..., "val": ..., "desc": ...}
    - chart_meta: configuration for altair rendering
    """
    filters = filters or {}
    labs_filter = filters.get("labs") or []
    models_filter = filters.get("models") or []
    group_by = filters.get("group_by", "lab").lower()
    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]
    sym = curr_info["symbol"]

    raw_models = BackendService.get_all_models_for_catalog() or []
    if labs_filter:
        raw_models = [m for m in raw_models if m["provider_name"] in labs_filter]
    if models_filter:
        raw_models = [m for m in raw_models if m["version_name"] in models_filter or m["version_id"] in models_filter]

    rows = []
    kpis = []
    chart_meta = {}

    # 1. Cost Overview
    if report_type == "Cost Overview":
        prices = [float(m.get("input_price_per_1m_tokens") or 0.0) * rate for m in raw_models]
        out_prices = [float(m.get("output_price_per_1m_tokens") or 0.0) * rate for m in raw_models]
        avg_in = np.mean(prices) if prices else 0.0
        med_in = float(np.median(prices)) if prices else 0.0
        min_p = min(prices) if prices else 0.0
        max_p = max(prices) if prices else 0.0

        kpis = [
            {"label": "Avg Input Price", "val": f"{sym}{avg_in:.3f}", "desc": f"Per 1M tokens in {currency}"},
            {"label": "Median Ingestion", "val": f"{sym}{med_in:.3f}", "desc": "50th percentile market baseline"},
            {"label": "Lowest Available", "val": f"{sym}{min_p:.3f}", "desc": "Most cost-effective model"},
            {"label": "Highest Frontier", "val": f"{sym}{max_p:.3f}", "desc": "Flagship reasoning peak price"},
        ]
        for m in sorted(raw_models, key=lambda x: float(x.get("input_price_per_1m_tokens") or 0.0))[:25]:
            rows.append({
                "Model": m["version_name"],
                "Lab": m["provider_name"],
                f"Input / 1M ({sym})": round(float(m.get("input_price_per_1m_tokens") or 0.0) * rate, 3),
                f"Output / 1M ({sym})": round(float(m.get("output_price_per_1m_tokens") or 0.0) * rate, 3),
                "Context": int(m.get("context_length") or 0),
            })
        chart_meta = {"type": "bar", "x": f"Input / 1M ({sym})", "y": "Model", "title": f"Input Price per 1M Tokens ({sym})"}

    # 1b. Historical Pricing Trends (Real multi-snapshot records from pricing_history only)
    elif report_type == "Historical Pricing Trends":
        all_hist = BackendService.get_pricing_history_all()
        if labs_filter:
            all_hist = [h for h in all_hist if h.get("provider_name") in labs_filter]

        by_vid: Dict[int, List[Dict[str, Any]]] = {}
        for h in all_hist:
            by_vid.setdefault(int(h["version_id"]), []).append(h)

        price_drops = 0
        price_increases = 0
        total_changes = 0
        for vid, snaps in by_vid.items():
            if len(snaps) < 2:
                continue
            first = snaps[0]
            last = snaps[-1]
            prev_in = float(first.get("input_price_per_1m_tokens") or 0.0) * rate
            cur_in = float(last.get("input_price_per_1m_tokens") or 0.0) * rate
            prev_out = float(first.get("output_price_per_1m_tokens") or 0.0) * rate
            cur_out = float(last.get("output_price_per_1m_tokens") or 0.0) * rate
            delta_in = round(cur_in - prev_in, 4)
            pct_chg = round(((cur_in - prev_in) / prev_in) * 100.0, 1) if prev_in > 0 else 0.0
            if cur_in < prev_in or cur_out < prev_out:
                trend = "Price Reduction"
                price_drops += 1
            elif cur_in > prev_in or cur_out > prev_out:
                trend = "Price Increase"
                price_increases += 1
            else:
                trend = "Unchanged"
            total_changes += 1
            rows.append({
                "Model": last.get("version_name", ""),
                "Lab": last.get("provider_name", ""),
                f"Initial Input ({sym}/1M)": round(prev_in, 3),
                f"Current Input ({sym}/1M)": round(cur_in, 3),
                "Input Change (%)": pct_chg,
                "Trend": trend,
                "Snapshots": len(snaps),
                "Latest Date": str(last.get("effective_date", ""))[:10],
            })

        rows.sort(key=lambda x: x["Input Change (%)"])
        kpis = [
            {"label": "Models With History", "val": str(total_changes), "desc": "Models with >= 2 verified price snapshots"},
            {"label": "Price Reductions", "val": str(price_drops), "desc": "Models whose API pricing decreased"},
            {"label": "Price Increases", "val": str(price_increases), "desc": "Models whose API pricing increased"},
            {"label": "Total Snapshots", "val": str(len(all_hist)), "desc": "Verified rows in pricing_history"},
        ]
        chart_meta = {"type": "bar", "x": "Input Change (%)", "y": "Model", "title": "Historical Input Price Changes (%) — Verified Snapshots"}

    # 2. Cost vs Performance (Comparable real benchmark scores ONLY — never fabricated)
    elif report_type == "Cost vs Performance":
        suite_id = int(filters.get("suite_id") or 1)
        suites_lookup = {int(s["benchmark_id"]): s for s in (BackendService.get_all_benchmark_suites() or [])}
        suite_meta = suites_lookup.get(suite_id) or {"name": f"Suite #{suite_id}", "max_score": 100.0}
        suite_name = suite_meta.get("name", "Benchmark")

        all_benchmarks = BackendService.get_leaderboard_for_suite(suite_id, limit=250) or []
        bench_map = {b["version_id"]: b for b in all_benchmarks}

        scored_models = []
        official_cnt = 0
        for m in raw_models:
            vid = m["version_id"]
            b_rec = bench_map.get(vid)
            if not b_rec or b_rec.get("score") is None:
                continue  # Never fabricate scores for models lacking data in this suite
            in_conv = round(float(m.get("input_price_per_1m_tokens") or 0.0) * rate, 3)
            out_conv = round(float(m.get("output_price_per_1m_tokens") or 0.0) * rate, 3)
            sc = round(float(b_rec.get("score") or 0.0), 1)
            src_str = str(b_rec.get("source") or "")
            is_off = "Official" in src_str
            if is_off:
                official_cnt += 1
            scored_models.append({
                "Model": m["version_name"],
                "Lab": m["provider_name"],
                f"Input ({sym}/1M)": in_conv,
                f"Output ({sym}/1M)": out_conv,
                "Benchmark Score": sc,
                "Data Source": "Official" if is_off else "Seeded Sample",
                "Context": int(m.get("context_length") or 0),
            })

        rows = scored_models
        scores = [r["Benchmark Score"] for r in rows]
        med_score = float(np.median(scores)) if scores else 0.0
        efficiency_champ = max(rows, key=lambda x: (x["Benchmark Score"] / max(x[f"Input ({sym}/1M)"] + x[f"Output ({sym}/1M)"], 0.05))) if rows else None
        champ_name = efficiency_champ["Model"] if efficiency_champ else "Unavailable"

        kpis = [
            {"label": "Value Leader", "val": champ_name, "desc": f"Highest {suite_name} score per currency unit"},
            {"label": "Median Score", "val": f"{med_score:.1f}" if scores else "N/A", "desc": f"Median {suite_name} across scored models"},
            {"label": "Suite Coverage", "val": f"{len(rows)} / {len(raw_models)}", "desc": f"Models with real {suite_name} scores ({official_cnt} Official)"},
            {"label": "Score Spread", "val": f"{max(scores)-min(scores):.1f}" if scores else "N/A", "desc": "Range between top & lowest scored model"},
        ]
        chart_meta = {"type": "scatter", "x": f"Input ({sym}/1M)", "y": "Benchmark Score", "color": "Lab", "title": f"Input Cost vs {suite_name} (Real Evaluated Models Only)"}

    # 3. Lab Market Share
    elif report_type == "Lab Market Share":
        lab_counts = {}
        for m in raw_models:
            lab = m["provider_name"]
            lab_counts[lab] = lab_counts.get(lab, 0) + 1

        for lab, cnt in sorted(lab_counts.items(), key=lambda x: x[1], reverse=True):
            pct = round((cnt / len(raw_models)) * 100.0, 1) if raw_models else 0.0
            rows.append({
                "Lab": lab,
                "Models Count": cnt,
                "Market Share (%)": pct
            })

        top_lab = rows[0]["Lab"] if rows else "None"
        top_share = rows[0]["Market Share (%)"] if rows else 0.0
        kpis = [
            {"label": "Dominant Vendor", "val": top_lab, "desc": f"{top_share}% of total catalog models"},
            {"label": "Active Labs", "val": str(len(rows)), "desc": "Frontier AI research organizations"},
            {"label": "Total Models", "val": str(len(raw_models)), "desc": "Indexed foundation versions"},
            {"label": "Avg Models / Lab", "val": f"{len(raw_models)/max(len(rows),1):.1f}", "desc": "Portfolio breadth per vendor"},
        ]
        chart_meta = {"type": "bar", "x": "Models Count", "y": "Lab", "title": "Models Count by Laboratory"}

    # 4. Context Window Distribution
    elif report_type == "Context Window Distribution":
        buckets = {
            "Standard (<=32k)": 0,
            "Expanded (33k - 128k)": 0,
            "High Capacity (129k - 256k)": 0,
            "Mega Context (257k - 1M)": 0,
            "Ultra Context (1M+)": 0
        }
        for m in raw_models:
            ctx = int(m.get("context_length") or 0)
            if ctx <= 32000:
                buckets["Standard (<=32k)"] += 1
            elif ctx <= 128000:
                buckets["Expanded (33k - 128k)"] += 1
            elif ctx <= 256000:
                buckets["High Capacity (129k - 256k)"] += 1
            elif ctx <= 1000000:
                buckets["Mega Context (257k - 1M)"] += 1
            else:
                buckets["Ultra Context (1M+)"] += 1

        for b_name, count in buckets.items():
            pct = round((count / max(len(raw_models), 1)) * 100.0, 1)
            rows.append({"Context Tier": b_name, "Model Count": count, "Share (%)": pct})

        ultra_count = buckets["Ultra Context (1M+)"] + buckets["Mega Context (257k - 1M)"]
        kpis = [
            {"label": "1M+ Capable", "val": str(ultra_count), "desc": "Models processing book-scale prompts"},
            {"label": "128k+ Adoption", "val": f"{round((len(raw_models)-buckets['Standard (<=32k)'])/max(len(raw_models),1)*100,1)}%", "desc": "Long context as industry baseline"},
            {"label": "Max Window", "val": "2,000k", "desc": "Largest verified memory buffer"},
            {"label": "Standard Tier", "val": str(buckets["Standard (<=32k)"]), "desc": "Models <= 32k tokens"},
        ]
        chart_meta = {"type": "bar", "x": "Model Count", "y": "Context Tier", "title": "Models by Context Memory Window"}

    # 5. Capability Coverage
    elif report_type == "Capability Coverage":
        tools_cnt = sum(1 for m in raw_models if bool(m.get("supports_tool_use")))
        reason_cnt = sum(1 for m in raw_models if bool(m.get("supports_reasoning")))
        vision_cnt = sum(1 for m in raw_models if "image" in (m.get("input_modalities") or "").lower())
        free_cnt = sum(1 for m in raw_models if bool(m.get("is_free")) or float(m.get("input_price_per_1m_tokens") or 0) == 0)

        n = max(len(raw_models), 1)
        rows = [
            {"Capability": "Tool Calling / Agentic", "Supported Models": tools_cnt, "Coverage (%)": round(tools_cnt/n*100, 1)},
            {"Capability": "Step Reasoning (CoT)", "Supported Models": reason_cnt, "Coverage (%)": round(reason_cnt/n*100, 1)},
            {"Capability": "Vision / Multimodal", "Supported Models": vision_cnt, "Coverage (%)": round(vision_cnt/n*100, 1)},
            {"Capability": "Free / Open Tier", "Supported Models": free_cnt, "Coverage (%)": round(free_cnt/n*100, 1)},
        ]
        kpis = [
            {"label": "Tool Calling Adoption", "val": f"{round(tools_cnt/n*100, 1)}%", "desc": "API function invocation support"},
            {"label": "Reasoning Models", "val": f"{round(reason_cnt/n*100, 1)}%", "desc": "Chain-of-thought architecture"},
            {"label": "Vision Native", "val": f"{round(vision_cnt/n*100, 1)}%", "desc": "Multimodal ingestion support"},
            {"label": "Zero-Cost Access", "val": f"{round(free_cnt/n*100, 1)}%", "desc": "Free research or dev tier"},
        ]
        chart_meta = {"type": "bar", "x": "Coverage (%)", "y": "Capability", "title": "Capability Market Penetration"}

    # 6. Price Tier Breakdown (labels converted to active currency)
    elif report_type == "Price Tier Breakdown":
        t1_val = round(1.0 * rate, 2) if rate < 10 else round(1.0 * rate)
        t5_val = round(5.0 * rate, 2) if rate < 10 else round(5.0 * rate)
        t1_lbl = f"{sym}{t1_val:g}"
        t5_lbl = f"{sym}{t5_val:g}"
        free_lbl = f"Free ({sym}0)"
        budget_lbl = f"Budget (<{t1_lbl}/1M)"
        mid_lbl = f"Mid-Tier ({t1_lbl}–{t5_lbl}/1M)"
        flag_lbl = f"Flagship (>{t5_lbl}/1M)"

        tiers = {free_lbl: 0, budget_lbl: 0, mid_lbl: 0, flag_lbl: 0}
        for m in raw_models:
            p = float(m.get("input_price_per_1m_tokens") or 0.0)
            if p == 0:
                tiers[free_lbl] += 1
            elif p < 1.0:
                tiers[budget_lbl] += 1
            elif p <= 5.0:
                tiers[mid_lbl] += 1
            else:
                tiers[flag_lbl] += 1

        n = max(len(raw_models), 1)
        for t_name, count in tiers.items():
            rows.append({"Price Tier": t_name, "Model Count": count, "Share (%)": round(count/n*100, 1)})

        kpis = [
            {"label": budget_lbl, "val": f"{round(tiers[budget_lbl]/n*100, 1)}%", "desc": "High-volume commodity models"},
            {"label": f"Flagship (>{t5_lbl})", "val": str(tiers[flag_lbl]), "desc": "Frontier enterprise tier"},
            {"label": f"Mid-Tier ({t1_lbl}–{t5_lbl})", "val": str(tiers[mid_lbl]), "desc": "Balanced cost-intelligence ratio"},
            {"label": "Free Tier Models", "val": str(tiers[free_lbl]), "desc": "Zero token fee models"},
        ]
        chart_meta = {"type": "bar", "x": "Model Count", "y": "Price Tier", "title": f"Catalog Distribution by Price Tier ({curr_info['code']})"}

    # 7. Rating Distribution
    elif report_type == "Rating Distribution":
        rating_buckets = {"★ 4.5 – 5.0 (Exceptional)": 0, "★ 4.0 – 4.4 (Strong)": 0, "★ 3.5 – 3.9 (Moderate)": 0, "★ < 3.5 (Developing)": 0, "Unrated": 0}
        ratings = []
        for m in raw_models:
            r = m.get("avg_rating")
            if r is None or float(r) == 0.0:
                rating_buckets["Unrated"] += 1
            else:
                rf = float(r)
                ratings.append(rf)
                if rf >= 4.5:
                    rating_buckets["★ 4.5 – 5.0 (Exceptional)"] += 1
                elif rf >= 4.0:
                    rating_buckets["★ 4.0 – 4.4 (Strong)"] += 1
                elif rf >= 3.5:
                    rating_buckets["★ 3.5 – 3.9 (Moderate)"] += 1
                else:
                    rating_buckets["★ < 3.5 (Developing)"] += 1

        n = max(len(raw_models), 1)
        for b_name, count in rating_buckets.items():
            rows.append({"Rating Tier": b_name, "Model Count": count, "Share (%)": round(count/n*100, 1)})

        avg_r = np.mean(ratings) if ratings else 0.0
        kpis = [
            {"label": "Platform Avg Rating", "val": f"★ {avg_r:.2f}", "desc": "Developer satisfaction benchmark"},
            {"label": "Exceptional Tier", "val": str(rating_buckets["★ 4.5 – 5.0 (Exceptional)"]), "desc": "Models rated 4.5+ stars"},
            {"label": "Rated Proportion", "val": f"{round(len(ratings)/n*100,1)}%", "desc": "Audited with production feedback"},
            {"label": "Unrated Models", "val": str(rating_buckets["Unrated"]), "desc": "Awaiting initial developer audits"},
        ]
        chart_meta = {"type": "bar", "x": "Model Count", "y": "Rating Tier", "title": "Developer Rating Distribution"}

    # 8. Incident Trends
    elif report_type == "Incident Trends":
        incidents = BackendService.get_all_recent_incidents(limit=200) or []
        sev_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        type_counts = {}
        for inc in incidents:
            sev = (inc.get("severity") or "medium").lower()
            if sev in sev_counts:
                sev_counts[sev] += 1
            et = (inc.get("error_type") or "hallucination").title()
            type_counts[et] = type_counts.get(et, 0) + 1

        for et, cnt in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
            rows.append({"Failure Mode": et, "Incident Count": cnt})

        total_inc = len(incidents)
        crit_pct = round(((sev_counts["critical"] + sev_counts["high"]) / max(total_inc, 1)) * 100.0, 1)
        top_err = rows[0]["Failure Mode"] if rows else "None"
        kpis = [
            {"label": "Logged Incidents", "val": str(total_inc), "desc": "Audited production failure reports"},
            {"label": "High/Critical Share", "val": f"{crit_pct}%", "desc": "Severe anomalies or breaches"},
            {"label": "Top Failure Mode", "val": top_err, "desc": "Most prevalent production flaw"},
            {"label": "Low/Medium Incidents", "val": str(sev_counts["low"] + sev_counts["medium"]), "desc": "Minor cosmetic/refusal defects"},
        ]
        chart_meta = {"type": "bar", "x": "Incident Count", "y": "Failure Mode", "title": "Incidents by Failure Mode"}

    # 9. Model Risk Score
    elif report_type == "Model Risk Score":
        incidents = BackendService.get_all_recent_incidents(limit=200) or []
        inc_counts = {}
        for inc in incidents:
            vid = inc.get("version_id")
            if vid:
                inc_counts[vid] = inc_counts.get(vid, 0) + 1

        for m in raw_models:
            vid = m["version_id"]
            inc_cnt = inc_counts.get(vid, 0)
            raw_r = m.get("avg_rating")
            has_r = raw_r is not None and float(raw_r) > 0
            rating = float(raw_r) if has_r else None
            rating_penalty = ((5.0 - rating) * 1.2) if rating is not None else 0.8
            risk = round(min(10.0, max(0.5, (inc_cnt * 1.8) + rating_penalty)), 1)
            risk_tier = "High" if risk >= 6.0 else ("Medium" if risk >= 3.0 else "Low")
            rows.append({
                "Model": m["version_name"],
                "Lab": m["provider_name"],
                "Risk Score": risk,
                "Risk Tier": risk_tier,
                "Incidents Logged": inc_cnt,
                "Rating": round(rating, 2) if rating is not None else None,
            })

        rows.sort(key=lambda x: x["Risk Score"], reverse=True)
        avg_risk = np.mean([r["Risk Score"] for r in rows]) if rows else 0.0
        low_risk_cnt = sum(1 for r in rows if r["Risk Tier"] == "Low")
        kpis = [
            {"label": "Avg Risk Score", "val": f"{avg_risk:.1f}/10", "desc": "Catalog operational risk baseline"},
            {"label": "Low Risk Certified", "val": f"{round(low_risk_cnt/max(len(rows),1)*100,1)}%", "desc": "Safe for enterprise deployment"},
            {"label": "High Risk Models", "val": str(sum(1 for r in rows if r["Risk Tier"] == "High")), "desc": "Models requiring sandboxing"},
            {"label": "Zero Incident Rate", "val": f"{round(sum(1 for r in rows if r['Incidents Logged']==0)/max(len(rows),1)*100,1)}%", "desc": "Clean operational track record"},
        ]
        chart_meta = {"type": "bar", "x": "Risk Score", "y": "Model", "title": "Model Risk Score Index"}

    # 10. Country/Region Breakdown
    elif report_type == "Country/Region Breakdown":
        c_counts = {}
        for m in raw_models:
            c = format_country(m.get("headquarters_country"))
            c_counts[c] = c_counts.get(c, 0) + 1

        for c, count in sorted(c_counts.items(), key=lambda x: x[1], reverse=True):
            pct = round((count / max(len(raw_models), 1)) * 100.0, 1)
            rows.append({"Country / Region": c, "Models": count, "Share (%)": pct})

        kpis = [
            {"label": "Leading Region", "val": rows[0]["Country / Region"] if rows else "US", "desc": "Highest catalog model density"},
            {"label": "Jurisdictions", "val": str(len(rows)), "desc": "Sovereign AI development nations"},
            {"label": "Top Region Share", "val": f"{rows[0]['Share (%)']}%" if rows else "0%", "desc": "Concentration in dominant hub"},
            {"label": "Global Diversity", "val": "High", "desc": "Multi-region fallback capability"},
        ]
        chart_meta = {"type": "bar", "x": "Models", "y": "Country / Region", "title": "Models by Host Jurisdiction"}

    return rows, kpis, chart_meta


def get_analytics_tier_models(
    report_type: str,
    labs: Optional[List[str]] = None,
    currency: str = "USD ($)"
) -> Dict[str, List[Dict[str, Any]]]:
    """Return models grouped by the exact tier/bucket labels used in get_analytics()."""
    raw_models = BackendService.get_all_models_for_catalog() or []
    if labs:
        raw_models = [m for m in raw_models if m.get("provider_name") in labs]

    curr_info = get_currency_info(currency)
    rate = curr_info["rate"]
    sym = curr_info["symbol"]
    grouped: Dict[str, List[Dict[str, Any]]] = {}

    if report_type == "Context Window Distribution":
        for m in raw_models:
            ctx = int(m.get("context_length") or 0)
            if ctx <= 32000:
                grp = "Standard (<=32k)"
            elif ctx <= 128000:
                grp = "Expanded (33k - 128k)"
            elif ctx <= 256000:
                grp = "High Capacity (129k - 256k)"
            elif ctx <= 1000000:
                grp = "Mega Context (257k - 1M)"
            else:
                grp = "Ultra Context (1M+)"
            grouped.setdefault(grp, []).append(m)

    elif report_type == "Lab Market Share":
        for m in raw_models:
            grouped.setdefault(m.get("provider_name") or "Unknown", []).append(m)

    elif report_type == "Price Tier Breakdown":
        t1_val = round(1.0 * rate, 2) if rate < 10 else round(1.0 * rate)
        t5_val = round(5.0 * rate, 2) if rate < 10 else round(5.0 * rate)
        t1_lbl = f"{sym}{t1_val:g}"
        t5_lbl = f"{sym}{t5_val:g}"
        free_lbl = f"Free ({sym}0)"
        budget_lbl = f"Budget (<{t1_lbl}/1M)"
        mid_lbl = f"Mid-Tier ({t1_lbl}–{t5_lbl}/1M)"
        flag_lbl = f"Flagship (>{t5_lbl}/1M)"
        for m in raw_models:
            p = float(m.get("input_price_per_1m_tokens") or 0.0)
            if p == 0:
                grp = free_lbl
            elif p < 1.0:
                grp = budget_lbl
            elif p <= 5.0:
                grp = mid_lbl
            else:
                grp = flag_lbl
            grouped.setdefault(grp, []).append(m)

    elif report_type == "Capability Coverage":
        cap_checks = {
            "Tool Calling / Agentic": lambda m: bool(m.get("supports_tool_use")),
            "Step Reasoning (CoT)": lambda m: bool(m.get("supports_reasoning")),
            "Vision / Multimodal": lambda m: "image" in (m.get("input_modalities") or "").lower(),
            "Free / Open Tier": lambda m: bool(m.get("is_free")) or float(m.get("input_price_per_1m_tokens") or 0) == 0,
        }
        for label, fn in cap_checks.items():
            grouped[label] = [m for m in raw_models if fn(m)]

    elif report_type == "Rating Distribution":
        for m in raw_models:
            r = m.get("avg_rating")
            if r is None or float(r) == 0.0:
                grp = "Unrated"
            else:
                rf = float(r)
                if rf >= 4.5:
                    grp = "★ 4.5 – 5.0 (Exceptional)"
                elif rf >= 4.0:
                    grp = "★ 4.0 – 4.4 (Strong)"
                elif rf >= 3.5:
                    grp = "★ 3.5 – 3.9 (Moderate)"
                else:
                    grp = "★ < 3.5 (Developing)"
            grouped.setdefault(grp, []).append(m)

    return grouped


def calculate_model_costs(
    daily_requests: int,
    avg_input_tokens: int,
    avg_output_tokens: int,
    currency: str = "USD ($)",
    provider_filter: str = "All",
    free_only: bool = False,
) -> List[Dict[str, Any]]:
    """Compute monthly and yearly cost estimates across all catalog models in the requested currency."""
    filters: Dict[str, Any] = {}
    if free_only:
        filters["free"] = True
    if provider_filter and provider_filter != "All":
        filters["providers"] = [provider_filter]

    models = get_models(filters=filters, sort="Cost: Low to High", currency=currency)
    monthly_requests = int(daily_requests) * 30
    in_tok = int(avg_input_tokens)
    out_tok = int(avg_output_tokens)

    rows: List[Dict[str, Any]] = []
    for m in models:
        in_usd = float(m.get("input_price_usd") or 0.0)
        out_usd = float(m.get("output_price_usd") or 0.0)

        in_monthly_usd = monthly_requests * (in_tok / 1_000_000) * in_usd
        out_monthly_usd = monthly_requests * (out_tok / 1_000_000) * out_usd
        monthly_usd = in_monthly_usd + out_monthly_usd
        yearly_usd = monthly_usd * 12
        per_req_usd = ((in_tok / 1_000_000) * in_usd) + ((out_tok / 1_000_000) * out_usd)

        monthly_disp = convert_price(monthly_usd, currency)
        if monthly_disp is None:
            monthly_disp = monthly_usd
        yearly_disp = convert_price(yearly_usd, currency)
        if yearly_disp is None:
            yearly_disp = yearly_usd
        in_mo_disp = convert_price(in_monthly_usd, currency)
        if in_mo_disp is None:
            in_mo_disp = in_monthly_usd
        out_mo_disp = convert_price(out_monthly_usd, currency)
        if out_mo_disp is None:
            out_mo_disp = out_monthly_usd
        per_req_disp = convert_price(per_req_usd, currency)
        if per_req_disp is None:
            per_req_disp = per_req_usd

        in_disp = float(m.get("Input / 1M") or 0.0)
        out_disp = float(m.get("Output / 1M") or 0.0)
        sym = get_currency_info(currency)["symbol"]
        if bool(m.get("is_free")):
            per_req_str = "Free"
        elif per_req_disp == 0:
            per_req_str = f"{sym}0.0000"
        elif per_req_disp < 0.01:
            per_req_str = f"{sym}{per_req_disp:.5f}"
        else:
            per_req_str = f"{sym}{per_req_disp:.4f}"

        rows.append({
            "Model": m.get("Model", ""),
            "Provider": m.get("provider_name", ""),
            "Input / 1M": format_price_display(in_disp, currency),
            "Output / 1M": format_price_display(out_disp, currency),
            "Input Cost / mo": format_price_display(in_mo_disp, currency),
            "Output Cost / mo": format_price_display(out_mo_disp, currency),
            "Cost / Request": per_req_str,
            "Monthly Cost": format_price_display(monthly_disp, currency),
            "Yearly Cost": format_price_display(yearly_disp, currency),
            "_monthly_num": float(monthly_disp),
            "_is_free": bool(m.get("is_free")),
        })

    rows.sort(key=lambda x: x["_monthly_num"])
    return rows
