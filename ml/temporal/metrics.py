import numpy as np


def regression_metrics(actual, predicted):
    y = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    mask = np.isfinite(y) & np.isfinite(p)
    y, p = y[mask], p[mask]
    if len(y) == 0:
        return {"n": 0, "rmse_m": None, "mae_m": None, "nse": None, "r2": None}
    err = p - y
    denom = np.sum((y - y.mean()) ** 2)
    nse = 1 - np.sum(err ** 2) / denom if denom else None
    r2 = 1 - np.sum(err ** 2) / denom if denom else None
    return {"n": int(len(y)), "rmse_m": float(np.sqrt(np.mean(err ** 2))),
            "mae_m": float(np.mean(np.abs(err))), "nse": float(nse) if nse is not None else None,
            "r2": float(r2) if r2 is not None else None}
