import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml import summarize

T = json.loads((Path(__file__).resolve().parents[1] / "results" / "targets.json").read_text())


def _rows(n, shift):
    rng = np.random.default_rng(0)
    r = []
    for ec in range(n):
        r.append({"ec": ec, "model": "Persistence", "tl": None, "nmae": 12.79 + rng.normal(0, 1)})
        r.append({"ec": ec, "model": "LSTM", "tl": True, "nmae": 10.84 + shift + rng.normal(0, .9)})
    return r


def test_pass_within_tolerance():
    rep = summarize.summarize(_rows(20, 0.0), T, {"models": {}})
    assert rep["models"]["LSTM"]["status"] == "pass"
    assert rep["paired_vs_persistence"]["LSTM"]["mean_diff_pp"] < -1


def test_fail_outside_tolerance():
    assert summarize.summarize(_rows(20, 1.5), T, {"models": {}})["models"]["LSTM"]["status"] == "fail"


def test_fewer_than_20_ecs_is_partial_not_pass():
    assert summarize.summarize(_rows(5, 0.0), T, {"models": {}})["models"]["LSTM"]["status"] == "partial"
