"""
NEXUS AI — Streamlit Entry Point
Delegates to frontend/app_ui.py so Streamlit Cloud and `streamlit run app.py` work seamlessly.
"""
from pathlib import Path
import runpy

runpy.run_path(str(Path(__file__).resolve().parent / "frontend" / "app_ui.py"), run_name="__main__")
