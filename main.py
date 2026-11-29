"""
NEXUS AI — FastAPI Entry Point
Exposes `app` from backend/api.py so `uvicorn main:app` works seamlessly.
"""
from backend.api import app

__all__ = ["app"]
