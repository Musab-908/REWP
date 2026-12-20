"""Export the Flask JSON responses as static files for the GitHub Pages build.
Usage (from backend/): python export_static.py ../frontend/public/data"""
import json, sys
from pathlib import Path
from app import app

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
c = app.test_client()
for route, name in [("/api/summary", "summary.json"), ("/api/forecast", "forecast.json"), ("/api/reference", "reference.json")]:
    (out / name).write_text(json.dumps(c.get(route).get_json()), encoding="utf-8")
    print("wrote", out / name)
