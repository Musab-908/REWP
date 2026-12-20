"""Compute the Persistence baseline on the authors' 20 London communities and write
backend/results/replication.json. Usage: python -m ml.run_persistence <path-to-50households.pkl>"""
import json, sys, datetime as dt
from pathlib import Path
import numpy as np
from . import split

ROOT = Path(__file__).resolve().parents[1] / "results"


def main(pkl):
    comms = split.load_communities(pkl)
    per_ec, explorer = [], None
    for i, s in enumerate(comms):
        days = split.test_days(s)
        Y = np.array([split.day_values(s, d) for d in days])
        P = np.array([split.persistence_forecast(s, d) for d in days])
        per_ec.append(split.nmae(Y, P))
        if i == 0:
            explorer = {"ec": 0, "start": str(days[0]), "unit": "W (sum of 50 households)",
                        "days": [str(d.date()) for d in days],
                        "actual": np.round(Y, 1).tolist(),
                        "persistence": np.round(P, 1).tolist()}
    targets = json.loads((ROOT / "targets.json").read_text())
    arr = np.array(per_ec)
    rep = json.loads((ROOT / "replication.json").read_text()) if (ROOT / "replication.json").exists() else {"models": {}}
    rep["generated_utc"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    rep["config"] = {"dataset": "London LCL, authors' 20 ECs x 50 households (erc-fhv/loadforecasting @ c76bb45)",
                     "test": "2013-10-01..2013-12-31 (92 days)", "metric": "nMAE % = MAE/mean(y)",
                     "std": "population std (ddof=0) over 20 ECs", "tolerance_pp": targets["tolerance_pp"]}
    t = targets["with_tl"]["Persistence"]
    rep["models"]["Persistence"] = {"status": "pass" if abs(arr.mean() - t["mean"]) <= targets["tolerance_pp"] else "fail",
                                    "mean": round(float(arr.mean()), 2), "std": round(float(arr.std()), 2),
                                    "target_mean": t["mean"], "target_std": t["std"],
                                    "per_ec": [round(x, 3) for x in per_ec]}
    (ROOT / "replication.json").write_text(json.dumps(rep, indent=1))
    (ROOT / "forecast_example.json").write_text(json.dumps(explorer))
    print("Persistence nMAE %.2f (%.2f), target %.2f (%.2f)" % (arr.mean(), arr.std(), t["mean"], t["std"]))


if __name__ == "__main__":
    main(sys.argv[1])
