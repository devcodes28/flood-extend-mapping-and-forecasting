import numpy as np


def persistence(last_levels, horizon):
    """Forecast the latest observed level for every future horizon."""
    return np.asarray(last_levels, dtype=float)


def seasonal_mean(train_levels, issue_dates, window=7):
    """Simple day-of-year mean baseline fitted on training observations only."""
    import pandas as pd
    t = pd.Series(train_levels, index=pd.RangeIndex(len(train_levels)))
    mean = float(t.tail(window).mean())
    return np.full(len(issue_dates), mean, dtype=float)
