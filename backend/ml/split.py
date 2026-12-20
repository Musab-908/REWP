"""Data split logic mirroring erc-fhv/loadforecasting (MIT, Energy Research Centre FHV).

Daily samples: one sample = one midnight-to-23:00 day. The first sample starts
21 days after the first reading (lag-21 availability). The last `PAD` samples are
unused; the `TEST` samples before them are the test set (Q4 2013 for the paper's data).
"""
import pickle
from pathlib import Path
import numpy as np
import pandas as pd

LAGS = (7, 14, 21)
TEST_DAYS = 92
PAD_DAYS = 58
HOUR23 = pd.Timedelta(hours=23)
DAY = pd.Timedelta(days=1)


def load_communities(path):
    """Return the list of 20 aggregated load profiles (hourly pd.Series, UTC)."""
    with open(Path(path), "rb") as f:
        return pickle.load(f)


def sample_days(s: pd.Series):
    first = s.index[0] + pd.Timedelta(days=max(LAGS))
    d = first.normalize()
    if d < first:
        d += DAY
    days = []
    while d + HOUR23 <= s.index[-1]:
        days.append(d)
        d += DAY
    return days


def test_days(s: pd.Series):
    days = sample_days(s)
    end = len(days) - PAD_DAYS
    return days[end - TEST_DAYS:end]


def day_values(s: pd.Series, d: pd.Timestamp) -> np.ndarray:
    return s.loc[d:d + HOUR23].values


def persistence_forecast(s: pd.Series, d: pd.Timestamp) -> np.ndarray:
    """Forecast for day d = same day 7 days earlier (naive seasonal)."""
    return day_values(s, d - 7 * DAY)


def nmae(y, p) -> float:
    return float(np.abs(y - p).mean() / y.mean() * 100.0)
