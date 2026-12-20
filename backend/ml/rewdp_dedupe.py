"""Verify that bare 'HouseN.csv' files are exact copies of 'city_HouseN.csv' (REWD-P Peshawar 21-30).
Usage: python -m ml.rewdp_dedupe <dir> <out.csv>"""
import hashlib, re, sys
from pathlib import Path
import pandas as pd


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_pairs(src) -> pd.DataFrame:
    by = {}
    for f in Path(src).rglob("*.csv"):
        m = re.search(r"House(\d+)", f.name, re.I)
        if m and not f.name.lower().startswith("weather"):
            by.setdefault(int(m.group(1)), []).append(f)
    rows = []
    for h, fs in sorted(by.items()):
        if len(fs) < 2:
            continue
        a, b = fs[0], fs[1]
        row = {"house": h, "file_a": a.name, "file_b": b.name, "size_a": a.stat().st_size, "size_b": b.stat().st_size,
               "sha256_equal": sha256(a) == sha256(b)}
        if not row["sha256_equal"]:           # not byte-identical: compare parsed content
            da, db = pd.read_csv(a), pd.read_csv(b)
            row["content_equal"] = bool(da.equals(db))
            row["shape_a"], row["shape_b"] = str(da.shape), str(db.shape)
        rows.append(row)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    r = check_pairs(sys.argv[1]); r.to_csv(sys.argv[2], index=False); print(r.to_string())
    print("duplicate pairs:", len(r), "| byte-identical:", int(r["sha256_equal"].sum()) if len(r) else 0)
