import numpy as np
import pandas as pd
import pytest

from src import cli
from src.nse_parse import url_index
from src.yahoo import TICKERS


def synthetic_clean(tmp_path):
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2023-09-01", "2026-06-30")
    n = len(dates)

    def prices():
        px = 15000 * np.exp(np.cumsum(rng.normal(0, 0.008, n)))
        op = px * np.exp(rng.normal(0.0003, 0.004, n))
        return pd.DataFrame({"open": np.r_[px[0], op[1:]], "high": px * 1.01, "low": px * 0.99,
                             "close": px})

    c = tmp_path / "clean"
    c.mkdir()
    nifty = prices().assign(date=dates)
    idx = pd.concat([nifty.assign(index="Nifty 50"),
                     prices().assign(date=dates, index="Nifty Bank"),
                     prices().assign(date=dates, index="India VIX")])
    idx.to_parquet(c / "index_daily.parquet")
    pd.concat([prices().assign(date=dates, ticker=t) for t in TICKERS]).to_parquet(
        c / "yahoo_daily.parquet")
    fut = nifty.assign(symbol="NIFTY", expiry=dates[-1] + pd.Timedelta(days=15), last=np.nan,
                       contracts=10, oi=10)
    fut.drop(columns="index", errors="ignore").to_parquet(c / "fut_daily.parquet")
    near = nifty["close"].round(-2)
    rows = []
    for k in (0, 1):
        for t in ("CE", "PE"):
            rows.append(pd.DataFrame({
                "date": dates, "symbol": "NIFTY", "expiry": dates + pd.Timedelta(days=3),
                "strike": near + 50 * k, "opt_type": t, "open": 100.0, "high": 110.0, "low": 90.0,
                "close": 100.0 + rng.normal(0, 5, n), "last": 100.0, "contracts": 10, "oi": 10,
                "underlying": np.nan}))
    pd.concat(rows).to_parquet(c / "opt_daily.parquet")
    pd.DataFrame({"date": dates, "client_type": "FII", "fut_idx_long": 100.0 + rng.random(n),
                  "fut_idx_short": 90.0, "fut_stk_long": 1.0, "fut_stk_short": 1.0,
                  "opt_idx_call_long": 1.0, "opt_idx_put_long": 1.0, "opt_idx_call_short": 1.0,
                  "opt_idx_put_short": 1.0}).to_parquet(c / "participant.parquet")
    syms = [f"S{i:02d}" for i in range(60)]
    cm = pd.DataFrame([(d, s, 100 * (1 + rng.normal(0, 0.005)), 101, 99, 100.5, 100, 100 + i)
                       for d in dates for i, s in enumerate(syms)],
                      columns=["date", "symbol", "open", "high", "low", "close", "prev_close",
                               "turnover"])
    cm.to_parquet(c / "cm_daily.parquet")
    gd = []
    for s in (1, 2):
        g = prices().assign(date=dates, session=s, expiry=dates[-1] + pd.Timedelta(days=15),
                            settle=100.0, contracts=5)
        gd.append(g[["date", "session", "expiry", "open", "high", "low", "close", "settle",
                     "contracts"]])
    pd.concat(gd).to_parquet(c / "gift_daily.parquet")
    days = dates[dates >= "2026-12-01"] if (dates >= "2026-12-01").any() else dates[-5:]
    bars = [(d + pd.Timedelta(hours=15, minutes=25), 1, 1, 1, 100.0) for d in days]
    pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close"]).to_parquet(
        c / "nifty_5m.parquet")
    return c


def test_report_all_on_fixture_clean_dir(tmp_path):
    c = synthetic_clean(tmp_path)
    out = tmp_path / "res"
    cli.report("all", c, out)
    for n in cli.REPORTS:
        assert (out / f"{n}.md").exists(), n


def test_url_wiring_and_arg_parsing(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli, "fetch", lambda *a, **k: seen.setdefault("a", a))
    cli.main(["fetch", "index", "--start", "2024-01-02", "--max-minutes", "5"])
    assert seen["a"][0] == "index" and str(seen["a"][1]) == "2024-01-02" and seen["a"][2] == 5
    assert url_index(pd.Timestamp("2024-01-02")).endswith("02012024.csv")
    with pytest.raises(SystemExit):
        cli.main(["report", "nope"])


def test_fetch_index_then_fo_and_cm_from_fixtures(tmp_path, monkeypatch):
    from datetime import date

    from src import store
    from tests.conftest import FIX

    d = date(2026, 12, 11)
    files = {"ind_close": "index_20261211.csv", "BhavCopy_NSE_FO": "fo_new_20261211.zip",
             "BhavCopy_NSE_CM": "cm_new.zip"}

    def fake_get(url, session=None, **kw):
        name = next(v for k, v in files.items() if k in url)
        return (FIX / name).read_bytes()

    monkeypatch.setattr(store.http, "get", fake_get)
    c = tmp_path / "clean"
    for ds in ("index", "fo", "cm"):
        cli.fetch(ds, d, 1, clean=c, end=d)
    idx = pd.read_parquet(c / "index_daily.parquet")
    assert (idx["date"] == pd.Timestamp(d)).all() and "Nifty 50" in set(idx["index"])
    fut = pd.read_parquet(c / "fut_daily.parquet")
    assert len(fut) and (fut["date"] == pd.Timestamp(d)).all()
    assert (c / "opt_daily.parquet").exists() and len(pd.read_parquet(c / "cm_daily.parquet"))
    assert (c / "_status" / "fut_daily.txt").read_text() == "2026-12-11 ok\n"
