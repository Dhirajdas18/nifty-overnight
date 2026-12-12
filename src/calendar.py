import pandas as pd

from .config import CLEAN


def trading_days(clean=CLEAN) -> pd.DataFrame:
    """Sessions = Nifty 50 dates in index_daily; Saturday/Muhurat get special=True."""
    idx = pd.read_parquet(f"{clean}/index_daily.parquet")
    dates = pd.DatetimeIndex(sorted(idx.loc[idx["index"] == "Nifty 50", "date"].unique()))
    df = pd.DataFrame(index=pd.Index(dates, name="date"))
    df["special"] = dates.day_of_week >= 5
    df["next_date"] = pd.Series(dates, index=dates).shift(-1)
    df["gap_days"] = (df["next_date"] - df.index).dt.days
    return df
