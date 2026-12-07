"""
Database Object Installer (db/apply_objects.py)
================================================
Applies the database objects that make the DBMS feature set match the docs:

  * MySQL  : all 3 triggers from ``db/sql/triggers.sql`` and all 5 stored
             procedures from ``db/sql/procedures.sql``.
  * SQLite : SQLite-compatible equivalents of the same 3 triggers (stored
             procedures are emulated in ``db/connection.py``).

The script is idempotent: every object is dropped/recreated (MySQL) or created
with ``IF NOT EXISTS`` (SQLite), so it is safe to run repeatedly.

Usage
-----
    python -m db.apply_objects
    python db/apply_objects.py
"""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings
from db import get_db_mode, is_mysql

SQL_DIR = Path(__file__).resolve().parent / "sql"


# ---------------------------------------------------------------------------
# MySQL helper: split a .sql script that uses client-side DELIMITER commands
# ---------------------------------------------------------------------------
def _split_mysql_statements(script: str) -> List[str]:
    """Split a MySQL script into executable statements, honouring DELIMITER."""
    delimiter = ";"
    statements: List[str] = []
    buffer: List[str] = []

    def flush() -> None:
        text = "\n".join(buffer).strip()
        if text:
            statements.append(text)
        buffer.clear()

    for raw_line in script.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()

        if stripped.upper().startswith("DELIMITER "):
            flush()
            delimiter = stripped.split(None, 1)[1].strip()
            continue

        # Keep blank lines / comments inside a routine body, drop them between
        if not stripped or stripped.startswith("--"):
            continue

        buffer.append(line)
        if line.endswith(delimiter):
            buffer[-1] = line[: -len(delimiter)].rstrip()
            flush()

    flush()
    return statements


def _apply_mysql() -> None:
    import mysql.connector

    db_kwargs = {
        "host": settings.DB_HOST,
        "port": settings.DB_PORT,
        "user": settings.DB_USER,
        "password": settings.DB_PASSWORD,
        "database": settings.DB_NAME,
        "connection_timeout": 10,
        "autocommit": True,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
    }
    ssl_ca = settings.DB_SSL_CA or "ca.pem"
    ssl_ca_path = (
        ssl_ca if os.path.isabs(ssl_ca) else os.path.join(str(settings.BASE_DIR), ssl_ca)
    )
    if os.path.exists(ssl_ca_path):
        db_kwargs["ssl_ca"] = ssl_ca_path

    conn = mysql.connector.connect(**db_kwargs)
    try:
        cursor = conn.cursor()
        for filename in ("triggers.sql", "procedures.sql"):
            path = SQL_DIR / filename
            if not path.exists():
                print(f"[!] Skipping missing {filename}")
                continue
            statements = _split_mysql_statements(path.read_text(encoding="utf-8"))
            print(f"[*] Applying {filename}: {len(statements)} statement(s)")
            for stmt in statements:
                first_line = stmt.splitlines()[0][:72]
                try:
                    cursor.execute(stmt)
                    print(f"    [+] {first_line}")
                except Exception as exc:
                    print(f"    [!] FAILED: {first_line}\n        {exc}")

        # Verify what now exists on the server
        cursor.execute(
            "SELECT ROUTINE_NAME FROM information_schema.ROUTINES "
            "WHERE ROUTINE_SCHEMA = DATABASE() ORDER BY ROUTINE_NAME"
        )
        routines = [row[0] for row in cursor.fetchall()]
        cursor.execute(
            "SELECT TRIGGER_NAME FROM information_schema.TRIGGERS "
            "WHERE TRIGGER_SCHEMA = DATABASE() ORDER BY TRIGGER_NAME"
        )
        triggers = [row[0] for row in cursor.fetchall()]
        print(f"[+] Stored procedures now present: {len(routines)} -> {routines}")
        print(f"[+] Triggers now present: {len(triggers)} -> {triggers}")
        cursor.close()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# SQLite helper: equivalent triggers (procedures are emulated in Python)
# ---------------------------------------------------------------------------
SQLITE_TRIGGERS = """
CREATE TRIGGER IF NOT EXISTS trg_validate_pricing
BEFORE INSERT ON pricing_history
FOR EACH ROW
WHEN NEW.input_price_per_1m_tokens < 0
  OR NEW.output_price_per_1m_tokens < 0
BEGIN
    SELECT RAISE(ABORT, 'Price per 1M tokens cannot be negative.');
END;

CREATE TRIGGER IF NOT EXISTS trg_review_rating_check
BEFORE INSERT ON user_reviews
FOR EACH ROW
WHEN NEW.rating < 1 OR NEW.rating > 5
BEGIN
    SELECT RAISE(ABORT, 'Rating must be between 1 and 5.');
END;

CREATE TRIGGER IF NOT EXISTS trg_error_resolve_timestamp
AFTER UPDATE ON error_reports
FOR EACH ROW
WHEN NEW.status IN ('resolved', 'wont_fix')
 AND (OLD.status IS NULL OR OLD.status NOT IN ('resolved', 'wont_fix'))
BEGIN
    UPDATE error_reports
       SET resolved_at = datetime('now')
     WHERE report_id = NEW.report_id;
END;
"""


def _apply_sqlite() -> None:
    path = settings.SQLITE_PATH
    if not path.exists():
        print(f"[!] SQLite database not found at {path}; nothing to install.")
        return
    conn = sqlite3.connect(str(path))
    try:
        conn.executescript(SQLITE_TRIGGERS)
        conn.commit()
        triggers = [
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='trigger' ORDER BY name"
            )
        ]
        print(f"[+] SQLite triggers now present: {len(triggers)} -> {triggers}")
    finally:
        conn.close()


def apply_objects() -> None:
    print(f"[*] Active database: {get_db_mode()}")
    if is_mysql():
        _apply_mysql()
    else:
        _apply_sqlite()


if __name__ == "__main__":
    apply_objects()
