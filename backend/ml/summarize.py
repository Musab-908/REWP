"""Aggregate results.jsonl -> backend/results/replication.json (mean/std over ECs, status vs. paper,
paired difference to Persistence with bootstrap 95% CI). Usage: python -m ml.summarize <results.jsonl>"""
import json, sys
from pathlib import Path
import numpy as np

RES = Path(__file__).resolve().parents[1] / "results"


def load_rows(p):
    last = {}
    for line in Path(p).read_text().splitlines():
        r = json.loads(line)
        if "nmae" in r:
            last[(r["ec"], r["model"], r["tl"])] = r        # latest row wins
    return list(last.values())


def paired_ci(a, b, n=10000, seed=0):
    d = np.asarray(a) - np.asarray(b)
    rng = np.random.default_rng(seed)
    boots = [rng.choice(d, len(d)).mean() for _ in range(n)]
    return float(d.mean()), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def summarize(rows, targets, existing):
    tol = targets["tolerance_pp"]
    rep = dict(existing)
    rep.setdefault("models", {}); rep["without_tl"] = {}; rep["paired_vs_persistence"] = {}
    by = {}
    for r in rows:
        by.setdefault((r["model"], r["tl"]), {})[r["ec"]] = r["nmae"]
    pers = by.get(("Persistence", None)) or {}
    for (model, tl), d in by.items():
        if len(d) < 2:
            continue
        arr = np.array([d[k] for k in sorted(d)])
        block = "without_tl" if tl is False else "models"
        tkey = "without_tl" if tl is False else "with_tl"
        t = targets[tkey].get(model)
        entry = {"n_ec": len(arr), "mean": round(float(arr.mean()), 2), "std": round(float(arr.std()), 2),
                 "per_ec": [round(x, 3) for x in arr]}
        if t:
            entry.update(target_mean=t["mean"], target_std=t["std"],
                         status="pass" if abs(arr.mean() - t["mean"]) <= tol else "fail")
            if len(arr) < 20:
                entry["status"] = "partial"     # fewer than the 20 ECs of the paper: not an acceptance result
        rep[block][model] = entry
        if tl is not False and model != "Persistence" and pers:
            common = sorted(set(d) & set(pers))
            if len(common) >= 2:
                m, lo, hi = paired_ci([d[k] for k in common], [pers[k] for k in common])
                rep["paired_vs_persistence"][model] = {"mean_diff_pp": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)], "n": len(common)}
    return rep


if __name__ == "__main__":
    targets = json.loads((RES / "targets.json").read_text())
    existing = json.loads((RES / "replication.json").read_text())
    rep = summarize(load_rows(sys.argv[1]), targets, existing)
    (RES / "replication.json").write_text(json.dumps(rep, indent=1))
    for k, v in rep["models"].items():
        print(k, v.get("mean"), v.get("status"))
