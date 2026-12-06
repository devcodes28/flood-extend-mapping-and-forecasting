"""Shared helpers for the spatial (U-Net) branch. numpy only, no torch.

Tile layout (from make_tiles.py): x = [N, 7, 256, 256] float16, NaN kept, NOT normalised
Channel order: vv_event, vh_event, vv_base, vh_base, elevation, slope, lulc
Labels: y = [N, 256, 256] uint8 with 1 = flood, 0 = dry, 255 = ignore
"""
import json
from pathlib import Path
import numpy as np

CH = ["vv_event", "vh_event", "vv_base", "vh_base", "elevation", "slope", "lulc"]
LULC = [10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100]   # ESA WorldCover classes
IGNORE = 255
CLIP = 6.0   # normalised values are clipped to +-6 std (guards against DEM artefacts)

# Ablation groups. cont = continuous channels (normalised), lulc = add one-hot land cover
GROUPS = {
    "a": dict(cont=[0, 1], lulc=False),               # event SAR only (cannot see the label rule)
    "b": dict(cont=[0, 1, 2, 3], lulc=False),         # event + July baseline SAR (can relearn the rule)
    "c": dict(cont=[0, 1, 2, 3, 4, 5], lulc=True),    # everything
    "d": dict(cont=[0, 1, 4, 5], lulc=True),          # event SAR + terrain + land cover (no baseline)
}


def n_channels(group):
    g = GROUPS[group]
    return len(g["cont"]) + (len(LULC) if g["lulc"] else 0)


def load_norm(tiles_dir):
    """Read norm_stats.json -> (mean[7], std[7]). Understands the common layouts."""
    s = json.load(open(Path(tiles_dir) / "norm_stats.json"))
    mean, std = np.zeros(7, np.float32), np.ones(7, np.float32)

    def get(block, i, name):
        return block[name] if isinstance(block, dict) else block[i]

    try:
        if "mean" in s and "std" in s:
            for i, n in enumerate(CH[:6]):
                mean[i], std[i] = get(s["mean"], i, n), get(s["std"], i, n)
        else:
            for i, n in enumerate(CH[:6]):
                mean[i], std[i] = s[n]["mean"], s[n]["std"]
    except (KeyError, IndexError, TypeError):
        raise ValueError(f"Unrecognised norm_stats.json layout. Top-level keys: {list(s)[:10]}")
    return mean, np.maximum(std, 1e-6)


def compute_norm(x, max_tiles=200):
    """Fallback: NaN-aware mean/std of channels 0-5 from (a sample of) the TRAIN tiles."""
    idx = np.linspace(0, len(x) - 1, min(max_tiles, len(x))).astype(int)
    sample = np.asarray(x[idx], dtype=np.float32)
    mean, std = np.zeros(7, np.float32), np.ones(7, np.float32)
    for i in range(6):
        mean[i], std[i] = np.nanmean(sample[:, i]), np.nanstd(sample[:, i])
    return mean, np.maximum(std, 1e-6)


def prepare(x, group, mean, std):
    """One raw tile float32 [7,H,W] -> model input float32 [C,H,W]. NaN -> 0 AFTER normalising."""
    g = GROUPS[group]
    out = []
    for i in g["cont"]:
        c = np.clip((x[i] - mean[i]) / std[i], -CLIP, CLIP)
        out.append(np.nan_to_num(c, nan=0.0, posinf=0.0, neginf=0.0))
    if g["lulc"]:
        for k in LULC:                       # categorical: one-hot, never normalised
            out.append((x[6] == k).astype(np.float32))
    return np.stack(out).astype(np.float32)


def augment(x, y, rng):
    """Same random rot90 + flip applied to input [C,H,W] and label [H,W]."""
    k = int(rng.integers(4))
    if k:
        x, y = np.rot90(x, k, axes=(1, 2)), np.rot90(y, k)
    if rng.random() < 0.5:
        x, y = x[:, :, ::-1], y[:, ::-1]
    return np.ascontiguousarray(x), np.ascontiguousarray(y)
