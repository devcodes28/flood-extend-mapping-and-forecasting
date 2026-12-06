"""Phase 2a: build flood masks (training labels) by SAR change detection.

For each event date (descending pass, same orbit geometry as the baseline) the label is
    1    newly flooded: dark in the event image, at least CHANGE_DB darker than the July
         baseline, not permanent water, not on a steep slope
    0    not flooded
    255  ignore: no data, sea, mapped water, or already dark in July (cannot be called "new")

Run from the repo root (in Colab, pass --out to a Drive folder so results survive the session):
    python data_pipeline/preprocessing/spatial/make_flood_masks.py
    python data_pipeline/preprocessing/spatial/make_flood_masks.py --events 20180827_des --change-db -2.5
"""
import argparse
import json
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from scipy import ndimage as ndi

# ---- Tunable settings (check visually, then freeze and document in the report) ----
VV_WATER_DB = -15.0   # VV below this is treated as open water
CHANGE_DB = -3.0      # event must be at least this much darker than the baseline
MAX_SLOPE_DEG = 5.0   # steeper than this is never labelled flood (radar shadow, hillsides)
MIN_BLOB_PX = 50      # drop flood blobs smaller than this (50 px = 0.5 ha at 10 m)
LEE_WINDOW = 5
LEE_ENL = 4.4         # equivalent number of looks of Sentinel-1 IW GRD

BASELINE = "sentinel1/s1_2018_aug_pre_des.tif"      # July, median of 3 descending dates
EVENTS = {
    "20180809_des": "sentinel1/s1_20180809_des.tif",     # sanity check: should show little flood
    "20180821_des": "sentinel1/s1_2018_aug_event_des.tif",
    "20180827_des": "sentinel1/s1_20180827_des.tif",
}


def read_band(path, band):
    with rasterio.open(path) as r:
        a = r.read(band).astype("float32")
        if r.nodata is not None and not np.isnan(r.nodata):
            a[a == r.nodata] = np.nan
        return a, r.profile


def lee_filter(db, size=LEE_WINDOW, enl=LEE_ENL):
    """Lee speckle filter applied on linear power, returned in dB. NaNs are ignored."""
    valid = np.isfinite(db)
    lin = np.where(valid, 10.0 ** (np.where(valid, db, 0.0).astype("float32") / 10.0), 0.0)
    lin = lin.astype("float32")
    n = np.maximum(ndi.uniform_filter(valid.astype("float32"), size), 1e-6)
    mean = ndi.uniform_filter(lin, size) / n
    mean_sq = ndi.uniform_filter(lin * lin, size) / n
    var = np.maximum(mean_sq - mean * mean, 0.0)
    cu2 = 1.0 / enl
    var_x = np.maximum((var - mean * mean * cu2) / (1.0 + cu2), 0.0)
    out = mean + (var_x / np.maximum(var, 1e-12)) * (lin - mean)
    out = 10.0 * np.log10(np.maximum(out, 1e-6))
    out[~valid] = np.nan
    return out.astype("float32")


def clean(mask, min_px):
    """Remove features thinner than 3 px (slice seams, speckle lines) and tiny blobs."""
    m = ndi.binary_opening(mask, structure=np.ones((3, 3), bool))
    lab, n = ndi.label(m)
    if n == 0:
        return m
    sizes = np.bincount(lab.ravel(), minlength=n + 1)
    keep = sizes >= min_px
    keep[0] = False
    return keep[lab]


def block_any(mask, step):
    h, w = (mask.shape[0] // step) * step, (mask.shape[1] // step) * step
    return mask[:h, :w].reshape(h // step, step, w // step, step).any(axis=(1, 3))


def quicklook(vv, label, path, step=8):
    h, w = (vv.shape[0] // step) * step, (vv.shape[1] // step) * step
    g = vv[:h, :w].reshape(h // step, step, w // step, step)
    ok = np.isfinite(g)
    cnt = ok.sum(axis=(1, 3))
    g = np.where(cnt > 0, np.where(ok, g, 0.0).sum(axis=(1, 3)) / np.maximum(cnt, 1), np.nan)
    g = np.nan_to_num(np.clip((g + 22) / 24, 0, 1), nan=0.0)
    rgb = np.stack([g, g, g], -1)
    ign = block_any(label == 255, step)
    fld = block_any(label == 1, step)
    rgb[ign] = rgb[ign] * 0.5 + np.array([0.0, 0.0, 0.45])
    rgb[fld] = [1.0, 0.0, 0.0]
    plt.imsave(path, np.clip(rgb, 0, 1))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--out", default=None, help="output folder (default data/labels/flood_masks)")
    p.add_argument("--events", nargs="*", default=list(EVENTS))
    p.add_argument("--water-db", type=float, default=VV_WATER_DB)
    p.add_argument("--change-db", type=float, default=CHANGE_DB)
    p.add_argument("--max-slope", type=float, default=MAX_SLOPE_DEG)
    p.add_argument("--min-blob", type=int, default=MIN_BLOB_PX)
    p.add_argument("--dry-run", action="store_true", help="print statistics only, write nothing")
    a = p.parse_args()

    root = pathlib.Path(a.root)
    raw = root / "data/raw/spatial"
    out = pathlib.Path(a.out) if a.out else root / "data/labels/flood_masks"
    figs = root / "docs/figures"
    if not a.dry_run:
        out.mkdir(parents=True, exist_ok=True)
        figs.mkdir(parents=True, exist_ok=True)

    print("Loading static layers and baseline ...")
    dem, _ = read_band(raw / "dem/static_dem_slope.tif", 1)
    slope, _ = read_band(raw / "dem/static_dem_slope.tif", 2)
    lulc, _ = read_band(raw / "lulc/static_lulc_worldcover2020.tif", 1)
    base, base_prof = read_band(raw / BASELINE, 1)
    base_f = lee_filter(base)
    del base

    # Areas that can never be called "newly flooded"
    # SRTM sets sea level to exactly 0, but also leaves zero voids inside paddy (Kuttanad).
    # Only large zero-elevation areas (>= 10 km2 = 100,000 px at 10 m) count as sea.
    zero_lab, _ = ndi.label(dem == 0)
    zero_size = np.bincount(zero_lab.ravel())
    is_sea = zero_size >= 100_000
    is_sea[0] = False
    sea = ndi.binary_dilation(is_sea[zero_lab], iterations=3)
    del zero_lab, zero_size, is_sea
    mapped_water = lulc == 80                              # WorldCover permanent water
    dark_july = base_f < a.water_db                        # already water before the event
    excl = sea | mapped_water | dark_july
    px = abs(base_prof["transform"].a * base_prof["transform"].e) / 1e6
    print("Excluded area (km2): sea %.0f | mapped water %.0f | dark in July %.0f | any of these %.0f"
          % (sea.sum() * px, mapped_water.sum() * px, dark_july.sum() * px, excl.sum() * px))
    print("  only dark in July (not sea or mapped water): %.0f"
          % ((dark_july & ~sea & ~mapped_water).sum() * px))
    del dem, lulc, sea, mapped_water, dark_july

    stats = {"settings": {"water_db": a.water_db, "change_db": a.change_db,
                          "max_slope_deg": a.max_slope, "min_blob_px": a.min_blob,
                          "lee_window": LEE_WINDOW}, "events": {}}

    for key in a.events:
        print(f"\nEvent {key}")
        ev, prof = read_band(raw / EVENTS[key], 1)
        ev_f = lee_filter(ev)
        del ev

        valid = np.isfinite(ev_f) & np.isfinite(base_f) & np.isfinite(slope)
        flood = (ev_f < a.water_db) & ((ev_f - base_f) < a.change_db) \
                & ~excl & (slope <= a.max_slope) & valid
        flood = clean(flood, a.min_blob)

        label = np.zeros(ev_f.shape, "uint8")
        label[flood] = 1
        label[~valid | excl] = 255

        pix_km2 = abs(prof["transform"].a * prof["transform"].e) / 1e6
        n_flood = int((label == 1).sum())
        n_usable = int((label != 255).sum())
        stats["events"][key] = {
            "flood_km2": round(n_flood * pix_km2, 1),
            "usable_km2": round(n_usable * pix_km2, 1),
            "ignored_km2": round(int((label == 255).sum()) * pix_km2, 1),
            "flood_pct_of_usable": round(100 * n_flood / max(n_usable, 1), 2),
        }
        print("  ", stats["events"][key])

        if not a.dry_run:
            prof.update(dtype="uint8", count=1, nodata=255, compress="lzw",
                        tiled=True, blockxsize=256, blockysize=256)
            with rasterio.open(out / f"flood_{key}.tif", "w", **prof) as dst:
                dst.write(label, 1)
            quicklook(ev_f, label, figs / f"label_quicklook_{key}.png")
        del ev_f, label, flood, valid

    if a.dry_run:
        print("\nDry run: nothing written.")
    else:
        (out / "label_stats.json").write_text(json.dumps(stats, indent=2))
        print(f"\nMasks written to {out}")
        print(f"Quicklooks written to {figs}")


if __name__ == "__main__":
    main()