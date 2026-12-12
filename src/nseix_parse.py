import io
import re

import numpy as np
import pandas as pd

_CONTRACT = re.compile(r"^FUTIDXNIFTY(\d{2}-[A-Z]{3}-\d{4})$")  # excludes NIFTYIT etc.


def url_gift(d, session: int):
    tag = "T" if session == 1 else "T1"
    return f"https://www.nseix.com/api/content/daily_report/G_{tag}_Bhavcopy_FO_{d:%d%m%y}.CSV"


def parse_gift(d, raw: bytes, session: int):
    """GIFT Nifty futures, nearest traded expiry. None if the body is not a bhavcopy."""
    text = raw.decode("utf-8-sig", "replace")
    if not text.lstrip().startswith("CONTRACT_D"):
        return None
    df = pd.read_csv(io.StringIO(text))
    df.columns = df.columns.str.strip()
    m = df["CONTRACT_D"].astype(str).str.strip().str.extract(_CONTRACT)[0]
    df = df[m.notna()].copy()
    df["expiry"] = pd.to_datetime(m[m.notna()], format="%d-%b-%Y")
    for c in ["OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRIC", "SETTLEMENT", "TRD_NO_CON"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df[df["TRD_NO_CON"] > 0].sort_values("expiry").head(1)  # may be empty: holiday file
    return pd.DataFrame({
        "session": session, "expiry": df["expiry"], "open": df["OPEN_PRICE"],
        "high": df["HIGH_PRICE"], "low": df["LOW_PRICE"], "close": df["CLOSE_PRIC"],
        "settle": df["SETTLEMENT"], "contracts": df["TRD_NO_CON"],
    }).reset_index(drop=True)


def gift_night_ret(gift: pd.DataFrame, dates) -> pd.Series:
    """log(session-2 close / session-1 close) of the files dated t; NaN if either is missing."""
    g = gift.assign(close=gift["close"].where(gift["close"] > 0))
    idx = pd.DatetimeIndex(dates)
    c = g.pivot_table(index="date", columns="session", values="close", aggfunc="last")
    e = g.pivot_table(index="date", columns="session", values="expiry", aggfunc="last")
    c, e = (x.reindex(idx).reindex(columns=[1, 2]) for x in (c, e))
    return np.log(c[2] / c[1]).where(e[1] == e[2]).rename("gift_night_ret")  # same contract only
