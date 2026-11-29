"""Database package: MySQL pool + SQLite fallback + schema/seed utilities."""
from .connection import (
    execute_query,
    execute_many,
    call_procedure,
    get_db_mode,
    is_mysql,
)

__all__ = [
    "execute_query",
    "execute_many",
    "call_procedure",
    "get_db_mode",
    "is_mysql",
]
