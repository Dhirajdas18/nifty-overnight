import numpy as np
import pandas as pd
from scipy import stats

from .config import HOLDOUT_START


def nw_mean_t(x: pd.Series, lags: int | None = None) -> tuple[float, float]:
    """Mean and Newey-West t-stat of the mean."""
    x = pd.Series(x).dropna().to_numpy(float)
    n = len(x)
    if lags is None:
        lags = int(np.floor(4 * (n / 100) ** (2 / 9)))
    e = x - x.mean()
    lrv = e @ e / n
    for k in range(1, min(lags, n - 1) + 1):
        lrv += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / n
    return float(x.mean()), float(x.mean() / np.sqrt(lrv / n))


def paired(a: pd.Series, b: pd.Series) -> dict:
    d = (pd.Series(a) - pd.Series(b)).dropna()
    m, t = nw_mean_t(d)
    return {"mean_diff": m, "t": t, "n": len(d)}


def sharpe_diff(a: pd.Series, b: pd.Series) -> dict:
    """Jobson-Korkie test with Memmel correction; per-period Sharpe difference a - b."""
    d = pd.concat([a, b], axis=1).dropna().to_numpy(float)
    n = len(d)
    m, s = d.mean(0), d.std(0, ddof=1)
    rho = np.corrcoef(d.T)[0, 1]
    sa, sb = m / s
    var = (2 - 2 * rho + 0.5 * (sa**2 + sb**2 - 2 * sa * sb * rho**2)) / n
    return {"diff": float(sa - sb), "z": float((sa - sb) / np.sqrt(var))}


def deflated_sharpe(r: pd.Series, n_trials: int, sr_var: float) -> float:
    """Bailey-Lopez de Prado probability that the true Sharpe exceeds the best-of-n_trials
    expected maximum. sr_var = variance of per-period Sharpe ratios across trials."""
    r = pd.Series(r).dropna()
    n = len(r)
    sr = r.mean() / r.std(ddof=1)
    g = np.euler_gamma
    z = stats.norm.ppf
    sr0 = 0.0 if n_trials <= 1 else np.sqrt(sr_var) * (
        (1 - g) * z(1 - 1 / n_trials) + g * z(1 - 1 / (n_trials * np.e)))
    skew, kurt = stats.skew(r), stats.kurtosis(r, fisher=False)
    denom = np.sqrt(1 - skew * sr + (kurt - 1) / 4 * sr**2)
    return float(stats.norm.cdf((sr - sr0) * np.sqrt(n - 1) / denom))


def annual_stats(r: pd.Series) -> dict:
    """Calendar-time stats: periods per year = (n-1)/years between first and last date."""
    r = pd.Series(r).dropna()
    n = len(r)
    years = (r.index[-1] - r.index[0]).days / 365.25
    per_year = (n - 1) / years
    eq = (1 + r).cumprod()
    return {
        "cagr": float(eq.iloc[-1] ** (1 / years) - 1),
        "vol": float(r.std(ddof=1) * np.sqrt(per_year)),
        "sharpe": float(r.mean() / r.std(ddof=1) * np.sqrt(per_year)),
        "maxdd": float((eq / eq.cummax() - 1).min()),
        "n": n,
        "per_year": float(per_year),
    }


def pinball(y, q, tau: float) -> float:
    d = np.asarray(y, float) - np.asarray(q, float)
    return float(np.mean(np.maximum(tau * d, (tau - 1) * d)))


def split(df: pd.DataFrame, target_dates: pd.Series | None = None) -> dict:
    """Dev/holdout by index date, or by target_dates (aligned to df.index) when given: the date
    the predicted return happens. Rows with no target date fall in neither part."""
    d = pd.DatetimeIndex(df.index if target_dates is None else target_dates.reindex(df.index))
    return {"dev": df[d < HOLDOUT_START], "holdout": df[d >= HOLDOUT_START]}
