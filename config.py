"""
Configuration management for AI Model Registry.
Loads settings from .env file or environment variables.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except Exception:
    pass


def _get_setting(key: str, default: str = "") -> str:
    val = os.getenv(key)
    if val:
        return val
    try:
        import streamlit as st
        if hasattr(st, "secrets"):
            if key in st.secrets:
                return str(st.secrets[key])
            for section in ("mysql", "database", "db", "aiven"):
                if section in st.secrets and key in st.secrets[section]:
                    return str(st.secrets[section][key])
    except Exception:
        pass
    return default


class Settings:
    BASE_DIR: Path = BASE_DIR
    DB_HOST: str = _get_setting("DB_HOST", "localhost")
    DB_PORT: int = int(_get_setting("DB_PORT", "3306"))
    DB_USER: str = _get_setting("DB_USER", "root")
    DB_PASSWORD: str = _get_setting("DB_PASSWORD", "")
    DB_NAME: str = _get_setting("DB_NAME", "defaultdb")
    DB_SSL_CA: str = _get_setting("DB_SSL_CA", "")
    
    # SQLite fallback file path if cloud MySQL is unreachable
    SQLITE_PATH: Path = BASE_DIR / "db" / "ai_registry.db"
    
    API_TITLE: str = "AI Model Registry API"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = (
        "Enterprise-grade Database Management & Data Structures Backend "
        "for searching, evaluating, comparing, and benchmarking AI models."
    )
    
    # Optional server-side Gemini API integration (never exposed in frontend)
    GEMINI_API_KEY: str = _get_setting("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = _get_setting("GEMINI_MODEL", "gemini-3.5-flash-lite")

    # Optional SMTP settings for Forgot Password email delivery
    SMTP_HOST: str = _get_setting("SMTP_HOST", "")
    SMTP_PORT: int = int(_get_setting("SMTP_PORT", "587") or "587")
    SMTP_USER: str = _get_setting("SMTP_USER", "")
    SMTP_PASSWORD: str = _get_setting("SMTP_PASSWORD", "")
    SMTP_FROM: str = _get_setting("SMTP_FROM", "")

    # DSA configurations
    CACHE_CAPACITY: int = 128
    CACHE_TTL: int = 300  # 5 minutes
    RECENT_VIEWS_CAPACITY: int = 10


settings = Settings()
