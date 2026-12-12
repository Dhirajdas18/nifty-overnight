import time

import pandas as pd
import yfinance as yf

from .config import CLEAN

TICKERS = ["^NSEI", "^BSESN", "^NSEBANK", "^N225", "^HSI", "^KS11", "^GSPC",
           "INFY", "HDB", "IBN", "WIT", "RDY", "INR=X"]


def _download(tickers, retries=3, pause=5.0, **kw):
    """yf.download with retries; raises naming every ticker that is empty/all-NaN."""
    bad = list(tickers)
    for i in range(retries):
        df = yf.download(tickers, threads=False, progress=False, auto_adjust=False,
                         group_by="ticker", **kw)
        bad = [t for t in tickers
               if df is None or df.empty or t not in df.columns.get_level_values(0)
               or df[t].dropna(how="all").empty]
        if not bad:
            return df
        time.sleep(pause * (i + 1))
    raise RuntimeError(f"yahoo: no data for {', '.join(bad)}")


def _long(df, tickers, ts_col):
    parts = []
    for t in tickers:
        x = df[t][["Open", "High", "Low", "Close"]].dropna(how="all")
        x.columns = ["open", "high", "low", "close"]
        x.index.name = ts_col
        parts.append(x.reset_index().assign(ticker=t))
    out = pd.concat(parts, ignore_index=True)
    out[ts_col] = pd.to_datetime(out[ts_col])
    if out[ts_col].dt.tz is not None:
        out[ts_col] = out[ts_col].dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    return out


def download_daily(tickers=TICKERS, start="2007-01-01") -> pd.DataFrame:
    df = _download(list(tickers), start=start, interval="1d")
    out = _long(df, list(tickers), "date")
    return out[["date", "ticker", "open", "high", "low", "close"]]


def update_5m(clean=CLEAN) -> int:
    """Merge the last 60 days of ^NSEI 5-minute bars into nifty_5m.parquet; return rows added."""
    path = type(clean)(clean) / "nifty_5m.parquet"
    df = _download(["^NSEI"], period="60d", interval="5m")
    new = _long(df, ["^NSEI"], "ts").drop(columns="ticker")
    old = pd.read_parquet(path) if path.exists() else new.iloc[0:0]
    both = pd.concat([old, new]).drop_duplicates("ts", keep="last").sort_values("ts")
    path.parent.mkdir(parents=True, exist_ok=True)
    both.to_parquet(path.with_name(path.name + ".tmp"), index=False)
    path.with_name(path.name + ".tmp").replace(path)
    return len(both) - len(old)
