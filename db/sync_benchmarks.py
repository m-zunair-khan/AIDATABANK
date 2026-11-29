"""
Live Benchmark Sync Utility (db/sync_benchmarks.py)
==================================================
Fetches real, verified benchmark scores from official public feeds:
1. SWE-bench Verified (Official SWE-bench Leaderboard JSON on GitHub)
2. Chatbot Arena Elo (LMArena History JSON on GitHub)
3. HumanEval (Official EvalPlus Leaderboard JSON on GitHub)
4. MMLU, GSM8K, MATH, GPQA Diamond, AIME 2024, ARC-AGI (Official Epoch AI Benchmark Archive)

Matches models by normalized version_name / external_id (preserving release tags
like 0528, 2512, 2407 so distinct versions never collide) and batch-updates
`benchmark_scores` in both the active MySQL database and the local SQLite fallback.
"""
import csv
import io
import re
import sqlite3
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import db
from config import settings


SWE_BENCH_URL = "https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/master/data/leaderboards.json"
LMARENA_URL = "https://raw.githubusercontent.com/nakasyou/lmarena-history/main/output/scores.json"
EVALPLUS_URL = "https://raw.githubusercontent.com/evalplus/evalplus.github.io/main/results.json"
EPOCH_BENCH_URL = "https://epoch.ai/data/benchmark_data.zip"


def _normalize_slug(name: str) -> str:
    """Normalize a model name slug while preserving version numbers and '+'."""
    s = (name or "").lower().strip()
    # Remove parenthetical notes like (high), (medium), (08-2024), (2025-04-16)
    s = re.sub(r"\([^)]*\)", "", s)
    # Replace '+' with ' plus ' so Command R+ != Command R
    s = s.replace("+", " plus ")
    # Keep dots between digits (e.g. 3.5, 4.5) by replacing other punctuation with spaces
    s = re.sub(r"[^a-z0-9.]+", " ", s)
    # Strip trailing/leading dots not between digits
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", s)
    s = " ".join(s.split())
    # Normalize "claude 4.5 opus" -> "claude opus 4.5" to match DB naming
    s = re.sub(r"\bclaude (\d+(?:\.\d+)?) (opus|sonnet|haiku)\b", r"claude \2 \1", s)
    # Normalize "claude 3 5 sonnet" -> "claude 3.5 sonnet" / "claude sonnet 3.5"
    s = re.sub(r"\bclaude (\d) (\d) (opus|sonnet|haiku)\b", r"claude \3 \1.\2", s)
    return s


def _candidate_keys(raw_name: str) -> List[str]:
    """Generate normalized candidate keys stripping effort & full date stamps."""
    s = (raw_name or "").strip()
    if not s:
        return []
    # Strip provider prefix if present (e.g. openai/gpt-4o, amazon.nova-lite-v1:0)
    tail = s.split("/")[-1].split(":")[0]
    variants = [s, tail]
    for base in list(variants):
        # Strip reasoning effort suffixes (_high, _xhigh, _medium, _low, _none, _minimal)
        no_eff = re.sub(r"[_-](xhigh|high|medium|low|none|minimal|thinking)$", "", base, flags=re.IGNORECASE)
        variants.append(no_eff)
        # Strip full date stamps (YYYY-MM-DD, YYYYMMDD, -MM-YYYY)
        no_dt = re.sub(r"[-_ ]20\d{2}-\d{2}-\d{2}$", "", no_eff)
        no_dt = re.sub(r"[-_]20\d{6}$", "", no_dt)
        no_dt = re.sub(r"[-_]\d{2}-20\d{2}$", "", no_dt)
        variants.append(no_dt)
        # Convert claude-sonnet-4-5 -> claude sonnet 4.5
        c_dot = re.sub(r"\bclaude-(opus|sonnet|haiku)-(\d)-(\d)\b", r"claude-\1-\2.\3", no_dt, flags=re.IGNORECASE)
        variants.append(c_dot)

    keys: List[str] = []
    seen = set()
    for v in variants:
        k = _normalize_slug(v)
        if k and k not in seen:
            seen.add(k)
            keys.append(k)
        if k.endswith(" instruct"):
            k2 = k[:-len(" instruct")].strip()
            if k2 and k2 not in seen:
                seen.add(k2)
                keys.append(k2)
    return keys


def _extract_swe_verified() -> Dict[str, Tuple[float, str, str]]:
    """Returns {normalized_model_key: (best_score, raw_name, date)} from SWE-bench Verified."""
    resp = requests.get(SWE_BENCH_URL, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    verified = next(
        (lb.get("results", []) for lb in data.get("leaderboards", []) if lb.get("name") == "Verified"),
        [],
    )
    out: Dict[str, Tuple[float, str, str]] = {}

    for entry in verified:
        raw_name = entry.get("name", "")
        score = entry.get("resolved")
        eval_date = entry.get("date") or "2026-01-01"
        if score is None:
            continue
        val = round(float(score), 2)

        candidates = []
        if "+" in raw_name:
            candidates.extend(_candidate_keys(raw_name.split("+")[-1].strip()))
        candidates.extend(_candidate_keys(raw_name))

        for key in candidates:
            if key and (key not in out or val > out[key][0]):
                out[key] = (val, raw_name, eval_date)

    return out


def _extract_lmarena_elo() -> Tuple[Dict[str, Tuple[float, str]], str]:
    """Returns ({normalized_slug: (elo_score, raw_name)}, snapshot_date) from LMArena."""
    resp = requests.get(LMARENA_URL, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    latest_date = sorted(data.keys())[-1]
    overall = data[latest_date].get("text", {}).get("overall", {})
    out: Dict[str, Tuple[float, str]] = {}

    for raw_name, elo in overall.items():
        if not isinstance(elo, (int, float)):
            continue
        val = round(float(elo), 1)
        for key in _candidate_keys(raw_name):
            if key and (key not in out or val > out[key][0]):
                out[key] = (val, raw_name)

    fmt_date = (
        f"{latest_date[:4]}-{latest_date[4:6]}-{latest_date[6:8]}"
        if len(latest_date) == 8 else "2025-05-22"
    )
    return out, fmt_date


def _extract_evalplus_humaneval() -> Dict[str, Tuple[float, str, str]]:
    """Returns {normalized_slug: (humaneval_score, raw_name, date)} from EvalPlus."""
    resp = requests.get(EVALPLUS_URL, timeout=25)
    resp.raise_for_status()
    data = resp.json()
    out: Dict[str, Tuple[float, str, str]] = {}
    for raw_name, info in data.items():
        if not isinstance(info, dict):
            continue
        pass1 = info.get("pass@1") or {}
        score = pass1.get("humaneval")
        if not isinstance(score, (int, float)):
            continue
        val = round(float(score), 2)
        for key in _candidate_keys(raw_name):
            if key and (key not in out or val > out[key][0]):
                out[key] = (val, raw_name, "2026-02-01")
    return out


def _extract_epoch_benchmarks() -> Dict[str, Dict[str, Tuple[float, str, str]]]:
    """
    Download Epoch AI's official benchmark_data.zip once and extract score maps
    for MMLU, GSM8K, MATH, GPQA Diamond, AIME 2024, and ARC-AGI.
    """
    resp = requests.get(EPOCH_BENCH_URL, timeout=45)
    resp.raise_for_status()
    zf = zipfile.ZipFile(io.BytesIO(resp.content))

    specs = [
        ("MMLU", "mmlu_external.csv", ["EM"], "Epoch AI Official (MMLU)"),
        ("GSM8K", "gsm8k_external.csv", ["EM"], "Epoch AI Official (GSM8K)"),
        ("MATH", "math_level_5.csv", ["Best score (across scorers)", "mean_score"], "Epoch AI Official (MATH-5)"),
        ("GPQA Diamond", "gpqa_diamond.csv", ["Best score (across scorers)", "mean_score"], "Epoch AI Official (GPQA)"),
        ("AIME 2024", "otis_mock_aime_2024_2025.csv", ["Best score (across scorers)", "mean_score"], "Epoch AI Official (AIME)"),
        ("ARC-AGI", "arc_agi_external.csv", ["Score"], "Epoch AI Official (ARC-AGI)"),
    ]

    results: Dict[str, Dict[str, Tuple[float, str, str]]] = {}
    for bench_name, csv_name, score_cols, src_prefix in specs:
        bench_map: Dict[str, Tuple[float, str, str]] = {}
        try:
            with zf.open(csv_name) as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8"))
                for row in reader:
                    raw_val = None
                    for sc in score_cols:
                        if row.get(sc) not in (None, ""):
                            try:
                                raw_val = float(row[sc])
                                break
                            except ValueError:
                                pass
                    if raw_val is None:
                        continue
                    # Epoch stores proportions in [0, 1]; convert to percentage [0, 100]
                    val = round(raw_val * 100.0 if raw_val <= 1.0 else raw_val, 2)
                    eval_date = (row.get("Release date") or "").strip()[:10] or "2026-02-01"
                    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", eval_date):
                        eval_date = "2026-02-01"

                    model_ver = (row.get("Model version") or "").strip()
                    model_disp = (row.get("Name") or "").strip()
                    raw_label = model_ver or model_disp
                    if not raw_label:
                        continue

                    keys = _candidate_keys(model_ver) + _candidate_keys(model_disp)
                    for key in keys:
                        if key and (key not in bench_map or val > bench_map[key][0]):
                            bench_map[key] = (val, f"{src_prefix}: {raw_label}", eval_date)
        except Exception:
            pass
        results[bench_name] = bench_map

    return results


def _get_benchmark_map() -> Dict[str, int]:
    rows = db.execute_query("SELECT benchmark_id, name FROM benchmarks")
    return {r["name"]: int(r["benchmark_id"]) for r in rows}


def sync_live_benchmarks() -> Dict[str, Any]:
    """Fetch real scores from SWE-bench, LMArena, EvalPlus, and Epoch AI and batch-update DB."""
    models = db.execute_query(
        "SELECT version_id, version_name, external_id FROM model_versions"
    )
    bm_ids = _get_benchmark_map()

    # Fetch all official feeds (resilient per-source)
    swe_map: Dict[str, Tuple[float, str, str]] = {}
    arena_map: Dict[str, Tuple[float, str]] = {}
    arena_date = "2026-02-15"
    humaneval_map: Dict[str, Tuple[float, str, str]] = {}
    epoch_maps: Dict[str, Dict[str, Tuple[float, str, str]]] = {}

    try:
        swe_map = _extract_swe_verified()
    except Exception:
        pass
    try:
        arena_map, arena_date = _extract_lmarena_elo()
    except Exception:
        pass
    try:
        humaneval_map = _extract_evalplus_humaneval()
    except Exception:
        pass
    try:
        epoch_maps = _extract_epoch_benchmarks()
    except Exception:
        pass

    updates_by_bench: Dict[str, List[Tuple[int, int, float, str, str]]] = {
        "SWE-bench Verified": [],
        "Chatbot Arena Elo": [],
        "HumanEval": [],
        "MMLU": [],
        "GSM8K": [],
        "MATH": [],
        "GPQA Diamond": [],
        "AIME 2024": [],
        "ARC-AGI": [],
    }

    for m in models:
        vid = int(m["version_id"])
        version_name = m["version_name"] or ""
        external_id = m.get("external_id") or ""
        ext_tail = external_id.split("/")[-1].split(":")[0]

        m_keys = _candidate_keys(version_name) + _candidate_keys(ext_tail)
        # Deduplicate while preserving priority order
        ordered_keys: List[str] = []
        seen_k = set()
        for k in m_keys:
            if k not in seen_k:
                seen_k.add(k)
                ordered_keys.append(k)

        def _first_hit(score_map: Dict[str, Any]) -> Optional[Any]:
            for k in ordered_keys:
                if k in score_map:
                    return score_map[k]
            return None

        if "SWE-bench Verified" in bm_ids and swe_map:
            hit = _first_hit(swe_map)
            if hit:
                score, raw_name, eval_date = hit
                updates_by_bench["SWE-bench Verified"].append(
                    (vid, bm_ids["SWE-bench Verified"], score, eval_date, f"SWE-bench Official ({raw_name})")
                )

        if "Chatbot Arena Elo" in bm_ids and arena_map:
            hit = _first_hit(arena_map)
            if hit:
                elo, raw_name = hit
                updates_by_bench["Chatbot Arena Elo"].append(
                    (vid, bm_ids["Chatbot Arena Elo"], elo, arena_date, f"LMArena Official ({raw_name})")
                )

        if "HumanEval" in bm_ids and humaneval_map:
            hit = _first_hit(humaneval_map)
            if hit:
                score, raw_name, eval_date = hit
                updates_by_bench["HumanEval"].append(
                    (vid, bm_ids["HumanEval"], score, eval_date, f"EvalPlus Official ({raw_name})")
                )

        for b_name, b_map in epoch_maps.items():
            if b_name in bm_ids and b_map:
                hit = _first_hit(b_map)
                if hit:
                    score, src_label, eval_date = hit
                    updates_by_bench[b_name].append(
                        (vid, bm_ids[b_name], score, eval_date, src_label[:200])
                    )

    all_updates = [item for lst in updates_by_bench.values() for item in lst]

    # Batch-apply to active DB (MySQL or SQLite)
    existing_rows = db.execute_query("SELECT score_id, version_id, benchmark_id FROM benchmark_scores")
    existing_map = {(int(r["version_id"]), int(r["benchmark_id"])): int(r["score_id"]) for r in existing_rows}

    to_update = []
    to_insert = []
    for vid, bid, score, dt, src in all_updates:
        sid = existing_map.get((vid, bid))
        if sid:
            to_update.append((score, dt, src, sid))
        else:
            to_insert.append((vid, bid, score, dt, src))

    if to_update:
        db.execute_many(
            "UPDATE benchmark_scores SET score = %s, evaluated_date = %s, source = %s WHERE score_id = %s",
            to_update,
        )
    if to_insert:
        db.execute_many(
            "INSERT INTO benchmark_scores (version_id, benchmark_id, score, evaluated_date, source) VALUES (%s, %s, %s, %s, %s)",
            to_insert,
        )

    # Also keep local SQLite fallback synced if active DB was MySQL
    if db.is_mysql() and settings.SQLITE_PATH.exists() and all_updates:
        conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=15)
        try:
            cur = conn.cursor()
            cur.execute("SELECT score_id, version_id, benchmark_id FROM benchmark_scores")
            sq_map = {(int(r[1]), int(r[2])): int(r[0]) for r in cur.fetchall()}
            sq_upd = []
            sq_ins = []
            for vid, bid, score, dt, src in all_updates:
                sid = sq_map.get((vid, bid))
                if sid:
                    sq_upd.append((score, dt, src, sid))
                else:
                    sq_ins.append((vid, bid, score, dt, src))
            if sq_upd:
                cur.executemany(
                    "UPDATE benchmark_scores SET score = ?, evaluated_date = ?, source = ? WHERE score_id = ?",
                    sq_upd,
                )
            if sq_ins:
                cur.executemany(
                    "INSERT INTO benchmark_scores (version_id, benchmark_id, score, evaluated_date, source) VALUES (?, ?, ?, ?, ?)",
                    sq_ins,
                )
            conn.commit()
        finally:
            conn.close()

    by_benchmark = {k: len(v) for k, v in updates_by_bench.items()}
    return {
        "db_mode": db.get_db_mode(),
        "swe_bench_updated": by_benchmark["SWE-bench Verified"],
        "lmarena_updated": by_benchmark["Chatbot Arena Elo"],
        "total_updated": len(all_updates),
        "by_benchmark": by_benchmark,
        "swe_samples": updates_by_bench["SWE-bench Verified"],
        "arena_samples": updates_by_bench["Chatbot Arena Elo"],
    }


if __name__ == "__main__":
    print("[*] Fetching live official benchmarks (SWE-bench, LMArena, EvalPlus, Epoch AI)...")
    summary = sync_live_benchmarks()
    print(f"[+] DB Mode: {summary['db_mode']}")
    print(f"[+] Total Official Scores Synced: {summary['total_updated']}")
    for bname, cnt in summary["by_benchmark"].items():
        print(f"    - {bname}: {cnt} models")
