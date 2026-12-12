import numpy as np
import pandas as pd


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

    # Cross-index features, aligned by date. Missing sessions remain missing;
    # do not forward-fill across a holiday and pretend it is a new observation.
    aligned = d.join(o[["OTHER_Open", "OTHER_High", "OTHER_Low",
                        "OTHER_Close", "OTHER_Volume"]], how="left")
    aligned["other_close_ret"] = np.log(
        aligned["OTHER_Close"] / aligned["OTHER_Close"].shift(1)
    )
    aligned["other_gap"] = np.log(
        aligned["OTHER_Open"] / aligned["OTHER_Close"].shift(1)
    )
    aligned["other_intraday_ret"] = np.log(
        aligned["OTHER_Close"] / aligned["OTHER_Open"]
    )
    aligned["cross_return_spread"] = (
        aligned["close_ret_1"] - aligned["other_close_ret"]
    )

    # Target is next available session's open relative to current close.
    aligned["target_gap"] = np.log(
        aligned["Open"].shift(-1) / aligned["Close"]
    )
    aligned["target_direction"] = (aligned["target_gap"] > 0).astype(int)

    # Do not use raw price levels or next-session fields as predictors.
    return aligned.replace([np.inf, -np.inf], np.nan)
