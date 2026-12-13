from pathlib import Path

import pandas as pd

from .config import CLEAN

SPECIAL_SESSIONS = Path(__file__).parent / "special_sessions.csv"


def special_dates() -> pd.DatetimeIndex:
    """Weekday special sessions (Muhurat) from the sourced list; weekends are flagged by weekday."""
    return pd.DatetimeIndex(pd.read_csv(SPECIAL_SESSIONS, parse_dates=["date"])["date"])


def calendar_frame(dates, index_dates=None) -> pd.DataFrame:
    """Calendar on `dates`. special = weekend or listed Muhurat session; has_index = the date
    has a Nifty 50 row (all True when index_dates is None)."""
    dates = pd.DatetimeIndex(sorted(set(pd.DatetimeIndex(dates))))
    df = pd.DataFrame(index=pd.Index(dates, name="date"))
    df["special"] = (dates.day_of_week >= 5) | dates.isin(special_dates())
    df["has_index"] = True if index_dates is None else dates.isin(index_dates)
    df["next_date"] = pd.Series(dates, index=dates).shift(-1)
    df["gap_days"] = (df["next_date"] - df.index).dt.days
    return df


def trading_days(clean=CLEAN) -> pd.DataFrame:
    """Sessions = union of dates in index_daily (Nifty 50), fut_daily and cm_daily where present,
    so a missing index file never merges two sessions into one night."""
    clean = Path(clean)
    idx = pd.read_parquet(clean / "index_daily.parquet", columns=["date", "index"])
    idx_dates = pd.DatetimeIndex(idx.loc[idx["index"] == "Nifty 50", "date"].unique())
    dates = [idx_dates]
    for t in ("fut_daily", "cm_daily"):
        if (clean / f"{t}.parquet").exists():
            dates.append(pd.DatetimeIndex(
                pd.read_parquet(clean / f"{t}.parquet", columns=["date"])["date"].unique()))
    return calendar_frame(dates[0].append(dates[1:]), idx_dates)


def index_gaps(cal: pd.DataFrame) -> pd.DatetimeIndex:
    """Sessions present in fut/cm data but missing from index_daily."""
    return cal.index[~cal["has_index"].to_numpy(bool)]


def nights(cal: pd.DataFrame) -> pd.DataFrame:
    """The one night rule for every study: session t -> next session, kept only if neither end
    is a special session and the next session has an index row. Index: t; column next_date.
    attrs: dropped counts {"special": ..., "index_gap": ...}."""
    c = cal[cal["next_date"].notna()]
    special = c["special"].to_numpy(bool) | c["next_date"].map(cal["special"]).to_numpy(bool)
    gap = ~special & ~c["next_date"].map(cal["has_index"]).to_numpy(bool)
    out = c.loc[~special & ~gap, ["next_date"]]
    out.attrs = {"special": int(special.sum()), "index_gap": int(gap.sum())}
    return out
