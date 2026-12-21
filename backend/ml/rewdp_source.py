"""N1: REWD-P data source (LUMS Residential Energy and Weather Data, Pakistan).

Raw 1-minute house files -> hourly table per house, joined with city weather, calendar, metadata and
engineered (past-only) features. Raw data is never committed; paths are arguments.

Zero-run rule: a run of >= `zero_run_min` consecutive minutes with aggregate usage <= 0 is treated as
MISSING (meter off / vacancy / long outage), because it cannot be told apart from missing data and would
distort nMAE and persistence. Default 1440 min (24 h); sensitivity: 180 min. Shorter zero runs are kept
(plausible load-shedding).
"""
import re
from pathlib import Path
import numpy as np
import pandas as pd

WEATHER_COLS = ["Temperature", "Humidity", "Dew", "Precipitation", "Wind Speed", "Wind Direction",
                "Pressure", "Solar Radiation", "Solar Energy", "UV Index"]
MIN_VALID_MIN_PER_HOUR = 45
LAGS_DAYS = (1, 7, 14, 21)


# ----------------------------------------------------------------------------- file discovery
def find_house_files(src) -> dict:
    """House number -> path. Prefers 'city_HouseN.csv'; a bare 'HouseN.csv' is used only if no prefixed twin exists
    (REWD-P Peshawar houses 21-30 are present under both names; see rewdp_dedupe.py)."""
    best = {}
    for f in sorted(Path(src).rglob("*.csv")):
        m = re.search(r"House(\d+)", f.name, re.I)
        if not m or f.name.lower().startswith("weather"):
            continue
        h, prefixed = int(m.group(1)), not f.name.lower().startswith("house")
        if h not in best or (prefixed and not best[h][1]):
            best[h] = (f, prefixed)
    return {h: p for h, (p, _) in sorted(best.items())}


def city_of(path: Path) -> str:
    n = path.name.lower()
    return n.split("_house")[0] if not n.startswith("house") else "unknown"


def find_agg_col(columns) -> str:
    """Aggregate whole-house column: exact 'Usage (kW)' if present, else first column containing 'usage'."""
    cols = [c for c in columns if c != "datetime"]
    for c in cols:
        if c.strip() == "Usage (kW)":
            return c
    for c in cols:
        if "usage" in c.lower():
            return c
    raise KeyError(f"no aggregate usage column in {list(columns)}")


# ----------------------------------------------------------------------------- minute -> hour
def zero_run_mask(zero: np.ndarray, min_len: int) -> np.ndarray:
    """True for samples that belong to a run of >= min_len consecutive True values."""
    out = np.zeros(len(zero), dtype=bool)
    if not zero.any():
        return out
    d = np.diff(np.concatenate(([0], zero.astype(np.int8), [0])))
    starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
    for s, e in zip(starts, ends):
        if e - s >= min_len:
            out[s:e] = True
    return out


def hourly_from_minutes(df: pd.DataFrame, zero_run_min: int = 1440) -> pd.DataFrame:
    """df: datetime index (unique, sorted), aggregate column first. Returns hourly frame:
    kw (mean over valid minutes, NaN if hour invalid), valid_min, masked_min, app_kw (mean of summed appliance
    channels), n_app_channels."""
    agg = find_agg_col(df.columns)
    app_cols = [c for c in df.columns if c != agg]
    full = pd.date_range(df.index[0].floor("h"), df.index[-1].ceil("h"), freq="1min")
    df = df.reindex(full)
    use = df[agg]
    missing = use.isna().to_numpy()
    masked = zero_run_mask((use.fillna(1.0) <= 0).to_numpy(), zero_run_min)
    ok = ~missing & ~masked
    u = use.where(ok)
    g = u.resample("1h")
    out = pd.DataFrame({"kw": g.mean()})
    out["valid_min"] = pd.Series(ok.astype(int), index=full).resample("1h").sum()
    out["masked_min"] = pd.Series(masked.astype(int), index=full).resample("1h").sum()
    out.loc[out["valid_min"] < MIN_VALID_MIN_PER_HOUR, "kw"] = np.nan
    if app_cols:
        out["app_kw"] = df[app_cols].sum(axis=1, min_count=1).where(ok).resample("1h").mean()
    else:
        out["app_kw"] = np.nan
    out["n_app_channels"] = len(app_cols)
    return out


def read_minutes(path, dup_policy: str = "mean") -> pd.DataFrame:
    """Read one house file onto a clean minute index.
    Timestamps with seconds are floored to the minute. Repeated timestamps (present in 9 REWD-P files) are merged:
    dup_policy 'mean' (default; identical to dropping when the repeats are exact copies) or 'first'."""
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["datetime"], format="mixed").dt.floor("min")
    df = df.set_index("datetime").sort_index()
    if df.index.has_duplicates:
        df = df.groupby(level=0).mean() if dup_policy == "mean" else df[~df.index.duplicated(keep="first")]
    return df


def load_house_hourly(path, zero_run_min: int = 1440, dup_policy: str = "mean") -> pd.DataFrame:
    return hourly_from_minutes(read_minutes(path, dup_policy), zero_run_min)


# ----------------------------------------------------------------------------- weather / calendar / metadata
def load_weather(src, city: str) -> pd.DataFrame:
    want = f"weather_{city.lower()}.csv"
    p = next((f for f in Path(src).rglob("*.csv") if f.name.lower() == want), None)
    if p is None:
        raise FileNotFoundError(f"{want} not found under {src}. Pass weather_dir= (the weather ZIP is a separate download).")
    w = pd.read_csv(p)
    w["datetime"] = pd.to_datetime(w["datetime"], format="mixed")
    return w.drop_duplicates("datetime").set_index("datetime").sort_index()[WEATHER_COLS]


def calendar_features(idx: pd.DatetimeIndex, holidays_set=None) -> pd.DataFrame:
    dow = idx.dayofweek.to_numpy()
    hol = pd.Series(idx.normalize()).isin(holidays_set).to_numpy() if holidays_set else np.zeros(len(idx), bool)
    dow = np.where(hol, 6, dow)                       # public holidays as Sunday (as in the paper)
    f = {f"dow_{i}": (dow == i).astype(int) for i in range(7)}
    f["hour_sin"], f["hour_cos"] = np.sin(2 * np.pi * idx.hour / 24), np.cos(2 * np.pi * idx.hour / 24)
    f["doy_sin"], f["doy_cos"] = np.sin(2 * np.pi * idx.dayofyear / 365.25), np.cos(2 * np.pi * idx.dayofyear / 365.25)
    f["is_holiday"] = hol.astype(int)
    return pd.DataFrame(f, index=idx)


def pk_holidays(years):
    try:
        import holidays
        return set(pd.Timestamp(d) for d in holidays.country_holidays("PK", years=list(years)))
    except Exception:
        return set()


def load_metadata(xlsx) -> pd.DataFrame:
    """Numeric metadata per house; categorical columns -> ordinal codes (documented, not one-hot). Index = house number."""
    m = pd.read_excel(xlsx)
    m.index = m["House"].astype(str).str.extract(r"(\d+)")[0].astype(int)
    m = m.drop(columns=["House", "City", "Room Dimensions"], errors="ignore")
    m.columns = [re.sub(r"\s+", "_", re.sub(r"[^0-9A-Za-z ]", "", str(c)).strip()) for c in m.columns]
    for c in m.columns:
        if not pd.api.types.is_numeric_dtype(m[c]):
            m[c] = m[c].astype("category").cat.codes.replace(-1, np.nan)
    return m


def add_past_features(t: pd.DataFrame) -> pd.DataFrame:
    """Lagged / rolling load features that use ONLY data at least 24 h before the target hour
    (day-ahead forecasting: nothing from the forecast day is visible)."""
    kw = t["kw"]
    for d in LAGS_DAYS:
        t[f"lag_{d}d"] = kw.shift(24 * d)
    past = kw.shift(24)                                          # information available at forecast time
    t["roll_mean_24h"] = past.rolling(24, min_periods=18).mean()
    t["roll_mean_7d"] = past.rolling(24 * 7, min_periods=24 * 5).mean()
    t["roll_std_7d"] = past.rolling(24 * 7, min_periods=24 * 5).std()
    return t


class REWDPSource:
    """Same role as the London data source: profiles, weather, calendar behind one interface."""

    def __init__(self, root, metadata_xlsx, zero_run_min=1440, weather_dir=None, dup_policy="mean"):
        self.root, self.zero_run_min, self.dup_policy = Path(root), zero_run_min, dup_policy
        self.weather_dir = Path(weather_dir) if weather_dir else Path(root)
        self.files = find_house_files(root)
        self.meta = load_metadata(metadata_xlsx)

    def house_table(self, house: int) -> pd.DataFrame:
        path = self.files[house]
        city = city_of(path)
        if city == "unknown":
            city = ["lahore", "multan", "peshawar", "karachi", "islamabad", "skardu"][(house - 1) // 10]
        h = load_house_hourly(path, self.zero_run_min, self.dup_policy)
        t = h.join(load_weather(self.weather_dir, city), how="left")
        years = sorted(set(t.index.year))
        t = t.join(calendar_features(t.index, pk_holidays(years)))
        t = add_past_features(t)
        for c, v in self.meta.loc[house].items():
            t[f"meta_{c}"] = v
        t["house"], t["city"] = house, city
        return t

    @staticmethod
    def feature_columns(t: pd.DataFrame):
        non = {"kw", "valid_min", "masked_min", "house", "city"}
        return [c for c in t.columns if c not in non]

    def quality_report(self, houses=None) -> pd.DataFrame:
        rows = []
        for h in houses or self.files:
            try:
                t = self.house_table(h)
            except Exception as e:
                rows.append({"house": h, "error": repr(e)[:200]}); continue
            v = t["kw"].notna()
            q = {"house": h, "city": t["city"].iloc[0], "hours": len(t), "valid_hours": int(v.sum()),
                 "valid_frac": round(float(v.mean()), 3), "masked_hours": int((t["masked_min"] > 0).sum()),
                 "days_span": round(len(t) / 24, 1), "n_features": len(self.feature_columns(t))}
            for qn, (a, b) in {"q1": (0, 3), "q2": (3, 6), "q3": (6, 9), "q4": (9, 12)}.items():
                q[f"valid_frac_{qn}_of_window"] = round(float(v.iloc[len(v) * a // 12: len(v) * b // 12].mean()), 3)
            rows.append(q)
        return pd.DataFrame(rows)
