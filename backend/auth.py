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
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

import db
from config import settings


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
            conn.commit()
        finally:
            conn.close()

    _USERS_INITIALIZED = True


def register_user(
    username: str,
    password: str,
    email: Optional[str] = None,
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Register a new standard user with unique username and optional unique email."""
    ensure_users_table()

    uname = (username or "").strip()
    mail = (email or "").strip().lower() or None

    if not re.fullmatch(r"[A-Za-z0-9_-]{3,50}", uname):
        return False, "Username must be 3–50 characters (letters, numbers, _ or - only).", None
    if len(password or "") < 6:
        return False, "Password must be at least 6 characters long.", None
    if mail and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", mail):
        return False, "Please enter a valid email address.", None

    if db.execute_query("SELECT user_id FROM users WHERE username = %s", (uname,), fetch_one=True):
        return False, f"Username '{uname}' is already taken. Please choose another.", None
    if mail and db.execute_query("SELECT user_id FROM users WHERE email = %s", (mail,), fetch_one=True):
        return False, "An account with this email already exists.", None

    pw_hash = hash_password(password)
    res = db.execute_query(
        "INSERT INTO users (username, email, password_hash, role) VALUES (%s, %s, %s, 'user')",
        (uname, mail, pw_hash),
        fetch_all=False,
    )
    uid = res.get("last_id") if isinstance(res, dict) else None
    if not uid:
        row = db.execute_query("SELECT user_id FROM users WHERE username = %s", (uname,), fetch_one=True)
        uid = row["user_id"] if row else None

    return True, "Account created successfully!", {
        "user_id": uid,
        "username": uname,
        "email": mail,
        "role": "user",
    }


def authenticate_user(username: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """Authenticate a user or admin by username and password."""
    ensure_users_table()

    uname = (username or "").strip()
    if not uname or not password:
        return False, "Please enter both username and password.", None

    row = db.execute_query(
        "SELECT user_id, username, email, password_hash, role FROM users WHERE username = %s",
        (uname,),
        fetch_one=True,
    )
    if not row or not verify_password(password, row.get("password_hash", "")):
        return False, "Invalid username or password.", None

    return True, f"Signed in as {row['username']}.", {
        "user_id": row["user_id"],
        "username": row["username"],
        "email": row.get("email"),
        "role": row.get("role", "user"),
    }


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


def get_all_users_admin() -> List[Dict[str, Any]]:
    """Return registered users (excluding password hashes)."""
    ensure_users_table()
    return db.execute_query(
        "SELECT user_id, username, email, role, created_at FROM users ORDER BY user_id ASC"
    )
