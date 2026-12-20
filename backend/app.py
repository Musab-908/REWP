import json
import os
from pathlib import Path

from flask import Flask, jsonify
from flask_cors import CORS

app = Flask(__name__)

# Allow the Angular dev origin (lab manual) plus optional extra origins, e.g. the GitHub Pages origin.
origins = ["http://localhost:4200"] + [o for o in os.environ.get("CORS_ORIGINS", "").split(",") if o]
CORS(app, origins=origins)

RESULTS = Path(__file__).resolve().parent / "results"


def _load(name):
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


@app.route("/")
def home():
    return jsonify({"message": "Welcome to the Flask Backend!"})


@app.route("/api/hello")
def hello():
    return jsonify({"message": "Hello from Flask Backend!", "status": "success"})


@app.route("/api/reference")
def reference():
    return jsonify(_load("targets.json"))


@app.route("/api/summary")
def summary():
    """Replicated vs paper nMAE with pass/fail/pending per model."""
    rep, tgt = _load("replication.json"), _load("targets.json")
    rows = []
    for name, t in tgt["with_tl"].items():
        r = rep["models"].get(name, {"status": "pending"})
        row = {"model": name, "target_mean": t["mean"], "target_std": t["std"],
               "status": r.get("status", "pending"), "mean": r.get("mean"), "std": r.get("std")}
        if row["mean"] is not None:
            row["diff_pp"] = round(row["mean"] - t["mean"], 2)
        rows.append(row)
    wo = []
    for name, t in tgt["without_tl"].items():
        r = rep.get("without_tl", {}).get(name, {})
        wo.append({"model": name, "target_mean": t["mean"], "target_std": t["std"],
                   "status": r.get("status", "pending"), "mean": r.get("mean"), "std": r.get("std")})
    return jsonify({"config": rep.get("config"), "tolerance_pp": tgt["tolerance_pp"], "rows": rows,
                    "without_tl": wo, "paired_vs_persistence": rep.get("paired_vs_persistence", {}),
                    "note": "Status 'pending' = not yet run. A passing status means within tolerance of the paper's mean."})


@app.route("/api/forecast")
def forecast():
    return jsonify(_load("forecast_example.json"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
