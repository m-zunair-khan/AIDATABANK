"""
Authentication & Admin Management Module (backend/auth.py)
==========================================================
Provides:
- Salted PBKDF2-HMAC-SHA256 password hashing & constant-time verification
- User Sign-Up (unique username + optional unique email, role='user')
- User / Admin Login (matches username + password against `users` table)
- Automatic `users` table initialization & default admin seeding (MySQL + SQLite)
- Admin-only moderation helpers (approve/reject reviews, resolve incidents, list users)
"""
import datetime
import hashlib
import hmac
import os
import re
import secrets
import smtplib
import sqlite3
from email.message import EmailMessage
from typing import Any, Dict, List, Optional, Tuple

import db
from config import settings
from backend.services.dsa_manager import dsa_manager


_DEFAULT_ADMIN_USER = os.getenv("ADMIN_USERNAME", "admin")
_DEFAULT_ADMIN_PASS = os.getenv("ADMIN_PASSWORD", "Admin@123")
_USERS_INITIALIZED = False


def hash_password(password: str) -> str:
    """Hash a password with a random 16-byte salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored 'salt$hex' hash in constant time."""
    if not stored_hash or "$" not in stored_hash:
        return False
    salt, expected_hex = stored_hash.split("$", 1)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def ensure_users_table() -> None:
    """Create the `users` table if missing and seed the default admin account."""
    global _USERS_INITIALIZED
    if _USERS_INITIALIZED:
        return

    if db.is_mysql():
        db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id       INT            AUTO_INCREMENT PRIMARY KEY,
                username      VARCHAR(50)    NOT NULL UNIQUE,
                email         VARCHAR(120)   UNIQUE,
                password_hash VARCHAR(255)   NOT NULL,
                role          ENUM('user','admin') NOT NULL DEFAULT 'user',
                created_at    TIMESTAMP      DEFAULT CURRENT_TIMESTAMP,
                CONSTRAINT chk_users_username_len CHECK (CHAR_LENGTH(username) >= 3)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            fetch_all=False,
        )
    else:
        db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                username      TEXT NOT NULL UNIQUE,
                email         TEXT UNIQUE,
                password_hash TEXT NOT NULL,
                role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
                created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            fetch_all=False,
        )

    if db.is_mysql():
        db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                token_hash VARCHAR(64) PRIMARY KEY,
                user_id    INT         NOT NULL,
                expires_at DATETIME    NOT NULL,
                created_at TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_user_sessions_uid (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            fetch_all=False,
        )
    else:
        db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS user_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id    INTEGER NOT NULL,
                expires_at TEXT    NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            fetch_all=False,
        )

    if db.is_mysql():
        db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                token_id   INT         AUTO_INCREMENT PRIMARY KEY,
                user_id    INT         NOT NULL,
                code_hash  VARCHAR(64) NOT NULL,
                expires_at DATETIME    NOT NULL,
                attempts   INT         NOT NULL DEFAULT 0,
                used       TINYINT     NOT NULL DEFAULT 0,
                created_at TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_pw_reset_uid (user_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """,
            fetch_all=False,
        )
    else:
        db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS password_reset_tokens (
                token_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                code_hash  TEXT    NOT NULL,
                expires_at TEXT    NOT NULL,
                attempts   INTEGER NOT NULL DEFAULT 0,
                used       INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """,
            fetch_all=False,
        )

    # Ensure default admin exists
    existing_admin = db.execute_query(
        "SELECT user_id FROM users WHERE username = %s",
        (_DEFAULT_ADMIN_USER,),
        fetch_one=True,
    )
    admin_hash = hash_password(_DEFAULT_ADMIN_PASS)
    if not existing_admin:
        db.execute_query(
            "INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, 'admin')",
            (_DEFAULT_ADMIN_USER, "admin@nexusai.local", admin_hash),
            fetch_all=False,
        )

    # Keep SQLite fallback synced if MySQL is active
    if db.is_mysql() and settings.SQLITE_PATH.exists():
        conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=15)
        try:
            cur = conn.cursor()
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
                    username      TEXT NOT NULL UNIQUE,
                    email         TEXT UNIQUE,
                    password_hash TEXT NOT NULL,
                    role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
                    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cur.execute("SELECT user_id FROM users WHERE username = ?", (_DEFAULT_ADMIN_USER,))
            if not cur.fetchone():
                cur.execute(
                    "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, 'admin')",
                    (_DEFAULT_ADMIN_USER, "admin@nexusai.local", admin_hash),
                )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS user_sessions (
                    token_hash TEXT PRIMARY KEY,
                    user_id    INTEGER NOT NULL,
                    expires_at TEXT    NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS password_reset_tokens (
                    token_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id    INTEGER NOT NULL,
                    code_hash  TEXT    NOT NULL,
                    expires_at TEXT    NOT NULL,
                    attempts   INTEGER NOT NULL DEFAULT 0,
                    used       INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    _USERS_INITIALIZED = True


def register_user(
    username: str,
    password: str,
    email: Optional[str] = None,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Register a new user with a unique username (case-insensitive uniqueness, case-sensitive login)."""
    ensure_users_table()

    uname = (username or "").strip()
    mail = (email or "").strip().lower() or None

    if not re.fullmatch(r"[A-Za-z0-9_-]{3,50}", uname):
        return False, "Username must be 3–50 characters (letters, numbers, _ or - only).", None
    if len(password or "") < 6:
        return False, "Password must be at least 6 characters long.", None
    if mail and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", mail):
        return False, "Please enter a valid email address.", None

    existing_user = db.execute_query(
        "SELECT user_id, username FROM users WHERE LOWER(username) = LOWER(%s)",
        (uname,),
        fetch_one=True,
    )
    if existing_user:
        existing_name = existing_user.get("username", uname)
        if existing_name == uname:
            return False, f"Username '{uname}' is already taken. Please choose another.", None
        return (
            False,
            f"Username '{uname}' is already taken (matches existing '{existing_name}'). Please choose another.",
            None,
        )
    if mail and db.execute_query("SELECT user_id FROM users WHERE LOWER(email) = LOWER(%s)", (mail,), fetch_one=True):
        return False, "An account with this email already exists.", None

    pw_hash = hash_password(password)
    try:
        res = db.execute_query(
            "INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, 'user')",
            (uname, mail, pw_hash),
            fetch_all=False,
        )
    except Exception as exc:
        err_str = str(exc)
        if "1062" in err_str or "UNIQUE" in err_str.upper():
            return False, f"Username '{uname}' or email is already taken. Please choose another.", None
        raise

    uid = res.get("last_id") if isinstance(res, dict) else None
    if not uid:
        rows = db.execute_query(
            "SELECT user_id, username FROM users WHERE LOWER(username) = LOWER(%s)",
            (uname,),
            fetch_all=True,
        ) or []
        matched = next((r for r in rows if r.get("username") == uname), None)
        uid = matched["user_id"] if matched else None

    # Keep SQLite fallback synced when MySQL is active
    if db.is_mysql() and settings.SQLITE_PATH.exists():
        try:
            conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=15)
            cur = conn.cursor()
            cur.execute("SELECT user_id FROM users WHERE LOWER(username) = LOWER(?)", (uname,))
            sq_row = cur.fetchone()
            if not sq_row:
                cur.execute(
                    "INSERT INTO users (username, email, password_hash, role) VALUES (?, ?, ?, 'user')",
                    (uname, mail, pw_hash),
                )
            else:
                cur.execute(
                    "UPDATE users SET username = ?, email = ?, password_hash = ?, role = 'user' WHERE user_id = ?",
                    (uname, mail, pw_hash, sq_row[0]),
                )
            conn.commit()
            conn.close()
        except Exception:
            pass

    return True, "Account created successfully!", {
        "user_id": uid,
        "username": uname,
        "email": mail,
        "role": "user",
    }


def authenticate_user(username: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Authenticate a user or admin with exact case-sensitive username and password."""
    ensure_users_table()

    uname = (username or "").strip()
    if not uname or not password:
        return False, "Please enter both username and password.", None

    rows = db.execute_query(
        "SELECT user_id, username, email, password_hash, role FROM users WHERE LOWER(username) = LOWER(%s)",
        (uname,),
        fetch_all=True,
    ) or []
    # Enforce strict case-sensitive username matching across both MySQL (_ci) and SQLite
    row = next((r for r in rows if r.get("username") == uname), None)
    if not row or not verify_password(password, row.get("password_hash", "")):
        return False, "Invalid username or password. (Usernames and passwords are case-sensitive.)", None

    return True, f"Signed in as {row['username']}.", {
        "user_id": row["user_id"],
        "username": row["username"],
        "email": row.get("email"),
        "role": row.get("role", "user"),
    }


def create_session_token(user_id: int, ttl_days: int = 30) -> str:
    """Create a persistent DB-backed session token so logins survive browser refreshes."""
    ensure_users_table()
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires_at = (
        datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=ttl_days)
    ).strftime("%Y-%m-%d %H:%M:%S")
    try:
        db.execute_query(
            "INSERT INTO user_sessions (token_hash, user_id, expires_at) VALUES (%s, %s, %s)",
            (token_hash, user_id, expires_at),
            fetch_all=False,
        )
    except Exception:
        pass
    return token


def validate_session_token(token: str) -> Optional[Dict[str, Any]]:
    """Validate a session token and return the user dict if active and unexpired."""
    if not token or not isinstance(token, str):
        return None
    ensure_users_table()
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    try:
        row = db.execute_query(
            """
            SELECT u.user_id, u.username, u.email, u.role, s.expires_at
            FROM user_sessions s
            JOIN users u ON s.user_id = u.user_id
            WHERE s.token_hash = %s
            """,
            (token_hash,),
            fetch_one=True,
        )
        if not row:
            return None
        exp = str(row.get("expires_at", ""))
        if exp and exp < now_str:
            revoke_session_token(token)
            return None
        return {
            "user_id": row["user_id"],
            "username": row["username"],
            "email": row.get("email"),
            "role": row.get("role", "user"),
        }
    except Exception:
        return None


def revoke_session_token(token: Optional[str]) -> None:
    """Delete a session token from the database on sign-out."""
    if not token:
        return
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    try:
        db.execute_query(
            "DELETE FROM user_sessions WHERE token_hash = %s",
            (token_hash,),
            fetch_all=False,
        )
    except Exception:
        pass


# -----------------------------------------------------------------------------
# Admin-Only Database Helpers
# -----------------------------------------------------------------------------

def get_pending_reviews_admin() -> List[Dict[str, Any]]:
    """Return all unapproved user reviews awaiting admin moderation."""
    return db.execute_query(
        """
        SELECT ur.review_id, mv.version_name, ur.reviewer_name, ur.rating,
               ur.title, ur.review_text, ur.created_at
        FROM user_reviews ur
        JOIN model_versions mv ON ur.version_id = mv.version_id
        WHERE ur.is_approved = 0 OR ur.is_approved = FALSE
        ORDER BY ur.created_at DESC
        """
    )


def get_approved_reviews_admin(limit: int = 25) -> List[Dict[str, Any]]:
    """Return recently approved user reviews."""
    return db.execute_query(
        """
        SELECT ur.review_id, mv.version_name, ur.reviewer_name, ur.rating,
               ur.title, ur.review_text, ur.created_at
        FROM user_reviews ur
        JOIN model_versions mv ON ur.version_id = mv.version_id
        WHERE ur.is_approved = 1 OR ur.is_approved = TRUE
        ORDER BY ur.created_at DESC
        LIMIT %s
        """,
        (limit,),
    )


def set_review_approval(review_id: int, approved: bool) -> None:
    """Approve or reject (delete) a pending user review."""
    if approved:
        db.execute_query(
            "UPDATE user_reviews SET is_approved = 1 WHERE review_id = %s",
            (review_id,),
            fetch_all=False,
        )
    else:
        db.execute_query(
            "DELETE FROM user_reviews WHERE review_id = %s",
            (review_id,),
            fetch_all=False,
        )
    dsa_manager.cache_clear()


def get_all_incidents_admin() -> List[Dict[str, Any]]:
    """Return all error reports for admin triage."""
    return db.execute_query(
        """
        SELECT er.report_id, mv.version_name, er.reporter_name, er.error_type,
               er.severity, er.description, er.status, er.created_at, er.resolved_at
        FROM error_reports er
        JOIN model_versions mv ON er.version_id = mv.version_id
        ORDER BY er.created_at DESC
        """
    )


def update_incident_status_admin(report_id: int, new_status: str) -> None:
    """Update error report status (fires trg_error_resolve_timestamp in MySQL)."""
    allowed = ("open", "investigating", "confirmed", "resolved", "wont_fix")
    if new_status not in allowed:
        raise ValueError(f"Invalid status: {new_status}")
    if db.is_mysql():
        db.execute_query(
            "UPDATE error_reports SET status = %s WHERE report_id = %s",
            (new_status, report_id),
            fetch_all=False,
        )
    else:
        if new_status in ("resolved", "wont_fix"):
            db.execute_query(
                "UPDATE error_reports SET status = %s, resolved_at = CURRENT_TIMESTAMP WHERE report_id = %s",
                (new_status, report_id),
                fetch_all=False,
            )
        else:
            db.execute_query(
                "UPDATE error_reports SET status = %s WHERE report_id = %s",
                (new_status, report_id),
                fetch_all=False,
            )
    dsa_manager.cache_clear()


def get_all_users_admin() -> List[Dict[str, Any]]:
    """Return registered users (excluding password hashes)."""
    ensure_users_table()
    return db.execute_query(
        "SELECT user_id, username, email, role, created_at FROM users ORDER BY user_id ASC"
    )


def get_families_admin() -> List[Dict[str, Any]]:
    """Return all model families with provider names for admin model creation."""
    return db.execute_query(
        """
        SELECT mf.family_id, mf.name AS family_name, p.name AS provider_name
        FROM model_families mf
        JOIN providers p ON mf.provider_id = p.provider_id
        ORDER BY p.name, mf.name
        """
    )


def rebuild_dsa_indexes_admin() -> Dict[str, int]:
    """Flush cache and rebuild Trie + Sorted Index from the live database."""
    models = db.execute_query(
        """
        SELECT mv.version_id, mv.version_name, mv.context_length, mv.is_free,
               mf.name AS family_name, p.name AS provider_name,
               ph.input_price_per_1m_tokens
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
        """
    )
    dsa_manager.cache_clear()
    dsa_manager.build_autocomplete(models)
    dsa_manager.build_sorted_index(models)
    return {
        "trie_entries": len(dsa_manager.autocomplete_trie),
        "sorted_models": len(dsa_manager._sorted_models),
    }


def add_model_admin(
    family_id: int,
    version_name: str,
    external_id: str,
    context_length: int,
    max_output_tokens: int,
    input_price: float,
    output_price: float,
    supports_tool_use: bool = True,
    supports_reasoning: bool = False,
    description: str = "",
) -> Tuple[bool, str]:
    """Register a new model version + initial pricing_history row."""
    vname = (version_name or "").strip()
    ext = (external_id or "").strip()
    if not vname or not ext:
        return False, "Version name and External ID are required."
    if db.execute_query("SELECT version_id FROM model_versions WHERE external_id = %s", (ext,), fetch_one=True):
        return False, f"External ID '{ext}' already exists."

    is_free = 1 if (input_price == 0 and output_price == 0) else 0
    try:
        res = db.execute_query(
            """
            INSERT INTO model_versions (
                family_id, version_name, external_id, release_date, status,
                context_length, max_output_tokens, input_modalities, output_modalities,
                is_free, has_free_tier, supports_tool_use, supports_reasoning,
                supports_structured_output, description
            ) VALUES (%s, %s, %s, CURRENT_DATE, 'active', %s, %s, 'text', 'text', %s, %s, %s, %s, 1, %s)
            """,
            (
                family_id, vname, ext, int(context_length), int(max_output_tokens),
                is_free, is_free, int(supports_tool_use), int(supports_reasoning), description.strip(),
            ),
            fetch_all=False,
        )
    except Exception as exc:
        err_str = str(exc)
        if "1062" in err_str or "UNIQUE" in err_str.upper():
            return False, f"A model with External ID '{ext}' already exists."
        raise
    vid = res.get("last_id") if isinstance(res, dict) else None
    if not vid:
        row = db.execute_query("SELECT version_id FROM model_versions WHERE external_id = %s", (ext,), fetch_one=True)
        vid = row["version_id"] if row else None

    if vid:
        db.execute_query(
            """
            INSERT INTO pricing_history (version_id, input_price_per_1m_tokens, output_price_per_1m_tokens, effective_date)
            VALUES (%s, %s, %s, CURRENT_DATE)
            """,
            (vid, float(input_price), float(output_price)),
            fetch_all=False,
        )
    rebuild_dsa_indexes_admin()
    return True, f"Model '{vname}' added (version_id={vid})."


def add_model_price_snapshot_admin(
    version_id: int,
    input_price: float,
    output_price: float,
    effective_date: Optional[str] = None,
) -> Tuple[bool, str]:
    """Append a new dated pricing snapshot so previous prices stay preserved in pricing_history."""
    row = db.execute_query(
        "SELECT version_name FROM model_versions WHERE version_id = %s",
        (int(version_id),),
        fetch_one=True,
    )
    if not row:
        return False, "Selected model was not found."
    eff = (effective_date or "").strip() or datetime.date.today().isoformat()
    db.execute_query(
        """
        INSERT INTO pricing_history (version_id, input_price_per_1m_tokens, output_price_per_1m_tokens, effective_date, currency)
        VALUES (%s, %s, %s, %s, 'USD')
        """,
        (int(version_id), float(input_price), float(output_price), eff),
        fetch_all=False,
    )
    is_free = 1 if (float(input_price) == 0.0 and float(output_price) == 0.0) else 0
    db.execute_query(
        "UPDATE model_versions SET is_free = %s, has_free_tier = %s WHERE version_id = %s",
        (is_free, is_free, int(version_id)),
        fetch_all=False,
    )
    rebuild_dsa_indexes_admin()
    return True, f"Updated pricing for '{row['version_name']}' effective {eff} (previous price retained in history)."


def archive_model_admin(version_id: int) -> None:
    """Soft-delete: mark a model version as 'discontinued' so it stays in the DB but is hidden from public views."""
    db.execute_query(
        "UPDATE model_versions SET status = 'discontinued' WHERE version_id = %s",
        (version_id,),
        fetch_all=False,
    )
    rebuild_dsa_indexes_admin()


def restore_model_admin(version_id: int) -> None:
    """Restore a soft-deleted ('discontinued') model back to 'active' status."""
    db.execute_query(
        "UPDATE model_versions SET status = 'active' WHERE version_id = %s",
        (version_id,),
        fetch_all=False,
    )
    rebuild_dsa_indexes_admin()


def get_archived_models_admin() -> List[Dict[str, Any]]:
    """Return all models currently marked as discontinued/archived."""
    return db.execute_query(
        """
        SELECT mv.version_id, mv.version_name, mv.status, mv.release_date,
               mf.name AS family_name, p.name AS provider_name
        FROM model_versions mv
        JOIN model_families mf ON mv.family_id = mf.family_id
        JOIN providers p ON mf.provider_id = p.provider_id
        WHERE mv.status = 'discontinued'
        ORDER BY mv.version_name
        """
    )


def delete_model_admin(version_id: int) -> None:
    """Hard-delete a model version (CASCADE removes pricing, benchmarks, reviews, etc.)."""
    db.execute_query("DELETE FROM model_versions WHERE version_id = %s", (version_id,), fetch_all=False)
    rebuild_dsa_indexes_admin()


def get_benchmark_sync_status() -> List[Dict[str, Any]]:
    """Return per-benchmark: official count, seeded count, last synced date."""
    try:
        return db.execute_query(
            """
            SELECT
                b.benchmark_id,
                b.name AS benchmark_name,
                COUNT(CASE WHEN bs.source IS NOT NULL AND (
                    bs.source LIKE '%Official%' OR bs.source LIKE '%API%' OR bs.source LIKE '%Live%'
                    OR bs.source LIKE '%Epoch%' OR bs.source LIKE '%LMArena%' OR bs.source LIKE '%EvalPlus%'
                    OR bs.source LIKE '%SWE%' OR bs.source LIKE '%Verified%'
                ) THEN 1 END) AS official_count,
                COUNT(CASE WHEN bs.source IS NULL OR (
                    bs.source NOT LIKE '%Official%' AND bs.source NOT LIKE '%API%' AND bs.source NOT LIKE '%Live%'
                    AND bs.source NOT LIKE '%Epoch%' AND bs.source NOT LIKE '%LMArena%' AND bs.source NOT LIKE '%EvalPlus%'
                    AND bs.source NOT LIKE '%SWE%' AND bs.source NOT LIKE '%Verified%'
                ) THEN 1 END) AS seeded_count,
                COUNT(*) AS total_count,
                MAX(bs.evaluated_date) AS last_synced
            FROM benchmarks b
            LEFT JOIN benchmark_scores bs ON b.benchmark_id = bs.benchmark_id
            GROUP BY b.benchmark_id, b.name
            ORDER BY b.benchmark_id
            """
        )
    except Exception:
        return []


def get_search_analytics_admin() -> Dict[str, Any]:
    """Return top searched keywords and daily search volume for Audit Dashboard."""
    try:
        top_keywords = db.execute_query(
            """
            SELECT query_text, COUNT(*) AS searches
            FROM search_logs
            WHERE query_text IS NOT NULL AND TRIM(query_text) != ''
            GROUP BY query_text
            ORDER BY searches DESC
            LIMIT 20
            """
        )
    except Exception:
        top_keywords = []

    try:
        # Daily search volume (last 14 days)
        if db.is_mysql():
            daily_volume = db.execute_query(
                """
                SELECT DATE(created_at) AS day, COUNT(*) AS searches
                FROM search_logs
                GROUP BY DATE(created_at)
                ORDER BY day DESC
                LIMIT 14
                """
            )
        else:
            daily_volume = db.execute_query(
                """
                SELECT date(created_at) AS day, COUNT(*) AS searches
                FROM search_logs
                GROUP BY date(created_at)
                ORDER BY day DESC
                LIMIT 14
                """
            )
    except Exception:
        daily_volume = []

    try:
        if db.is_mysql():
            filter_usage = db.execute_query(
                """
                SELECT CAST(filters_applied AS CHAR(500)) AS filters_applied, COUNT(*) AS uses
                FROM search_logs
                WHERE filters_applied IS NOT NULL
                  AND CAST(filters_applied AS CHAR(500)) NOT IN ('null', '{}', '')
                GROUP BY CAST(filters_applied AS CHAR(500))
                ORDER BY uses DESC
                LIMIT 10
                """
            )
        else:
            filter_usage = db.execute_query(
                """
                SELECT filters_applied, COUNT(*) AS uses
                FROM search_logs
                WHERE filters_applied IS NOT NULL AND filters_applied != 'null' AND filters_applied != '{}' AND TRIM(filters_applied) != ''
                GROUP BY filters_applied
                ORDER BY uses DESC
                LIMIT 10
                """
            )
    except Exception:
        filter_usage = []

    return {
        "top_keywords": top_keywords,
        "daily_volume": daily_volume,
        "filter_usage": filter_usage,
    }


def get_comparison_analytics_admin() -> List[Dict[str, Any]]:
    """Return most-compared model pairs from comparison_logs."""
    try:
        return db.execute_query(
            """
            SELECT
                mv1.version_name AS model_a,
                mv2.version_name AS model_b,
                COUNT(*) AS comparisons
            FROM comparison_logs cl
            JOIN model_versions mv1 ON cl.version_id_1 = mv1.version_id
            JOIN model_versions mv2 ON cl.version_id_2 = mv2.version_id
            GROUP BY cl.version_id_1, cl.version_id_2, mv1.version_name, mv2.version_name
            ORDER BY comparisons DESC
            LIMIT 15
            """
        )
    except Exception:
        return []


def get_user_email(user_id: int) -> str:
    """Return the user's current email address or empty string."""
    ensure_users_table()
    try:
        row = db.execute_query("SELECT email FROM users WHERE user_id = %s", (user_id,), fetch_one=True)
        return (row.get("email") or "") if row else ""
    except Exception:
        return ""


def get_user_created_at(user_id: int) -> str:
    """Return the account creation date (YYYY-MM-DD) or empty string."""
    ensure_users_table()
    try:
        row = db.execute_query(
            "SELECT created_at FROM users WHERE user_id = %s", (user_id,), fetch_one=True
        )
        raw = row.get("created_at") if row else None
        return str(raw)[:10] if raw else ""
    except Exception:
        return ""


def update_user_email(user_id: int, new_email: str) -> Tuple[bool, str]:
    """Update a user's email address. Returns (success, message)."""
    ensure_users_table()
    mail = (new_email or "").strip().lower() or None
    if mail and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", mail):
        return False, "Please enter a valid email address."
    if mail:
        existing = db.execute_query(
            "SELECT user_id FROM users WHERE email = %s AND user_id != %s", (mail, user_id), fetch_one=True
        )
        if existing:
            return False, "This email is already linked to another account."
    db.execute_query(
        "UPDATE users SET email = %s WHERE user_id = %s", (mail, user_id), fetch_all=False
    )
    if db.is_mysql() and settings.SQLITE_PATH.exists():
        try:
            row = db.execute_query("SELECT username FROM users WHERE user_id = %s", (user_id,), fetch_one=True)
            if row:
                conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=15)
                conn.execute("UPDATE users SET email = ? WHERE username = ?", (mail, row["username"]))
                conn.commit()
                conn.close()
        except Exception:
            pass
    return True, "Email updated successfully."


def change_user_password(user_id: int, current_password: str, new_password: str) -> Tuple[bool, str]:
    """Verify current password then update to new hash. Returns (success, message)."""
    ensure_users_table()
    if len(new_password or "") < 6:
        return False, "New password must be at least 6 characters."
    row = db.execute_query(
        "SELECT username, password_hash FROM users WHERE user_id = %s", (user_id,), fetch_one=True
    )
    if not row or not verify_password(current_password, row.get("password_hash", "")):
        return False, "Current password is incorrect."
    new_hash = hash_password(new_password)
    db.execute_query(
        "UPDATE users SET password_hash = %s WHERE user_id = %s", (new_hash, user_id), fetch_all=False
    )
    if db.is_mysql() and settings.SQLITE_PATH.exists():
        try:
            conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=15)
            conn.execute("UPDATE users SET password_hash = ? WHERE username = ?", (new_hash, row["username"]))
            conn.commit()
            conn.close()
        except Exception:
            pass
    return True, "Password changed successfully."


def _send_reset_email(to_email: str, username: str, code: str) -> None:
    """Send a 6-digit password reset code via SMTP (STARTTLS on 587 or SSL on 465)."""
    msg = EmailMessage()
    msg["Subject"] = "NEXUS AI — Your Password Reset Verification Code"
    msg["From"] = settings.SMTP_FROM or settings.SMTP_USER
    msg["To"] = to_email
    msg.set_content(
        f"Hi @{username},\n\n"
        f"Your NEXUS AI password reset verification code is: {code}\n\n"
        "This code expires in 15 minutes. If you did not request a password reset, you can safely ignore this email.\n"
    )
    msg.add_alternative(
        f"""
        <div style="font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;max-width:480px;margin:0 auto;padding:24px;border:1px solid #e5e5ea;border-radius:16px;">
            <h2 style="margin:0 0 8px 0;color:#1d1d1f;">NEXUS AI Password Reset</h2>
            <p style="color:#424245;font-size:15px;line-height:1.5;">Hi <b>@{username}</b>, use this 6-digit verification code to reset your password:</p>
            <div style="font-size:32px;font-weight:700;letter-spacing:6px;color:#0071e3;background:#f5f5f7;padding:14px 20px;border-radius:12px;text-align:center;margin:18px 0;">
                {code}
            </div>
            <p style="color:#6e6e73;font-size:13px;margin:0;">This code expires in 15 minutes. If you did not request this, you can safely ignore this email.</p>
        </div>
        """,
        subtype="html",
    )
    if int(settings.SMTP_PORT) == 465:
        with smtplib.SMTP_SSL(settings.SMTP_HOST, int(settings.SMTP_PORT), timeout=15) as server:
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.SMTP_HOST, int(settings.SMTP_PORT), timeout=15) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)


def request_password_reset(username: str, email: str) -> Tuple[bool, str]:
    """
    Create a 15-minute 6-digit password reset code and email it to the user's registered email.
    Never returns or exposes the verification code to the UI.
    """
    ensure_users_table()
    if not (settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD):
        return False, "Email delivery is not configured yet. Add SMTP_HOST, SMTP_USER, and SMTP_PASSWORD to .env / Streamlit Secrets."

    uname = (username or "").strip()
    mail = (email or "").strip().lower()
    if not uname or not mail:
        return False, "Please enter both your username and registered email address."

    user = db.execute_query(
        "SELECT user_id, username, email FROM users WHERE LOWER(username) = LOWER(%s)",
        (uname,),
        fetch_one=True,
    )
    if not user:
        return False, "No account found with that username and registered email."

    stored_email = str(user.get("email") or "").strip().lower()
    if not stored_email:
        return False, "This account does not have a registered email address. Contact an administrator to reset it."
    if stored_email != mail:
        return False, "No account found with that username and registered email."

    uid = int(user["user_id"])
    code = f"{secrets.randbelow(1_000_000):06d}"
    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    expires_dt = datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
    expires_str = expires_dt.strftime("%Y-%m-%d %H:%M:%S")

    db.execute_query("UPDATE password_reset_tokens SET used = 1 WHERE user_id = %s AND used = 0", (uid,), fetch_all=False)
    db.execute_query(
        "INSERT INTO password_reset_tokens (user_id, code_hash, expires_at) VALUES (%s, %s, %s)",
        (uid, code_hash, expires_str),
        fetch_all=False,
    )

    try:
        _send_reset_email(stored_email, user["username"], code)
        return True, f"A 6-digit verification code has been sent to {stored_email}. Check your inbox (and spam folder)."
    except Exception:
        db.execute_query("UPDATE password_reset_tokens SET used = 1 WHERE user_id = %s AND used = 0", (uid,), fetch_all=False)
        return False, "Could not send the verification email. Please verify your SMTP settings and try again."


def complete_password_reset(username: str, code: str, new_password: str) -> Tuple[bool, str]:
    """Verify the 6-digit reset code and update the user's password in MySQL + SQLite."""
    ensure_users_table()
    uname = (username or "").strip()
    cleaned_code = re.sub(r"\s+", "", code or "")
    if not uname:
        return False, "Username is required."
    if not re.fullmatch(r"\d{6}", cleaned_code):
        return False, "Please enter the 6-digit verification code."
    if len(new_password or "") < 6:
        return False, "New password must be at least 6 characters."

    user = db.execute_query(
        "SELECT user_id, username FROM users WHERE LOWER(username) = LOWER(%s)",
        (uname,),
        fetch_one=True,
    )
    if not user:
        return False, "Account not found."

    uid = int(user["user_id"])
    tok = db.execute_query(
        "SELECT token_id, code_hash, expires_at, attempts FROM password_reset_tokens "
        "WHERE user_id = %s AND used = 0 ORDER BY token_id DESC LIMIT 1",
        (uid,),
        fetch_one=True,
    )
    if not tok:
        return False, "No active reset code found. Please request a new verification code."

    exp = tok["expires_at"]
    if isinstance(exp, str):
        exp = datetime.datetime.strptime(exp[:19], "%Y-%m-%d %H:%M:%S")
    if exp < datetime.datetime.utcnow():
        db.execute_query("UPDATE password_reset_tokens SET used = 1 WHERE token_id = %s", (tok["token_id"],), fetch_all=False)
        return False, "Verification code has expired. Please request a new one."

    if int(tok.get("attempts") or 0) >= 5:
        db.execute_query("UPDATE password_reset_tokens SET used = 1 WHERE token_id = %s", (tok["token_id"],), fetch_all=False)
        return False, "Too many incorrect attempts. Please request a new verification code."

    expected_hash = tok["code_hash"]
    given_hash = hashlib.sha256(cleaned_code.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(given_hash, expected_hash):
        db.execute_query(
            "UPDATE password_reset_tokens SET attempts = attempts + 1 WHERE token_id = %s",
            (tok["token_id"],),
            fetch_all=False,
        )
        return False, "Incorrect verification code."

    new_hash = hash_password(new_password)
    db.execute_query("UPDATE users SET password_hash = %s WHERE user_id = %s", (new_hash, uid), fetch_all=False)
    db.execute_query("UPDATE password_reset_tokens SET used = 1 WHERE token_id = %s", (tok["token_id"],), fetch_all=False)
    db.execute_query("DELETE FROM user_sessions WHERE user_id = %s", (uid,), fetch_all=False)

    if db.is_mysql() and settings.SQLITE_PATH.exists():
        try:
            conn = sqlite3.connect(str(settings.SQLITE_PATH), timeout=15)
            conn.execute("UPDATE users SET password_hash = ? WHERE username = ?", (new_hash, user["username"]))
            conn.commit()
            conn.close()
        except Exception:
            pass

    return True, "Password reset successfully! You can now sign in with your new password."


def get_user_reviews(username: str) -> List[Dict[str, Any]]:
    """Return all reviews submitted by a specific username."""
    try:
        return db.execute_query(
            """
            SELECT ur.review_id, mv.version_name, ur.rating, ur.title,
                   ur.review_text, ur.is_approved, ur.created_at
            FROM user_reviews ur
            JOIN model_versions mv ON ur.version_id = mv.version_id
            WHERE ur.reviewer_name = %s
            ORDER BY ur.created_at DESC
            """,
            (username,),
        )
    except Exception:
        return []


def get_user_incidents(username: str) -> List[Dict[str, Any]]:
    """Return all incidents reported by a specific username."""
    try:
        return db.execute_query(
            """
            SELECT er.report_id, mv.version_name, er.error_type, er.severity,
                   er.description, er.status, er.created_at
            FROM error_reports er
            JOIN model_versions mv ON er.version_id = mv.version_id
            WHERE er.reporter_name = %s
            ORDER BY er.created_at DESC
            """,
            (username,),
        )
    except Exception:
        return []


def get_table_counts_admin() -> Dict[str, int]:
    """Return live row counts across all 18 database tables."""
    tables = [
        "providers", "model_families", "model_versions", "pricing_history",
        "api_endpoints", "capabilities", "model_capabilities", "benchmarks",
        "benchmark_scores", "use_cases", "model_use_cases", "tags",
        "model_tags", "user_reviews", "error_reports", "comparison_logs",
        "search_logs", "users",
    ]
    counts: Dict[str, int] = {}
    for t in tables:
        try:
            row = db.execute_query(f"SELECT COUNT(*) AS c FROM {t}", fetch_one=True)
            counts[t] = int(row["c"]) if row else 0
        except Exception:
            counts[t] = 0
    return counts
