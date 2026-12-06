"""Phase 2b: cut the scene into 256x256 tiles with a geographic train/val/test split.

Reads : data/raw/spatial/... (SAR, DEM, land cover) and the masks from make_flood_masks.py
Writes (to --out, use a Drive folder in Colab):
    {train,val,test}_x.npy   float16 [N, C, T, T]  input channels, NaN = no data (not normalised)
    {train,val,test}_y.npy   uint8   [N, T, T]     0 = dry, 1 = flood, 255 = ignore
    {train,val,test}_meta.csv, norm_stats.json (train only), meta.json, split_map.png

How leakage is avoided
  * The scene is cut into square blocks and whole blocks go to train / val / test, so test
    tiles never sit inside training areas. Flood blocks are spread over the three splits.
  * Tiles of different splits are kept at least tile/2 pixels apart (training tiles near
    val/test tiles are dropped).
  * Both dates of a location always stay in the same split.
  * Normalisation statistics come from the training tiles only.

Run from the repo root, after make_flood_masks.py:
    python data_pipeline/datasets/make_tiles.py --masks <flood_masks folder> --out <tiles folder>
"""
import argparse
import csv
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
import rasterio

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "preprocessing" / "spatial"))
from make_flood_masks import EVENTS, BASELINE, lee_filter, read_band  # noqa: E402

TRAIN_EVENTS = ["20180821_des", "20180827_des"]   # 9 Aug is only a control
CHANNELS = ["vv_event", "vh_event", "vv_base", "vh_base", "elevation", "slope", "lulc"]
CATEGORICAL = ["lulc"]                            # class codes: one-hot / embed, never normalise
SPLITS = {0: "train", 1: "val", 2: "test"}


def assign_blocks(labels, block, seed, val_frac, test_frac, min_usable):
    """Return a block grid: -1 dropped, 0 train, 1 val, 2 test, plus flood pixels per block."""
    H, W = labels[0].shape
    nr, nc = -(-H // block), -(-W // block)
    flood = np.zeros((nr, nc))
    usable = np.zeros((nr, nc))
    area = np.zeros((nr, nc))
    for r in range(nr):
        for c in range(nc):
            sl = (slice(r * block, (r + 1) * block), slice(c * block, (c + 1) * block))
            area[r, c] = labels[0][sl].size
            usable[r, c] = (labels[0][sl] != 255).sum()
            flood[r, c] = sum((lab[sl] == 1).sum() for lab in labels)
    keep = usable >= min_usable * area
    split = np.full((nr, nc), -1, int)
    rng = np.random.default_rng(seed)
    total = flood[keep].sum()
    fb = [tuple(b) for b in np.argwhere(keep & (flood > 0))]
    rng.shuffle(fb)
    target = {1: val_frac * total, 2: test_frac * total}
    got = {1: 0.0, 2: 0.0}
    for b in fb:
        f = flood[b]
        # a block only goes to test/val if that does not overshoot the target by more than 50%
        if got[2] < target[2] and got[2] + f <= 1.5 * target[2]:
            s = 2
        elif got[1] < target[1] and got[1] + f <= 1.5 * target[1]:
            s = 1
        else:
            s = 0
        split[b] = s
        if s:
            got[s] += f
    for s in (2, 1):                     # never leave val or test without flood
        if got[s] == 0:
            cand = [b for b in fb if split[b] == 0]
            if len(cand) > 1:
                b = min(cand, key=lambda b: flood[b])
                split[b] = s
                got[s] += flood[b]
    for r, c in np.argwhere(keep & (flood == 0)):
        u = rng.random()
        split[r, c] = 2 if u < test_frac else 1 if u < test_frac + val_frac else 0
    return split, flood


def block_origins(split, block, tile, strides, H, W):
    """Tile top-left corners that lie fully inside blocks of each split."""
    out = {0: [], 1: [], 2: []}
    for r in range(split.shape[0]):
        for c in range(split.shape[1]):
            s = split[r, c]
            if s < 0:
                continue
            y0, y1 = r * block, min((r + 1) * block, H)
            x0, x1 = c * block, min((c + 1) * block, W)
            for y in range(y0, y1 - tile + 1, strides[s]):
                for x in range(x0, x1 - tile + 1, strides[s]):
                    out[s].append((y, x, r, c))
    return out


def separate(records, sep, tile):
    """Drop tiles of the lower-priority split that lie within `sep` px of a higher-priority one."""
    def pos(s):
        return np.array([(r[1], r[2]) for r in records[s]], dtype=int).reshape(-1, 2)

    def too_close(a, b):
        if len(a) == 0 or len(b) == 0:
            return np.zeros(len(a), bool)
        d = np.maximum(np.abs(a[:, None, 0] - b[None, :, 0]), np.abs(a[:, None, 1] - b[None, :, 1]))
        return (d < tile + sep).any(axis=1)

    k = ~too_close(pos(1), pos(2))
    records[1] = [r for r, keep in zip(records[1], k) if keep]
    k = ~(too_close(pos(0), pos(2)) | too_close(pos(0), pos(1)))
    records[0] = [r for r, keep in zip(records[0], k) if keep]


def channel_stats(x, chunk=64):
    C = x.shape[1]
    s, ss, n = np.zeros(C), np.zeros(C), np.zeros(C)
    for i in range(0, len(x), chunk):
        b = x[i:i + chunk].astype("float64")
        m = np.isfinite(b)
        b = np.where(m, b, 0.0)
        s += b.sum(axis=(0, 2, 3))
        ss += (b * b).sum(axis=(0, 2, 3))
        n += m.sum(axis=(0, 2, 3))
    mean = s / np.maximum(n, 1)
    std = np.sqrt(np.maximum(ss / np.maximum(n, 1) - mean ** 2, 1e-12))
    return mean, std


def split_map(split, flood, px_km2, block, path):
    cmap = ListedColormap(["#bbbbbb", "#4c78a8", "#f58518", "#e45756"])
    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.imshow(split + 1, cmap=cmap, vmin=0, vmax=3)
    for r in range(split.shape[0]):
        for c in range(split.shape[1]):
            if flood[r, c] > 0:
                ax.text(c, r, f"{flood[r, c] * px_km2:.1f}", ha="center", va="center", fontsize=8)
    ax.set_title(f"Block split ({block} px blocks): grey dropped, blue train, orange val, red test. "
                 "Numbers = flood km2 (both dates)")
    ax.set_xticks([]); ax.set_yticks([])
    fig.tight_layout(); fig.savefig(path, dpi=110); plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", default=".")
    p.add_argument("--masks", default=None)
    p.add_argument("--out", default=None)
    p.add_argument("--tile", type=int, default=256)
    p.add_argument("--block", type=int, default=768)
    p.add_argument("--train-stride", type=int, default=128)
    p.add_argument("--eval-stride", type=int, default=256)
    p.add_argument("--keep-nonflood", type=float, default=0.3,
                   help="fraction of training tiles without flood that are kept")
    p.add_argument("--min-valid", type=float, default=0.5)
    p.add_argument("--min-flood-px", type=int, default=50)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()

    root = pathlib.Path(a.root)
    raw = root / "data/raw/spatial"
    masks = pathlib.Path(a.masks) if a.masks else root / "data/labels/flood_masks"
    out = pathlib.Path(a.out) if a.out else root / "data/processed/spatial/patches"
    out.mkdir(parents=True, exist_ok=True)
    T = a.tile

    labels = []
    for k in TRAIN_EVENTS:
        with rasterio.open(masks / f"flood_{k}.tif") as r:
            labels.append(r.read(1))
            px_km2 = abs(r.transform.a * r.transform.e) / 1e6
    H, W = labels[0].shape

    split, flood = assign_blocks(labels, a.block, a.seed, 0.15, 0.15, 0.25)
    strides = {0: a.train_stride, 1: a.eval_stride, 2: a.eval_stride}
    origins = block_origins(split, a.block, T, strides, H, W)

    rng = np.random.default_rng(a.seed)
    records = {0: [], 1: [], 2: []}      # (date, y, x, block_r, block_c, flood_px, ignore_frac)
    for d, lab in enumerate(labels):
        for s in (0, 1, 2):
            for (y, x, r, c) in origins[s]:
                t = lab[y:y + T, x:x + T]
                ign = float((t == 255).mean())
                if ign > 1 - a.min_valid:
                    continue
                fpx = int((t == 1).sum())
                if s == 0 and fpx < a.min_flood_px and rng.random() > a.keep_nonflood:
                    continue
                records[s].append((d, y, x, r, c, fpx, ign))
    separate(records, T // 2, T)

    print("Loading inputs ...")
    base_vv = lee_filter(read_band(raw / BASELINE, 1)[0])
    base_vh = lee_filter(read_band(raw / BASELINE, 2)[0])
    dem = read_band(raw / "dem/static_dem_slope.tif", 1)[0]
    slope = read_band(raw / "dem/static_dem_slope.tif", 2)[0]
    lulc = read_band(raw / "lulc/static_lulc_worldcover2020.tif", 1)[0]

    X, Y = {}, {}
    for s, name in SPLITS.items():
        n = len(records[s])
        if n == 0:
            print(f"WARNING: no tiles for {name}")
            continue
        X[s] = np.lib.format.open_memmap(out / f"{name}_x.npy", mode="w+", dtype="float16",
                                         shape=(n, len(CHANNELS), T, T))
        Y[s] = np.lib.format.open_memmap(out / f"{name}_y.npy", mode="w+", dtype="uint8",
                                         shape=(n, T, T))

    for d, key in enumerate(TRAIN_EVENTS):
        print(f"Filling tiles for {key} ...")
        vv = lee_filter(read_band(raw / EVENTS[key], 1)[0])
        vh = lee_filter(read_band(raw / EVENTS[key], 2)[0])
        chans = [vv, vh, base_vv, base_vh, dem, slope, lulc]
        for s in X:
            for i, rec in enumerate(records[s]):
                if rec[0] != d:
                    continue
                y, x = rec[1], rec[2]
                for k, arr in enumerate(chans):
                    X[s][i, k] = arr[y:y + T, x:x + T]
                Y[s][i] = labels[d][y:y + T, x:x + T]
        del vv, vh, chans

    for s, name in SPLITS.items():
        if s not in X:
            continue
        X[s].flush(); Y[s].flush()
        with open(out / f"{name}_meta.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["index", "event", "y", "x", "block_r", "block_c", "flood_px", "ignore_frac"])
            for i, (d, y, x, r, c, fpx, ign) in enumerate(records[s]):
                w.writerow([i, TRAIN_EVENTS[d], y, x, r, c, fpx, round(ign, 3)])

    mean, std = channel_stats(X[0])
    norm = {ch: (None if ch in CATEGORICAL else {"mean": float(m), "std": float(sd)})
            for ch, m, sd in zip(CHANNELS, mean, std)}
    (out / "norm_stats.json").write_text(json.dumps(norm, indent=2))
    settings = {}
    if (masks / "label_stats.json").exists():
        settings = json.loads((masks / "label_stats.json").read_text()).get("settings", {})
    (out / "meta.json").write_text(json.dumps({
        "channels": CHANNELS, "categorical": CATEGORICAL, "tile": T, "block": a.block,
        "events": TRAIN_EVENTS, "label_values": {"dry": 0, "flood": 1, "ignore": 255},
        "label_settings": settings, "seed": a.seed}, indent=2))
    split_map(split, flood, px_km2, a.block, out / "split_map.png")

    tot = flood[split >= 0].sum()
    print(f"\n{'split':6} {'blocks':>6} {'tiles':>6} {'flood tiles':>12} {'flood km2':>10} {'share':>7}")
    for s, name in SPLITS.items():
        n = len(records[s])
        ft = sum(1 for r in records[s] if r[5] >= a.min_flood_px)
        fk = flood[split == s].sum()
        print(f"{name:6} {(split == s).sum():6d} {n:6d} {ft:12d} {fk * px_km2:10.1f} "
              f"{100 * fk / max(tot, 1):6.1f}%")
    shares = {n: 100 * flood[split == k].sum() / max(tot, 1) for k, n in SPLITS.items()}
    if shares["train"] < 55 or shares["val"] < 8 or shares["test"] < 8:
        print("WARNING: flood is unevenly split. Try another --seed or a smaller --block.")
    print("(flood km2 = sum over both dates, counted per block, so overlapping tiles are not double counted)")
    print(f"\nTiles written to {out}")


if __name__ == "__main__":
    main()
