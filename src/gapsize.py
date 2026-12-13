"""Overnight gap-size forecasts: HAR, EGARCH and historical quantiles, walk-forward."""
from pathlib import Path

import numpy as np
import pandas as pd

from .config import CLEAN, HOLDOUT_START, RESULTS
from .evaluation import paired, pinball
from .features import build_dataset

MODELS = ("har", "egarch", "hist")
HAR_LAGS = (1, 5, 22)
MIN_TRAIN = 250


def _qname(tau: float) -> str:
    return f"q{int(round(tau * 100)):02d}"


def _har_x(g: pd.Series) -> pd.DataFrame:
    """log of mean squared gap over the last 1, 5, 22 sessions, known at row t. Gaps masked by
    the calendar rule (NaN) are skipped, so one bad night does not blank 22 rows.
    Each window needs at least half its nights, so a 1-2 night average never stands in
    for a 22-day one."""
    g2 = g**2
    x = pd.DataFrame({f"l{k}": np.log(g2.rolling(k, min_periods=-(-k // 2)).mean() + 1e-10)
                      for k in HAR_LAGS})
    x.insert(0, "c", 1.0)
    return x


def _har_fit(x: pd.DataFrame, g: pd.Series, i: int):
    """OLS of log(gap^2 + 1e-10) at j+1 on x_j for j < i (y known by origin i)."""
    y = np.log(g.shift(-1) ** 2 + 1e-10)
    tr = pd.concat([x, y.rename("y")], axis=1).iloc[:i].dropna()
    beta = np.linalg.lstsq(tr[x.columns].to_numpy(), tr["y"].to_numpy(), rcond=None)[0]
    sigma = np.exp(tr[x.columns].to_numpy() @ beta / 2)
    z = g.shift(-1).loc[tr.index].to_numpy() / sigma
    return beta, z


def walk_forward_quantiles(ds: pd.DataFrame, taus=(0.05, 0.5, 0.95), refit_every=20,
                           initial_fraction=0.6) -> pd.DataFrame:
    """Row t forecasts the gap from close t to open t+1 (`actual`), using gaps observed by t.
    Every fit and quantile uses rows strictly before the forecast gap."""
    g = ds["overnight_gap"].astype(float)
    n = len(g)
    start = max(MIN_TRAIN, int(n * initial_fraction))
    x = _har_x(g)
    tq = np.array(taus)
    out = {f"{m}_{_qname(t)}": np.full(n, np.nan) for m in MODELS for t in taus}
    beta = z = eg_params = eg_z = None
    eg = {"fit_attempts": 0, "fit_failures": 0, "forecast_failures": 0, "first_error": None}
    for i in range(start, n - 1):
        if (i - start) % refit_every == 0 or beta is None:
            beta, z = _har_fit(x, g, i)
            eg_params = eg_z = None
            eg["fit_attempts"] += 1
            try:
                from arch import arch_model
                y = g.iloc[: i + 1].dropna() * 100.0
                res = arch_model(y, mean="Zero", vol="EGARCH", p=1, o=1, q=1, dist="t",
                                 rescale=False).fit(disp="off", show_warning=False)
                eg_params, eg_z = res.params, res.std_resid.dropna().to_numpy()
            except Exception as e:  # counted and reported, never silent
                eg["fit_failures"] += 1
                eg["first_error"] = eg["first_error"] or repr(e)
        xi = x.iloc[i].to_numpy()
        if len(z) and not np.isnan(xi).any():
            sig = np.exp(xi @ beta / 2)
            for t, q in zip(taus, np.quantile(z, tq), strict=True):
                out[f"har_{_qname(t)}"][i] = sig * q
        if eg_params is not None:
            try:
                from arch import arch_model
                y = g.iloc[: i + 1].dropna() * 100.0
                v = arch_model(y, mean="Zero", vol="EGARCH", p=1, o=1, q=1, dist="t",
                               rescale=False).fix(eg_params).forecast(horizon=1).variance
                sig = np.sqrt(v.iloc[-1, 0]) / 100.0
                for t, q in zip(taus, np.quantile(eg_z, tq), strict=True):
                    out[f"egarch_{_qname(t)}"][i] = sig * q
            except Exception as e:
                eg["forecast_failures"] += 1
                eg["first_error"] = eg["first_error"] or repr(e)
        past = g.iloc[: i + 1].dropna().to_numpy()
        for t, q in zip(taus, np.quantile(past, tq), strict=True):
            out[f"hist_{_qname(t)}"][i] = q
    if eg["fit_attempts"] and eg["fit_failures"] == eg["fit_attempts"]:
        raise RuntimeError(f"every EGARCH fit failed; first error: {eg['first_error']}")
    res = pd.DataFrame(out, index=ds.index)
    res["actual"] = g.shift(-1)
    res["target_date"] = pd.Series(ds.index, index=ds.index).shift(-1)
    res = res.iloc[start : n - 1]
    res.attrs["egarch"] = eg
    return res


def md_table(df: pd.DataFrame) -> str:
    cols = [df.index.name or ""] + [str(c) for c in df.columns]
    rows = [" | ".join(cols), " | ".join("---" for _ in cols)]
    for k, r in df.iterrows():
        rows.append(" | ".join([str(k)] + [f"{v:.4g}" if isinstance(v, float) else str(v)
                                           for v in r]))
    return "\n".join("| " + r + " |" for r in rows)


def _common(fc: pd.DataFrame) -> pd.DataFrame:
    """Rows where every model and the actual are present: all models scored on the same days."""
    return fc.dropna()


def _split_target(fc: pd.DataFrame) -> dict:
    """Dev/holdout by the date the gap happens (target), not the forecast origin."""
    t = fc["target_date"]
    return {"dev": fc[t < HOLDOUT_START], "holdout": fc[t >= HOLDOUT_START]}


def _score(fc: pd.DataFrame, taus) -> pd.DataFrame:
    rows = []
    lo, hi = _qname(min(taus)), _qname(max(taus))
    for part, dm in _split_target(_common(fc)).items():
        for m in MODELS:
            if dm.empty:
                continue
            row = {"part": part, "model": m, "n": len(dm)}
            for t in taus:
                row[f"pinball_{_qname(t)}_bp"] = pinball(dm.actual, dm[f"{m}_{_qname(t)}"], t) * 1e4
            row["band_coverage"] = float(
                ((dm.actual >= dm[f"{m}_{lo}"]) & (dm.actual <= dm[f"{m}_{hi}"])).mean())
            rows.append(row)
    return pd.DataFrame(rows).set_index(["part", "model"])


def _dm(fc: pd.DataFrame, taus, a="har", b="egarch") -> pd.DataFrame:
    """Per-day pinball loss (mean over taus) difference a - b; negative = a better."""
    def loss(m):
        e = {t: fc.actual - fc[f"{m}_{_qname(t)}"] for t in taus}
        return sum(np.maximum(t * e[t], (t - 1) * e[t]) for t in taus) / len(taus)
    fc = _common(fc)
    d = (loss(a) - loss(b)).to_frame("d").assign(target_date=fc["target_date"])
    rows = {p: paired(x["d"], pd.Series(0.0, index=x.index))
            for p, x in _split_target(d).items() if len(x)}
    return pd.DataFrame({p: {"mean_diff_bp": v["mean_diff"] * 1e4, "NW_t": v["t"], "n": v["n"]}
                         for p, v in rows.items()}).T.rename_axis("part")


def run(clean=CLEAN, out=RESULTS, taus=(0.05, 0.5, 0.95)) -> str:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    md = ["# Overnight gap-size forecasts", "",
          "Walk-forward, expanding window, refit every 20 sessions. Pinball in bp of price.",
          "HAR: log(gap^2) on log mean gap^2 over 1/5/22 sessions; quantiles = exp(fit/2) x "
          "empirical quantiles of training standardized gaps.", ""]
    csvs = []
    for sym in ("NIFTY", "BANKNIFTY"):
        fc = walk_forward_quantiles(build_dataset(sym, clean), taus)
        sc = _score(fc, taus)
        eg = fc.attrs["egarch"]
        csvs.append(sc.reset_index().assign(index=sym))
        md += [f"## {sym}", "",
               f"Scored on {len(_common(fc))} common rows (every model present), split by "
               f"target date. EGARCH: {eg['fit_failures']}/{eg['fit_attempts']} fits failed, "
               f"{eg['forecast_failures']} forecast failures; first error: {eg['first_error']}.",
               "", md_table(sc), "",
               "HAR minus EGARCH pinball (mean over taus, bp; paired NW t):", "",
               md_table(_dm(fc, taus)), ""]
    pd.concat(csvs).to_csv(out / "gapsize.csv", index=False)
    text = "\n".join(md)
    (out / "gapsize.md").write_text(text)
    return text
