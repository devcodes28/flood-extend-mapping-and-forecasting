"""Flood-class metrics over non-ignored pixels. numpy only.

HistMetrics stores predicted probabilities in a histogram, so we can pick the best
threshold on VAL and then score TEST at that one threshold without keeping all pixels.
"""
import numpy as np


def scores(tp, fp, fn, tn):
    tp, fp, fn, tn = int(tp), int(fp), int(fn), int(tn)
    div = lambda a, b: float(a / b) if b > 0 else 0.0
    return dict(iou=div(tp, tp + fp + fn), dice=div(2 * tp, 2 * tp + fp + fn),
                precision=div(tp, tp + fp), recall=div(tp, tp + fn),
                tp=tp, fp=fp, fn=fn, tn=tn)


class HistMetrics:
    def __init__(self, bins=1000):
        self.bins = bins
        self.pos = np.zeros(bins, np.int64)   # histogram of prob for true flood pixels
        self.neg = np.zeros(bins, np.int64)   # histogram of prob for true dry pixels

    def update(self, prob, y):
        prob = np.asarray(prob, np.float32).ravel()
        y = np.asarray(y).ravel()
        ok = y != 255
        b = np.clip((prob[ok] * self.bins).astype(np.int64), 0, self.bins - 1)
        t = y[ok] == 1
        self.pos += np.bincount(b[t], minlength=self.bins)
        self.neg += np.bincount(b[~t], minlength=self.bins)

    def at(self, thr):
        k = int(round(thr * self.bins))
        return scores(self.pos[k:].sum(), self.neg[k:].sum(), self.pos[:k].sum(), self.neg[:k].sum())

    def best(self, key="dice", lo=0.05, hi=0.95, step=0.01):
        thrs = np.arange(lo, hi + 1e-9, step)
        res = [self.at(t) for t in thrs]
        j = int(np.argmax([r[key] for r in res]))
        return float(thrs[j]), res[j]
