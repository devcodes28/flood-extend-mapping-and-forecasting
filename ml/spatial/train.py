"""Train one U-Net run (one channel group, one seed). Resumes automatically after a Colab disconnect.

Example (Colab):
  !python ml/spatial/train.py --tiles /content/tiles --out /content/drive/MyDrive/pamba_flood_processed/runs --group a
"""
import argparse, json, os, sys, time
from pathlib import Path
import numpy as np, pandas as pd, torch, torch.nn.functional as F
from torch.utils.data import DataLoader

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_norm, compute_norm, n_channels
from dataset import TileDataset
from metrics import HistMetrics
from unet import UNet


def masked_loss(logits, y):
    """BCE + soft Dice, both computed only where label != 255."""
    logits = logits.squeeze(1)
    valid = (y != 255).float()
    t = (y == 1).float()
    bce = (F.binary_cross_entropy_with_logits(logits, t, reduction="none") * valid).sum() / valid.sum().clamp(min=1)
    p = torch.sigmoid(logits)
    inter = (p * t * valid).sum()
    dice = 1 - (2 * inter + 1) / ((p * valid).sum() + (t * valid).sum() + 1)
    return bce + dice


@torch.no_grad()
def predict(model, dl, dev, keep_probs=False):
    model.eval()
    hm, probs = HistMetrics(), []
    for x, y in dl:
        p = torch.sigmoid(model(x.to(dev)).squeeze(1)).float().cpu().numpy()
        hm.update(p, y.numpy())
        if keep_probs:
            probs.append(p.astype(np.float16))
    return hm, (np.concatenate(probs) if keep_probs else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiles", required=True)
    ap.add_argument("--out", required=True, help="folder on Drive that holds all runs")
    ap.add_argument("--group", default="a", choices=["a", "b", "c", "d"])
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--bs", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--base", type=int, default=32)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--name", default=None)
    a = ap.parse_args()

    name = a.name or f"unet_{a.group}_s{a.seed}"
    run = Path(a.out) / name
    run.mkdir(parents=True, exist_ok=True)
    if (run / "result.json").exists():
        print(f"{name} is finished already (result.json exists). Test is reported once; delete the folder to redo.")
        return

    torch.manual_seed(a.seed); np.random.seed(a.seed)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    amp = dev.type == "cuda"

    try:
        mean, std = load_norm(a.tiles)
    except (ValueError, FileNotFoundError) as e:
        print("norm_stats.json not usable -> computing from train tiles:", e)
        mean, std = compute_norm(np.load(f"{a.tiles}/train_x.npy", mmap_mode="r"))
    json.dump(dict(mean=mean.tolist(), std=std.tolist()), open(run / "norm_used.json", "w"))

    ds = {s: TileDataset(a.tiles, s, a.group, mean, std, augment_data=(s == "train"), seed=a.seed)
          for s in ["train", "val", "test"]}
    dl_tr = DataLoader(ds["train"], a.bs, shuffle=True, num_workers=a.workers, pin_memory=amp, drop_last=True)
    mk = lambda s: DataLoader(ds[s], 32, shuffle=False, num_workers=a.workers)
    dl_va, dl_te = mk("val"), mk("test")

    model = UNet(n_channels(a.group), a.base).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=a.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=amp)

    start, best, best_ep, log = 0, -1.0, -1, []
    if (run / "last.pt").exists():
        ck = torch.load(run / "last.pt", map_location=dev)
        model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"]); sched.load_state_dict(ck["sched"])
        start, best, best_ep, log = ck["epoch"] + 1, ck["best"], ck["best_ep"], ck["log"]
        print(f"Resuming {name} at epoch {start}")

    print(f"{name}: {n_channels(a.group)} input channels, device {dev}, "
          f"{sum(p.numel() for p in model.parameters())/1e6:.1f}M parameters")
    for ep in range(start, a.epochs):
        t0 = time.time()
        ds["train"].set_epoch(ep)
        model.train()
        tot, n = 0.0, 0
        for x, y in dl_tr:
            x, y = x.to(dev, non_blocking=True), y.to(dev, non_blocking=True)
            with torch.autocast(device_type=dev.type, dtype=torch.float16, enabled=amp):
                logits = model(x)
            loss = masked_loss(logits.float(), y)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward(); scaler.step(opt); scaler.update()
            tot += loss.item(); n += 1
        sched.step()

        hm, _ = predict(model, dl_va, dev)
        thr, m = hm.best()
        row = dict(epoch=ep, train_loss=tot / max(n, 1), val_dice=m["dice"], val_iou=m["iou"],
                   val_precision=m["precision"], val_recall=m["recall"], val_thr=thr,
                   val_dice_at_0p5=hm.at(0.5)["dice"], seconds=time.time() - t0)
        log.append(row)
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()})
        if m["dice"] > best:
            best, best_ep = m["dice"], ep
            torch.save(model.state_dict(), run / "best.pt")
        torch.save(dict(model=model.state_dict(), opt=opt.state_dict(), sched=sched.state_dict(),
                        epoch=ep, best=best, best_ep=best_ep, log=log), run / "last.tmp")
        os.replace(run / "last.tmp", run / "last.pt")      # safe against a disconnect mid-save
        pd.DataFrame(log).to_csv(run / "log.csv", index=False)

    # ---- final: threshold from VAL, one single look at TEST ----
    model.load_state_dict(torch.load(run / "best.pt", map_location=dev))
    hv, _ = predict(model, dl_va, dev)
    thr, mv = hv.best()
    ht, probs = predict(model, dl_te, dev, keep_probs=True)
    np.save(run / "test_prob.npy", probs)                  # for failure-case plots later
    res = dict(name=name, group=a.group, seed=a.seed, best_epoch=best_ep, threshold=thr,
               val=mv, test=ht.at(thr), epochs=a.epochs, base=a.base)
    json.dump(res, open(run / "result.json", "w"), indent=2)
    print("VAL ", {k: round(v, 4) for k, v in mv.items() if k in ("iou", "dice", "precision", "recall")})
    print("TEST", {k: round(v, 4) for k, v in res["test"].items() if k in ("iou", "dice", "precision", "recall")})


if __name__ == "__main__":
    main()
