"""Extra features, each tagged by when it is known.

close_print: known once the 15:30 IST close of date t is printed. NOT tradable at that close
    before 2026-12-07: the index close is the 15:00-15:30 VWAP and index futures stop at 15:30,
    so no futures fill exists after the signal is known (from 2026-12-07 they trade to 15:45).
pre_open: known only after the close of t but before the open of t+1 (forecasts the open; not
tradable at the close). Row t of every frame is the feature for the gap t close -> t+1 open.
"""
from pathlib import Path

import numpy as np
import pandas as pd

from .nseix_parse import gift_night_ret

ASIA = {"^N225": "n225", "^HSI": "hsi", "^KS11": "ks11"}
ADR = ["INFY", "HDB", "IBN", "WIT", "RDY"]


def _day_ret(clean, tickers: dict[str, str], dates) -> pd.DataFrame:
    """Day-t log return of each ticker's own previous available close; NaN if no print on t."""
    y = pd.read_parquet(f"{clean}/yahoo_daily.parquet")
    out = {}
    for t, name in tickers.items():
        c = y[y["ticker"] == t].drop_duplicates("date", keep="last").set_index("date")["close"]
        c = c.sort_index()
        out[f"{name}_ret"] = np.log(c / c.shift(1)).reindex(dates)
    return pd.DataFrame(out, index=dates)


def asia(clean, dates):
    # Tokyo, Hong Kong and Seoul close before 15:30 IST: day-t returns are known by the close print.
    return _day_ret(clean, ASIA, pd.DatetimeIndex(dates))


def us(clean, dates):
    return _day_ret(clean, {"^GSPC": "spx"}, pd.DatetimeIndex(dates))


def adr(clean, dates):
    return _day_ret(clean, {t: t.lower() for t in ADR}, pd.DatetimeIndex(dates))


def gift(clean, dates):
    g = pd.read_parquet(f"{clean}/gift_daily.parquet")
    dates = pd.DatetimeIndex(dates)
    return gift_night_ret(g, dates).to_frame().set_axis(dates)


def fii(clean, dates):
    """FII index-futures long share and its 1-day change, both from the previous session (t-1):
    the participant file for t is published after the close."""
    p = pd.read_parquet(f"{clean}/participant.parquet")
    p = p[p["client_type"] == "FII"].drop_duplicates("date", keep="last").set_index("date")
    p = p.sort_index()
    dates = pd.DatetimeIndex(dates)
    share = (p["fut_idx_long"] / (p["fut_idx_long"] + p["fut_idx_short"])).reindex(dates)
    return pd.DataFrame({"fii_long_share": share.shift(1),
                         "fii_long_share_chg": share.diff().shift(1)}, index=dates)


def calendar(clean, dates):
    dates = pd.DatetimeIndex(dates)
    nxt = pd.Series(dates, index=dates).shift(-1)
    gap = (nxt - dates).dt.days
    expected = np.where(dates.day_of_week == 4, 3, 1)
    f = pd.read_parquet(f"{clean}/fut_daily.parquet", columns=["expiry"])
    ex = pd.Series(pd.to_datetime(f["expiry"].unique()))
    monthly = pd.DatetimeIndex(ex.groupby([ex.dt.year, ex.dt.month]).max())
    return pd.DataFrame({
        "next_weekday": nxt.dt.day_of_week,
        "gap_days": gap,
        "pre_holiday": (gap > expected).astype(int),
        "expiry_today": dates.isin(monthly).astype(int),
        "expiry_next": nxt.isin(monthly).astype(int),
    }, index=dates)


FEATURES = {
    "asia": (asia, "close_print"),
    "calendar": (calendar, "close_print"),
    "fii": (fii, "close_print"),
    "us": (us, "pre_open"),
    "adr": (adr, "pre_open"),
    "gift": (gift, "pre_open"),
}


def add_features(ds: pd.DataFrame, names, clean) -> pd.DataFrame:
    parts = [FEATURES[n][0](Path(clean), ds.index) for n in names]
    dup = [c for p in parts for c in p.columns]
    return pd.concat([ds.drop(columns=dup, errors="ignore"), *parts], axis=1)
