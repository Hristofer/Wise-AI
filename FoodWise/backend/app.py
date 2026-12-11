"""Compatibility launcher. The local FoodWise Flask app lives in frontend/app.py."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[1] / "frontend" / "app.py"), run_name="__main__")
