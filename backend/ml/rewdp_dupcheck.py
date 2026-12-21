"""Diagnose repeated timestamps inside REWD-P house files: exact copies or conflicting values? contiguous blocks?
Usage: python -m ml.rewdp_dupcheck <dir> <out.csv>   (only files that have repeats are reported)"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from .rewdp_source import find_agg_col, find_house_files


def diagnose(path) -> dict:
    raw = pd.read_csv(path)
    ts = pd.to_datetime(raw["datetime"], format="mixed")
    out = {"file": Path(path).name, "raw_rows": len(raw), "unique_ts": int(ts.nunique()),
           "dup_rows": int(len(raw) - ts.nunique()), "has_seconds": bool((ts.dt.second != 0).any()),
           "sorted": bool(ts.is_monotonic_increasing)}
    if out["dup_rows"] == 0:
        return out
    agg = find_agg_col(raw.columns)
    d = raw.assign(_ts=ts)
    g = d.groupby("_ts")[agg]
    n = g.size()
    multi = n[n > 1].index
    spread = (g.max() - g.min()).loc[multi]
    full_dup_rows = int(d.duplicated(keep="first").sum())              # identical in ALL columns
    out.update(ts_with_repeats=len(multi), max_repeat=int(n.max()),
               conflicting_ts=int((spread > 1e-9).sum()), max_abs_conflict_kw=float(spread.max()),
               exact_duplicate_rows=full_dup_rows, first_repeat=str(multi.min()), last_repeat=str(multi.max()))
    # contiguity: are repeated timestamps one block (overlap of two appended files) or scattered?
    m = pd.Series(1, index=multi).sort_index()
    gaps = m.index.to_series().diff().dt.total_seconds().div(60).fillna(1)
    out["repeat_blocks"] = int((gaps > 60).sum() + 1)
    # does file order go backwards in time (appended overlapping chunk)?
    out["time_goes_backwards"] = int((ts.diff().dt.total_seconds() < 0).sum())
    return out


def main(src, out):
    rows = [diagnose(p) for p in find_house_files(src).values()]
    df = pd.DataFrame(rows)
    df = df[df["dup_rows"] > 0]
    df.to_csv(out, index=False)
    print(df.to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
