import numpy as np
import pandas as pd

from .calendar import nights, trading_days
from .config import CLEAN


def make_dataset(index_name: str, own: pd.DataFrame, other: pd.DataFrame) -> pd.DataFrame:
    """
    Row t: features known at close t.
    Target row t: log(Open[t+1] / Close[t]).
    Cross-index same-date features use only that date's close-known OHLC data.
    """
    d = own.copy()
    o = other.copy().add_prefix("OTHER_")

    d["close_ret_1"] = np.log(d["Close"] / d["Close"].shift(1))
    d["overnight_gap"] = np.log(d["Open"] / d["Close"].shift(1))
    d["intraday_ret"] = np.log(d["Close"] / d["Open"])
    d["range_pct"] = (d["High"] - d["Low"]) / d["Close"]
    d["close_location"] = (d["Close"] - d["Low"]) / (d["High"] - d["Low"]).replace(0, np.nan)

    for lag in [1, 2, 3, 5, 10]:
        d[f"ret_lag_{lag}"] = d["close_ret_1"].shift(lag - 1)
        d[f"gap_lag_{lag}"] = d["overnight_gap"].shift(lag - 1)
        d[f"intraday_lag_{lag}"] = d["intraday_ret"].shift(lag - 1)

    for w in [5, 10, 20, 60]:
        d[f"ret_mean_{w}"] = d["close_ret_1"].rolling(w).mean()
        d[f"ret_vol_{w}"] = d["close_ret_1"].rolling(w).std()
        d[f"range_mean_{w}"] = d["range_pct"].rolling(w).mean()

    for w in [5, 20, 50]:
        ma = d["Close"].rolling(w).mean()
        d[f"ma_distance_{w}"] = d["Close"] / ma - 1

    # Cross-index features from the other index's own rows, then aligned by date.
    # Missing sessions stay missing; no forward-fill across a holiday.
    o["other_close_ret"] = np.log(o["OTHER_Close"] / o["OTHER_Close"].shift(1))
    o["other_gap"] = np.log(o["OTHER_Open"] / o["OTHER_Close"].shift(1))
    o["other_intraday_ret"] = np.log(o["OTHER_Close"] / o["OTHER_Open"])
    aligned = d.join(o[["OTHER_Open", "OTHER_High", "OTHER_Low", "OTHER_Close", "OTHER_Volume",
                        "other_close_ret", "other_gap", "other_intraday_ret"]], how="left")
    aligned["cross_return_spread"] = aligned["close_ret_1"] - aligned["other_close_ret"]

    # Target is next available session's open relative to current close.
    aligned["target_gap"] = np.log(
        aligned["Open"].shift(-1) / aligned["Close"]
    )
    aligned["target_direction"] = (aligned["target_gap"] > 0).astype(int)

    # Do not use raw price levels or next-session fields as predictors.
    return aligned.replace([np.inf, -np.inf], np.nan)


_NAMES = {"NIFTY": "Nifty 50", "BANKNIFTY": "Nifty Bank"}
_OTHER = {"NIFTY": "SENSEX", "SENSEX": "NIFTY", "BANKNIFTY": "NIFTY"}


def _prices(index: str, clean) -> pd.DataFrame:
    if index == "SENSEX":
        y = pd.read_parquet(f"{clean}/yahoo_daily.parquet")
        d = y[y["ticker"] == "^BSESN"]
    else:
        i = pd.read_parquet(f"{clean}/index_daily.parquet")
        d = i[i["index"] == _NAMES[index]]
    d = d.drop_duplicates("date", keep="last").set_index("date").sort_index()
    d = d[["open", "high", "low", "close"]]
    d.columns = ["Open", "High", "Low", "Close"]
    d["Volume"] = np.nan  # not in the official tables; never a feature
    return d


def build_dataset(index: str, clean=CLEAN) -> pd.DataFrame:
    """Dataset on the official calendar (special sessions dropped). The target (and the
    overnight_gap into a row) is NaN unless the night is valid under calendar.nights, so a
    return never spans a special session or a session missing from the price source.
    target_date = the session the target gap happens on (for the dev/holdout split)."""
    cal = trading_days(clean)
    ok = nights(cal)["next_date"]
    cal = cal[~cal["special"]]
    own = _prices(index, clean).reindex(cal.index)
    other = _prices(_OTHER[index], clean).reindex(cal.index)
    ds = make_dataset(index, own, other)
    ds["target_date"] = ok.reindex(ds.index)
    bad = ds["target_date"].isna()
    ds.loc[bad, "target_gap"] = np.nan
    ds["target_direction"] = ds["target_direction"].where(ds["target_gap"].notna())
    ds.loc[~ds.index.isin(ok.to_numpy()), "overnight_gap"] = np.nan
    return ds
