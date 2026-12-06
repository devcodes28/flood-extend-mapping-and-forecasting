"""Baselines for the flood branch (CPU only):
  1. the SAR threshold rule itself (what the labels were made with, applied to the tile channels)
  2. a pixel-wise random forest (no spatial context) on a channel group

Example (Colab):
  !python ml/spatial/baselines.py --tiles /content/tiles --out /content/drive/MyDrive/pamba_flood_processed/runs
"""
import argparse, json, os, sys
from pathlib import Path
import numpy as np
from sklearn.ensemble import RandomForestClassifier

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from metrics import HistMetrics

# raw channel indices used by the forest (no normalising needed for trees; lulc = raw class code)
RF_FEATS = {"a": [0, 1], "b": [0, 1, 2, 3], "c": [0, 1, 2, 3, 4, 5, 6], "d": [0, 1, 4, 5, 6]}
NAN_FILL = -99.0


def load(tiles, split):
    return (np.load(f"{tiles}/{split}_x.npy", mmap_mode="r"), np.load(f"{tiles}/{split}_y.npy", mmap_mode="r"))


def rule_baseline(tiles, split, water=-15.0, change=-3.0, slope_max=5.0):
    x, y = load(tiles, split)
    hm = HistMetrics()
    for s in range(0, len(x), 32):
        xb = np.asarray(x[s:s + 32], dtype=np.float32)
        pred = (xb[:, 0] < water) & ((xb[:, 0] - xb[:, 2]) < change) & (xb[:, 5] <= slope_max)
        hm.update(pred.astype(np.float32), y[s:s + 32])
    return hm.at(0.5)


def sample_train(tiles, feats, per_class=400, seed=42):
    x, y = load(tiles, "train")
    rng = np.random.default_rng(seed)
    X, Y = [], []
    for i in range(len(x)):
        yi = np.asarray(y[i]).ravel()
        xi = np.asarray(x[i], dtype=np.float32)[feats].reshape(len(feats), -1).T
        for cls in (0, 1):
            idx = np.flatnonzero(yi == cls)
            if len(idx):
                idx = rng.choice(idx, min(per_class, len(idx)), replace=False)
                X.append(xi[idx]); Y.append(np.full(len(idx), cls, np.uint8))
    return np.nan_to_num(np.concatenate(X), nan=NAN_FILL), np.concatenate(Y)


def rf_hist(rf, tiles, split, feats):
    x, y = load(tiles, split)
    hm = HistMetrics()
    for i in range(len(x)):
        yi = np.asarray(y[i]).ravel()
        ok = yi != 255
        if not ok.any():
            continue
        xi = np.asarray(x[i], dtype=np.float32)[feats].reshape(len(feats), -1).T[ok]
        p = rf.predict_proba(np.nan_to_num(xi, nan=NAN_FILL))[:, 1]
        hm.update(p, yi[ok])
    return hm


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiles", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--groups", default="a,b,c", help="channel groups for the random forest, e.g. a,b,c,d")
    ap.add_argument("--trees", type=int, default=50)
    a = ap.parse_args()
    out = Path(a.out) / "baselines"
    out.mkdir(parents=True, exist_ok=True)
    res = {}

    res["rule_val"], res["rule_test"] = rule_baseline(a.tiles, "val"), rule_baseline(a.tiles, "test")
    print("RULE  val ", {k: round(res["rule_val"][k], 4) for k in ("iou", "dice", "precision", "recall")})
    print("RULE  test", {k: round(res["rule_test"][k], 4) for k in ("iou", "dice", "precision", "recall")})

    for g in a.groups.split(","):
        feats = RF_FEATS[g]
        X, Y = sample_train(a.tiles, feats)
        rf = RandomForestClassifier(n_estimators=a.trees, max_depth=12, min_samples_leaf=20,
                                    n_jobs=-1, random_state=42).fit(X, Y)
        thr, mv = rf_hist(rf, a.tiles, "val", feats).best()
        mt = rf_hist(rf, a.tiles, "test", feats).at(thr)
        res[f"rf_{g}"] = dict(threshold=thr, val=mv, test=mt, train_pixels=int(len(Y)))
        print(f"RF {g}  thr {thr:.2f}  val dice {mv['dice']:.4f}  test", {k: round(mt[k], 4) for k in ("iou", "dice", "precision", "recall")})
        json.dump(res, open(out / "baselines.json", "w"), indent=2)


if __name__ == "__main__":
    main()
