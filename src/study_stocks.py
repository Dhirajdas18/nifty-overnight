from pathlib import Path

import numpy as np
import pandas as pd

from .evaluation import nw_mean_t, split

TOP_N = 50
MIN_OBS = 200


def monthly_universe(cm: pd.DataFrame) -> pd.DataFrame:
    """Per month: top 50 by prior-month median turnover with >= 200 obs in the prior 12 months."""
    cm = cm.assign(month=cm["date"].dt.to_period("M"))
    med = cm.groupby(["month", "symbol"])["turnover"].median().rename("med").reset_index()
    cnt = cm.groupby(["month", "symbol"]).size().rename("n").reset_index()
    rows = []
    for m in sorted(med["month"].unique()):
        nxt = m + 1
        prior = med[med["month"] == m].nlargest(TOP_N, "med")
        c = cnt[(cnt["month"] > m - 12) & (cnt["month"] <= m)].groupby("symbol")["n"].sum()
        for s in prior["symbol"]:
            if c.get(s, 0) >= MIN_OBS:
                rows.append((nxt.to_timestamp(), s))
    return pd.DataFrame(rows, columns=["month", "symbol"])


def _returns(cm: pd.DataFrame) -> pd.DataFrame:
    cm = cm[(cm["prev_close"] > 0) & (cm["open"] > 0)].copy()
    cm["night"] = cm["open"] / cm["prev_close"] - 1
    cm["day"] = cm["close"] / cm["open"] - 1
    cm["month"] = cm["date"].dt.to_period("M").dt.to_timestamp()
    return cm


def _pooled(r: pd.DataFrame, uni: pd.DataFrame) -> pd.DataFrame:
    r = r.merge(uni, on=["month", "symbol"])
    daily = r.groupby("date")[["night", "day"]].mean()
    out = {}
    for name, part in split(daily).items():
        row = {"n_days": len(part)}
        for c in ("night", "day"):
            m, t = nw_mean_t(part[c]) if len(part) > 2 else (np.nan, np.nan)
            row[f"{c}_bp"], row[f"{c}_t"] = m * 1e4, t
        out[name] = row
    return pd.DataFrame(out).T


def _sort(r: pd.DataFrame, uni: pd.DataFrame) -> pd.DataFrame:
    """Lou-Polk-Skouras: sort on past-12-month overnight sum, quintiles, next-month mean returns."""
    ms = r.groupby(["symbol", "month"])[["night", "day"]].agg(["sum", "mean"])
    ms.columns = ["night_sum", "night_mean", "day_sum", "day_mean"]
    ms = ms.reset_index()
    rows = []
    for m, u in uni.groupby("month"):
        past = ms[(ms["month"] >= m - pd.DateOffset(months=12)) & (ms["month"] < m)]
        sig = past.groupby("symbol")["night_sum"].sum().reindex(u["symbol"]).dropna()
        cur = ms[ms["month"] == m].set_index("symbol")
        sig = sig[sig.index.isin(cur.index)]
        if len(sig) < 10:
            continue
        q = pd.qcut(sig.rank(method="first"), 5, labels=False) + 1
        g = cur.loc[sig.index, ["night_mean", "day_mean"]].groupby(q.to_numpy()).mean()
        if len(g) == 5:
            rows.append(
                {
                    "month": m,
                    "night_spread": g.loc[5, "night_mean"] - g.loc[1, "night_mean"],
                    "day_spread": g.loc[5, "day_mean"] - g.loc[1, "day_mean"],
                }
            )
    return (
        pd.DataFrame(rows).set_index("month")
        if rows
        else pd.DataFrame(columns=["night_spread", "day_spread"], index=pd.DatetimeIndex([]))
    )


def run(clean: Path, out: Path) -> str:
    clean, out = Path(clean), Path(out)
    cm = pd.read_parquet(clean / "cm_daily.parquet")
    uni = monthly_universe(cm)
    r = _returns(cm)
    pooled = _pooled(r, uni)
    sort = _sort(r, uni)
    lines = [
        "# Stocks: night vs day cross-section",
        "",
        "Descriptive, no costs. Night = open / prev_close - 1 (prev_close adjusted by NSE); "
        "day = close / open - 1. Universe: top 50 by prior-month median turnover.",
        "",
        "## Pooled equal-weight daily mean (bp), Newey-West t",
        "",
        pooled.round(3).to_string(),
        "",
        "## Past-12-month overnight sort, Q5 - Q1 next-month mean daily return (bp)",
        "",
    ]
    rows = {}
    for name, part in split(sort).items():
        row = {"n_months": len(part)}
        for c in ("night_spread", "day_spread"):
            m, t = nw_mean_t(part[c], lags=3) if len(part) > 4 else (np.nan, np.nan)
            row[f"{c}_bp"], row[f"{c}_t"] = m * 1e4, t
        rows[name] = row
    lines.append(pd.DataFrame(rows).T.round(3).to_string())
    md = "\n".join(lines) + "\n"
    out.mkdir(parents=True, exist_ok=True)
    pooled.to_csv(out / "stocks.csv")
    sort.to_csv(out / "stocks_sort.csv")
    (out / "stocks.md").write_text(md)
    return md
