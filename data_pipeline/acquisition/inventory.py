"""Scan data/raw and write docs/data_inventory.csv (coverage, gaps, grid info)."""
import csv
import pathlib
import pandas as pd
import rasterio

RAW = pathlib.Path("data/raw")
rows = []

for f in sorted(RAW.rglob("*")):
    if f.suffix == ".tif":
        with rasterio.open(f) as r:
            rows.append(dict(file=f.name, kind="raster", detail=f"{r.count} bands, {r.width}x{r.height}, {r.crs}, res={r.res}",
                             start="", end="", missing_pct=""))
    elif f.suffix == ".csv":
        df = pd.read_csv(f)
        tcol = next((c for c in df.columns if "time" in c.lower() or "date" in c.lower()), None)
        vcol = next((c for c in df.columns if c != tcol and pd.api.types.is_numeric_dtype(df[c])), None)
        if tcol is None:
            continue
        t = pd.to_datetime(df[tcol], errors="coerce")
        miss = round(100 * df[vcol].isna().mean(), 2) if vcol else ""
        rows.append(dict(file=f.name, kind="timeseries", detail=f"{len(df)} rows, var={vcol}",
                         start=t.min(), end=t.max(), missing_pct=miss))
    elif f.suffix == ".nc":
        rows.append(dict(file=f.name, kind="netcdf", detail="open with xarray", start="", end="", missing_pct=""))

pathlib.Path("docs").mkdir(exist_ok=True)
with open("docs/data_inventory.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=["file", "kind", "detail", "start", "end", "missing_pct"])
    w.writeheader()
    w.writerows(rows)
print(f"{len(rows)} files inventoried -> docs/data_inventory.csv")
