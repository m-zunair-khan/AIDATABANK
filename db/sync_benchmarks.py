"""
Live Benchmark Sync Utility (db/sync_benchmarks.py)
==================================================
Fetches real, verified benchmark scores from official public JSON feeds:
1. SWE-bench Verified (Official SWE-bench Leaderboard JSON on GitHub)
2. Chatbot Arena Elo (LMArena History JSON on GitHub)

Matches models strictly by normalized version_name / external_id (preserving
release tags like 0528, 2512, 2407 so distinct versions never collide) and
updates `benchmark_scores` in both the active MySQL database and the local
SQLite fallback database.
"""
import re
import sys
import sqlite3
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import db
from config import settings


SWE_BENCH_URL = "https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/master/data/leaderboards.json"
LMARENA_URL = "https://raw.githubusercontent.com/nakasyou/lmarena-history/main/output/scores.json"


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
    return s


def _extract_swe_verified() -> Dict[str, Tuple[float, str, str]]:
    """
    Returns {normalized_model_key: (best_score, raw_name, date)} from SWE-bench Verified.
    """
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
        # 1. Right side of '+' (e.g. "Sonar Foundation Agent + Claude 4.5 Opus")
        if "+" in raw_name:
            model_part = raw_name.split("+")[-1].strip()
            candidates.append(_normalize_slug(model_part))
        # 2. Full entry name (e.g. "Claude 4.5 Opus (high)", "o3 (2025-04-16)")
        candidates.append(_normalize_slug(raw_name))

        for key in list(candidates):
            if key.endswith(" instruct"):
                candidates.append(key[:-len(" instruct")].strip())

        for key in candidates:
            if key and (key not in out or val > out[key][0]):
                out[key] = (val, raw_name, eval_date)

    return out


def _extract_lmarena_elo() -> Tuple[Dict[str, Tuple[float, str]], str]:
    """
    Returns ({normalized_slug: (elo_score, raw_name)}, snapshot_date) from LMArena.
    Strips full date stamps (YYYY-MM-DD, YYYYMMDD, -MM-DD-experimental, -MM-YYYY)
    but preserves 4-digit release tags (e.g. -2407, -2512, -0528) to avoid false matches.
    """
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

        candidates = [_normalize_slug(raw_name)]
        # Strip full date stamps only (preserve 4-digit release tags like 2407, 2512, 0528)
        no_date = re.sub(r"-\d{8}$", "", raw_name)
        no_date = re.sub(r"-\d{4}-\d{2}-\d{2}$", "", no_date)
        no_date = re.sub(r"-\d{2}-\d{2}(-experimental)?$", "", no_date)
        no_date = re.sub(r"-\d{2}-20\d{2}$", "", no_date)  # e.g. command-a-03-2025
        candidates.append(_normalize_slug(no_date))

        for key in candidates:
            if key and (key not in out or val > out[key][0]):
                out[key] = (val, raw_name)

    fmt_date = (
        f"{latest_date[:4]}-{latest_date[4:6]}-{latest_date[6:8]}"
        if len(latest_date) == 8 else "2025-05-22"
    )
    return out, fmt_date


def _get_benchmark_id(name: str) -> Optional[int]:
    row = db.execute_query(
        "SELECT benchmark_id FROM benchmarks WHERE name = %s", (name,), fetch_one=True
    )
    return row["benchmark_id"] if row else None


def sync_live_benchmarks() -> Dict[str, Any]:
    """Fetch real SWE-bench Verified and LMArena Elo scores and update DB."""
    models = db.execute_query(
        "SELECT version_id, version_name, external_id FROM model_versions"
    )
    swe_id = _get_benchmark_id("SWE-bench Verified")
    arena_id = _get_benchmark_id("Chatbot Arena Elo")

    swe_map = _extract_swe_verified()
    arena_map, arena_date = _extract_lmarena_elo()

    swe_updates: List[Tuple[int, int, float, str, str]] = []
    arena_updates: List[Tuple[int, int, float, str, str]] = []

    for m in models:
        vid = m["version_id"]
        version_name = m["version_name"] or ""
        external_id = m.get("external_id") or ""
        ext_tail = external_id.split("/")[-1].split(":")[0]

        v_key = _normalize_slug(version_name)
        e_key = _normalize_slug(ext_tail)
        e_key_nodate = _normalize_slug(re.sub(r"-20\d{6}$", "", ext_tail))

        # --- Match SWE-bench Verified ---
        if swe_id:
            swe_hit = swe_map.get(v_key) or swe_map.get(e_key) or swe_map.get(e_key_nodate)
            if swe_hit:
                score, raw_name, eval_date = swe_hit
                swe_updates.append((vid, swe_id, score, eval_date, f"SWE-bench Official ({raw_name})"))

        # --- Match Chatbot Arena Elo ---
        if arena_id:
            arena_hit = arena_map.get(e_key) or arena_map.get(e_key_nodate) or arena_map.get(v_key)
            if arena_hit:
                elo, raw_name = arena_hit
                arena_updates.append((vid, arena_id, elo, arena_date, f"LMArena Official ({raw_name})"))

    # Apply to active DB (MySQL or SQLite)
    for vid, bid, score, dt, src in swe_updates + arena_updates:
        existing = db.execute_query(
            "SELECT score_id FROM benchmark_scores WHERE version_id = %s AND benchmark_id = %s",
            (vid, bid),
            fetch_one=True,
        )
        if existing:
            db.execute_query(
                "UPDATE benchmark_scores SET score = %s, evaluated_date = %s, source = %s WHERE score_id = %s",
                (score, dt, src, existing["score_id"]),
                fetch_all=False,
            )
        else:
            db.execute_query(
                "INSERT INTO benchmark_scores (version_id, benchmark_id, score, evaluated_date, source) "
                "VALUES (%s, %s, %s, %s, %s)",
                (vid, bid, score, dt, src),
                fetch_all=False,
            )

    # Also keep local SQLite fallback synced if active DB was MySQL
    if db.is_mysql() and settings.SQLITE_PATH.exists():
        conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=15)
        try:
            cur = conn.cursor()
            for vid, bid, score, dt, src in swe_updates + arena_updates:
                cur.execute(
                    "SELECT score_id FROM benchmark_scores WHERE version_id = ? AND benchmark_id = ?",
                    (vid, bid),
                )
                row = cur.fetchone()
                if row:
                    cur.execute(
                        "UPDATE benchmark_scores SET score = ?, evaluated_date = ?, source = ? WHERE score_id = ?",
                        (score, dt, src, row[0]),
                    )
                else:
                    cur.execute(
                        "INSERT INTO benchmark_scores (version_id, benchmark_id, score, evaluated_date, source) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (vid, bid, score, dt, src),
                    )
            conn.commit()
        finally:
            conn.close()

    return {
        "db_mode": db.get_db_mode(),
        "swe_bench_updated": len(swe_updates),
        "lmarena_updated": len(arena_updates),
        "swe_samples": swe_updates,
        "arena_samples": arena_updates,
    }


if __name__ == "__main__":
    print("[*] Fetching live benchmark data from SWE-bench & LMArena...")
    summary = sync_live_benchmarks()
    print(f"[+] DB Mode: {summary['db_mode']}")
    print(f"[+] Updated SWE-bench Verified scores: {summary['swe_bench_updated']} models")
    for s in summary["swe_samples"]:
        print(f"    - version_id={s[0]} -> {s[2]}% ({s[4]})")
    print(f"[+] Updated Chatbot Arena Elo scores: {summary['lmarena_updated']} models")
    for a in summary["arena_samples"]:
        print(f"    - version_id={a[0]} -> {a[2]} Elo ({a[4]})")
