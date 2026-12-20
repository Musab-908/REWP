"""N1: profile every REWD-P house file -> one row per house (coverage, gaps, zero-usage runs).
Usage: python -m ml.rewdp_profile <dir with House CSVs> <out.csv>
File names must contain 'House<N>' (city taken from the text before it, e.g. lahore_House1.csv)."""
import re, sys
from pathlib import Path
import numpy as np
import pandas as pd
from .rewdp_source import find_agg_col, find_house_files

ZERO_THRESHOLDS_MIN = (60, 180, 1440)      # candidate outage/meter-off rules: zero aggregate for >= 1 h / 3 h / 24 h


def runs(mask: np.ndarray):
    """Lengths of consecutive True runs."""
    if not mask.any():
        return np.array([], dtype=int)
    d = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    return np.where(d == -1)[0] - np.where(d == 1)[0]


def profile_file(path: Path) -> dict:
    m = re.search(r"House(\d+)", path.name, re.I)
    city = path.name.lower().split("_house")[0].split("house")[0].strip("_- ") or "unknown"
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["datetime"], format="mixed")
    raw_rows = len(df)
    df = df.drop_duplicates("datetime").set_index("datetime").sort_index()
    agg = find_agg_col(df.columns)
    use = df[agg]
    full = pd.date_range(df.index[0], df.index[-1], freq="1min")
    ser = use.reindex(full)
    miss = ser.isna().to_numpy()
    zero = (ser.fillna(1).to_numpy() <= 0)            # missing is not counted as zero
    mr, zr = runs(miss), runs(zero)
    row = {"house": int(m.group(1)) if m else None, "city": city, "file": path.name,
           "start": full[0], "end": full[-1], "rows": len(df), "expected_rows": len(full),
           "missing_min": int(miss.sum()), "longest_gap_min": int(mr.max()) if len(mr) else 0,
           "zero_pct": round(100 * zero.mean(), 2), "longest_zero_run_min": int(zr.max()) if len(zr) else 0,
           "appliance_cols": df.shape[1] - 1, "agg_col": agg, "dup_timestamps": raw_rows - len(df)}
    for t in ZERO_THRESHOLDS_MIN:
        sel = zr[zr >= t]
        row[f"zero_runs_ge_{t}m"] = int(len(sel)); row[f"zero_min_in_runs_ge_{t}m"] = int(sel.sum())
        row[f"pct_data_in_zero_runs_ge_{t}m"] = round(100 * sel.sum() / len(full), 2)
    row["mean_kw_nonzero"] = round(float(ser[~zero].mean()), 4)
    return row


def main(src, out):
    files = list(find_house_files(src).values())      # bare HouseN.csv skipped when a city-prefixed twin exists
    print(len(files), "house files")
    rows = []
    for f in files:
        try:
            rows.append(profile_file(f)); print("ok", f.name, flush=True)
        except Exception as e:
            print("FAILED", f.name, repr(e)); rows.append({"file": f.name, "error": repr(e)[:200], "header": open(f).readline().strip()[:300]})
    pd.DataFrame(rows).sort_values("house").to_csv(out, index=False)
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
