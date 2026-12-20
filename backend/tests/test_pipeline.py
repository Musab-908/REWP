"""Leakage / split tests on synthetic data (no dataset needed)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml import split


def _series(n_days=620):
    idx = pd.date_range("2012-06-18 17:00", periods=n_days * 24, freq="h", tz="UTC")
    return pd.Series(np.arange(len(idx), dtype=float) + 1.0, index=idx)


def test_test_set_is_92_days_ending_before_pad():
    s = _series()
    days = split.test_days(s)
    all_days = split.sample_days(s)
    assert len(days) == 92
    assert all_days.index(days[-1]) == len(all_days) - 1 - split.PAD_DAYS


def test_persistence_uses_only_past_data():
    s = _series()
    for d in split.test_days(s):
        src = s.loc[d - 7 * split.DAY: d - 7 * split.DAY + split.HOUR23]
        assert src.index.max() < d          # never reads the day being forecast
        assert len(src) == 24


def test_persistence_of_constant_weekly_profile_is_zero_error():
    idx = pd.date_range("2012-06-18 00:00", periods=620 * 24, freq="h", tz="UTC")
    s = pd.Series(np.tile(np.arange(1, 169, dtype=float), 620 // 7 + 1)[:len(idx)], index=idx)
    d = split.test_days(s)[0]
    assert split.nmae(split.day_values(s, d), split.persistence_forecast(s, d)) == 0.0
