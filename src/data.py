import pandas as pd
import yfinance as yf

TICKERS = {"NIFTY": "^NSEI", "SENSEX": "^BSESN"}

def download_index(ticker: str, start: str = "2010-01-01") -> pd.DataFrame:
    raw = yf.download(
        ticker, start=start, auto_adjust=False,
        actions=False, progress=False, threads=False
    )
    if raw.empty:
        raise RuntimeError(f"No data returned for {ticker}. Check ticker/network.")

    if isinstance(raw.columns, pd.MultiIndex):
        # yfinance may return (Price, Ticker) or (Ticker, Price).
        if ticker in raw.columns.get_level_values(-1):
            raw.columns = raw.columns.get_level_values(0)
        else:
            raw.columns = raw.columns.get_level_values(-1)

    needed = ["Open", "High", "Low", "Close", "Volume"]
    missing = [c for c in needed if c not in raw.columns]
    if missing:
        raise ValueError(f"Missing columns for {ticker}: {missing}")

    df = raw[needed].copy()
    df.index = pd.to_datetime(df.index).tz_localize(None)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    return df

def download_all(start: str = "2010-01-01") -> dict:
    return {name: download_index(ticker, start) for name, ticker in TICKERS.items()}
