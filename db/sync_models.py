"""
Live Model Catalog Sync Utility (db/sync_models.py)
===================================================
Fetches live models from OpenRouter's public `/api/v1/models` API, filters to
models belonging to our 9 registered providers, skips duplicates/batch variants,
and inserts new `model_versions`, `pricing_history`, `api_endpoints`, and
`model_capabilities` rows into the active database (plus local SQLite fallback).
Afterwards, runs `sync_live_benchmarks()` and rebuilds DSA search indexes.
"""
import datetime
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import db
from config import settings
from db.sync_benchmarks import sync_live_benchmarks


OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"

PROVIDER_PREFIX_MAP: Dict[str, str] = {
    "qwen": "Alibaba Qwen",
    "anthropic": "Anthropic",
    "cohere": "Cohere",
    "deepseek": "DeepSeek",
    "google": "Google",
    "meta-llama": "Meta",
    "mistralai": "Mistral AI",
    "openai": "OpenAI",
    "x-ai": "xAI",
}


def _clean_version_name(raw_name: str, provider_name: str) -> str:
    """Strip 'Provider: ' prefix from OpenRouter display names to match DB style."""
    name = (raw_name or "").strip()
    if ":" in name:
        prefix, rest = name.split(":", 1)
        if len(prefix) < 25:
            name = rest.strip()
    return name[:120]


def _pick_family_id(ext_id: str, vname: str, provider_name: str, family_lookup: Dict[Tuple[str, str], int], provider_default_family: Dict[str, int]) -> Optional[int]:
    """Map an OpenRouter model to the closest existing model_families row."""
    low_id = ext_id.lower()
    low_name = vname.lower()
    if provider_name == "Google" and "gemma" in (low_id + " " + low_name):
        return family_lookup.get(("Google", "Gemma")) or provider_default_family.get(provider_name)
    if provider_name == "OpenAI" and re.match(r"^openai/o[134]\b", low_id):
        return family_lookup.get(("OpenAI", "OpenAI o-series")) or provider_default_family.get(provider_name)
    return provider_default_family.get(provider_name)


def _normalize_modalities(mods: Any, default: str = "text") -> str:
    if isinstance(mods, list) and mods:
        cleaned = [str(m).strip().lower() for m in mods if m]
        return ",".join(cleaned)[:100] or default
    if isinstance(mods, str) and mods.strip():
        return mods.strip().lower()[:100]
    return default


def sync_openrouter_models(max_new: int = 200) -> Dict[str, Any]:
    """
    Fetch OpenRouter models matching our 9 providers and insert any new ones.
    Returns summary dict with counts.
    """
    resp = requests.get(OPENROUTER_MODELS_URL, headers={"User-Agent": "NexusAI-Registry/1.0"}, timeout=25)
    resp.raise_for_status()
    api_models: List[Dict[str, Any]] = resp.json().get("data", [])

    # Build lookups from active DB
    fam_rows = db.execute_query(
        """
        SELECT mf.family_id, mf.name AS family_name, p.name AS provider_name
        FROM model_families mf
        JOIN providers p ON mf.provider_id = p.provider_id
        ORDER BY mf.family_id
        """
    )
    family_lookup: Dict[Tuple[str, str], int] = {}
    provider_default_family: Dict[str, int] = {}
    for r in fam_rows:
        family_lookup[(r["provider_name"], r["family_name"])] = r["family_id"]
        provider_default_family.setdefault(r["provider_name"], r["family_id"])

    existing_ext = {
        r["external_id"]
        for r in db.execute_query("SELECT external_id FROM model_versions WHERE external_id IS NOT NULL")
    }
    existing_names = {
        (r["version_name"] or "").strip().lower()
        for r in db.execute_query("SELECT version_name FROM model_versions")
    }

    added = 0
    skipped = 0
    new_sqlite_records: List[Dict[str, Any]] = []

    for m in api_models:
        if added >= max_new:
            break

        ext_id = (m.get("id") or "").strip()
        if not ext_id or "/" not in ext_id:
            continue
        # Skip batch/variant suffixes
        if any(tag in ext_id for tag in (":batch", ":extended")):
            skipped += 1
            continue

        prefix = ext_id.split("/", 1)[0].lower()
        provider_name = PROVIDER_PREFIX_MAP.get(prefix)
        if not provider_name:
            continue

        vname = _clean_version_name(m.get("name") or ext_id.split("/", 1)[1], provider_name)
        if not vname:
            continue

        if ext_id in existing_ext or vname.lower() in existing_names:
            skipped += 1
            continue

        family_id = _pick_family_id(ext_id, vname, provider_name, family_lookup, provider_default_family)
        if not family_id:
            continue

        ctx_len = int(m.get("context_length") or 128000)
        if ctx_len <= 0:
            ctx_len = 128000

        top_prov = m.get("top_provider") or {}
        max_out = int(top_prov.get("max_completion_tokens") or 8192)
        if max_out <= 0:
            max_out = 8192

        pricing = m.get("pricing") or {}
        try:
            in_per_tok = float(pricing.get("prompt") or 0.0)
            out_per_tok = float(pricing.get("completion") or 0.0)
        except (TypeError, ValueError):
            in_per_tok, out_per_tok = 0.0, 0.0

        # Guard against negative sentinel prices (-1 in OpenRouter for router/auto models)
        if in_per_tok < 0 or out_per_tok < 0:
            skipped += 1
            continue

        in_price_1m = round(in_per_tok * 1_000_000, 4)
        out_price_1m = round(out_per_tok * 1_000_000, 4)
        is_free = 1 if (in_price_1m == 0.0 and out_price_1m == 0.0) else 0

        arch = m.get("architecture") or {}
        in_mod = _normalize_modalities(arch.get("input_modalities"), "text")
        out_mod = _normalize_modalities(arch.get("output_modalities"), "text")

        sup_params = {str(p).lower() for p in (m.get("supported_parameters") or [])}
        supports_tool = 1 if ("tools" in sup_params or "tool_choice" in sup_params) else 0
        supports_reason = 1 if ("reasoning" in sup_params or "include_reasoning" in sup_params or bool(m.get("reasoning"))) else 0
        supports_struct = 1 if ("structured_outputs" in sup_params or "response_format" in sup_params) else 1

        created_ts = m.get("created")
        if created_ts:
            try:
                rel_date = datetime.datetime.fromtimestamp(int(created_ts), datetime.timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                rel_date = datetime.date.today().isoformat()
        else:
            rel_date = datetime.date.today().isoformat()

        desc = (m.get("description") or f"{vname} by {provider_name}.").strip()[:1000]

        res = db.execute_query(
            """
            INSERT INTO model_versions (
                family_id, version_name, external_id, release_date, status,
                context_length, max_output_tokens, input_modalities, output_modalities,
                is_free, has_free_tier, supports_tool_use, supports_reasoning,
                supports_structured_output, description
            ) VALUES (%s, %s, %s, %s, 'active', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                family_id, vname, ext_id, rel_date, ctx_len, max_out,
                in_mod, out_mod, is_free, is_free,
                supports_tool, supports_reason, supports_struct, desc,
            ),
            fetch_all=False,
        )

        vid = res.get("last_id") if isinstance(res, dict) else None
        if not vid:
            row = db.execute_query("SELECT version_id FROM model_versions WHERE external_id = %s", (ext_id,), fetch_one=True)
            vid = row["version_id"] if row else None

        if not vid:
            continue

        today_str = datetime.date.today().isoformat()
        db.execute_query(
            """
            INSERT INTO pricing_history (version_id, input_price_per_1m_tokens, output_price_per_1m_tokens, effective_date)
            VALUES (%s, %s, %s, %s)
            """,
            (vid, in_price_1m, out_price_1m, today_str),
            fetch_all=False,
        )

        db.execute_query(
            """
            INSERT INTO api_endpoints (version_id, base_url, auth_type, documentation_url, rate_limit_rpm)
            VALUES (%s, %s, 'api_key', %s, 500)
            """,
            (vid, f"https://openrouter.ai/api/v1/chat/completions#{ext_id}", f"https://openrouter.ai/{ext_id}"),
            fetch_all=False,
        )

        # Map capabilities
        cap_ids: List[int] = []
        if "image" in in_mod:
            cap_ids.append(1)  # Vision
        if supports_tool:
            cap_ids.append(3)  # Tool Calling
        if supports_reason:
            cap_ids.append(4)  # Reasoning
        if supports_struct:
            cap_ids.append(5)  # Structured JSON
        if "audio" in in_mod:
            cap_ids.append(7)  # Audio Input
        if ctx_len >= 1_000_000:
            cap_ids.append(8)  # Ultra Long Context

        for cid in cap_ids:
            try:
                db.execute_query(
                    "INSERT INTO model_capabilities (version_id, capability_id) VALUES (%s, %s)",
                    (vid, cid),
                    fetch_all=False,
                )
            except Exception:
                pass

        new_sqlite_records.append({
            "family_id": family_id, "vname": vname, "ext_id": ext_id, "rel_date": rel_date,
            "ctx_len": ctx_len, "max_out": max_out, "in_mod": in_mod, "out_mod": out_mod,
            "is_free": is_free, "supports_tool": supports_tool, "supports_reason": supports_reason,
            "supports_struct": supports_struct, "desc": desc, "in_price_1m": in_price_1m,
            "out_price_1m": out_price_1m, "today_str": today_str, "cap_ids": cap_ids,
        })

        existing_ext.add(ext_id)
        existing_names.add(vname.lower())
        added += 1

    # Keep SQLite fallback synced when MySQL is active
    if db.is_mysql() and new_sqlite_records and settings.SQLITE_PATH.exists():
        conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=20)
        try:
            cur = conn.cursor()
            for r in new_sqlite_records:
                cur.execute(
                    "SELECT version_id FROM model_versions WHERE external_id = ? OR LOWER(version_name) = ?",
                    (r["ext_id"], r["vname"].lower()),
                )
                if cur.fetchone():
                    continue
                cur.execute(
                    """
                    INSERT INTO model_versions (
                        family_id, version_name, external_id, release_date, status,
                        context_length, max_output_tokens, input_modalities, output_modalities,
                        is_free, has_free_tier, supports_tool_use, supports_reasoning,
                        supports_structured_output, description
                    ) VALUES (?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        r["family_id"], r["vname"], r["ext_id"], r["rel_date"], r["ctx_len"], r["max_out"],
                        r["in_mod"], r["out_mod"], r["is_free"], r["is_free"],
                        r["supports_tool"], r["supports_reason"], r["supports_struct"], r["desc"],
                    ),
                )
                svid = cur.lastrowid
                cur.execute(
                    "INSERT INTO pricing_history (version_id, input_price_per_1m_tokens, output_price_per_1m_tokens, effective_date) VALUES (?, ?, ?, ?)",
                    (svid, r["in_price_1m"], r["out_price_1m"], r["today_str"]),
                )
                cur.execute(
                    "INSERT INTO api_endpoints (version_id, base_url, auth_type, documentation_url, rate_limit_rpm) VALUES (?, ?, 'api_key', ?, 500)",
                    (svid, f"https://openrouter.ai/api/v1/chat/completions#{r['ext_id']}", f"https://openrouter.ai/{r['ext_id']}"),
                )
                for cid in r["cap_ids"]:
                    cur.execute(
                        "INSERT OR IGNORE INTO model_capabilities (version_id, capability_id) VALUES (?, ?)",
                        (svid, cid),
                    )
            conn.commit()
        finally:
            conn.close()

    # Sync live benchmarks for newly added + existing models
    bench_res = sync_live_benchmarks()

    # Rebuild DSA indexes
    try:
        from backend.auth import rebuild_dsa_indexes_admin
        rebuild_dsa_indexes_admin()
    except Exception:
        pass

    return {
        "added": added,
        "skipped": skipped,
        "swe_bench_updated": bench_res.get("swe_bench_updated", 0),
        "lmarena_updated": bench_res.get("lmarena_updated", 0),
        "db_mode": bench_res.get("db_mode", "SQLite"),
    }


if __name__ == "__main__":
    summary = sync_openrouter_models()
    print(f"OpenRouter Model Sync Complete: {summary}")
