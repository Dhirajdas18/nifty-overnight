import numpy as np
import pandas as pd
import pytest

from src import yahoo


def _fake(tickers, **kw):
    idx = pd.date_range("2024-01-01", periods=3)
    cols = pd.MultiIndex.from_product([tickers, ["Open", "High", "Low", "Close"]])
    df = pd.DataFrame(1.0, index=idx, columns=cols)
    if "BAD" in tickers:
        df["BAD"] = np.nan
    return df


def test_yahoo_retry_names_missing_ticker(monkeypatch):
    calls = []
    monkeypatch.setattr(yahoo.yf, "download",
                        lambda t, **kw: calls.append(kw) or _fake(["OK", "BAD"]))
    monkeypatch.setattr(yahoo.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError, match="no data for BAD$"):
        yahoo.download_daily(["OK", "BAD"], "2024-01-01")
    assert len(calls) == 3 and all(c["threads"] is False for c in calls)


def test_download_daily_long(monkeypatch):
    monkeypatch.setattr(yahoo.yf, "download", lambda t, **kw: _fake(["OK"]))
    out = yahoo.download_daily(["OK"], "2024-01-01")
    assert list(out.columns) == ["date", "ticker", "open", "high", "low", "close"] and len(out) == 3


def test_update_5m_merges_and_counts(monkeypatch, tmp_path):
    idx = pd.date_range("2026-12-11 09:15", periods=3, freq="5min", tz="Asia/Kolkata")
    cols = pd.MultiIndex.from_product([["^NSEI"], ["Open", "High", "Low", "Close"]])
    fake = pd.DataFrame(1.0, index=idx, columns=cols)
    monkeypatch.setattr(yahoo.yf, "download", lambda t, **kw: fake)
    assert yahoo.update_5m(tmp_path) == 3
    assert yahoo.update_5m(tmp_path) == 0
    ts = pd.read_parquet(tmp_path / "nifty_5m.parquet").ts
    assert ts.iloc[0] == pd.Timestamp("2026-12-11 09:15")


def test_update_5m_converts_utc_to_ist(monkeypatch, tmp_path):
    idx = pd.date_range("2026-12-11 03:45", periods=2, freq="5min", tz="UTC")
    cols = pd.MultiIndex.from_product([["^NSEI"], ["Open", "High", "Low", "Close"]])
    fake = pd.DataFrame(1.0, index=idx, columns=cols)
    monkeypatch.setattr(yahoo.yf, "download", lambda t, **kw: fake)
    yahoo.update_5m(tmp_path)
    ts = pd.read_parquet(tmp_path / "nifty_5m.parquet").ts
    assert ts.iloc[0] == pd.Timestamp("2026-12-11 09:15")
