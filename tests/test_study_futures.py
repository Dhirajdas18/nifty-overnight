import numpy as np
import pandas as pd

from src.calendar import calendar_frame, trading_days
from src.costs import round_trip
from src.evaluation import deflated_sharpe
from src.study_futures import SIG, deflated_table, night_returns, run, trade_cost


def _cal(dates):
    return calendar_frame(dates)


def _fut(rows):
    df = pd.DataFrame(rows, columns=["date", "expiry", "open", "close", "last"])
    df["symbol"] = "NIFTY"
    for c in ("date", "expiry"):
        df[c] = pd.to_datetime(df[c])
    return df


def test_night_skips_expiring_contract():
    # Thursday 2024-08-01 is the expiry day of the near contract: night must use the next one
    rows = [("2024-08-01", "2024-08-01", 100, 100, 100),
            ("2024-08-01", "2024-08-29", 200, 200, 200),
            ("2024-08-02", "2024-08-01", 100, 100, 100),
            ("2024-08-02", "2024-08-29", 202, 202, 202)]
    nr = night_returns(_fut(rows), _cal(["2024-08-01", "2024-08-02"]), "NIFTY")
    assert len(nr) == 1 and nr.expiry[0] == pd.Timestamp("2024-08-29")


def test_night_return_math():
    rows = [("2024-08-01", "2024-08-29", 190, 200, 198),
            ("2024-08-02", "2024-08-29", 202, 205, 205),
            ("2024-08-02", "2024-09-26", 0, 1, 1)]
    nr = night_returns(_fut(rows), _cal(["2024-08-01", "2024-08-02"]), "NIFTY").iloc[0]
    assert abs(nr.r_close - (202 / 200 - 1)) < 1e-12 and abs(nr.r_last - (202 / 198 - 1)) < 1e-12


def test_night_needs_positive_exit_open():
    rows = [("2024-08-01", "2024-08-29", 190, 200, 198), ("2024-08-02", "2024-08-29", 0, 205, 205)]
    assert night_returns(_fut(rows), _cal(["2024-08-01", "2024-08-02"]), "NIFTY").empty


def test_costs_applied_by_date():
    nr = pd.DataFrame({"date": pd.to_datetime(["2023-03-30", "2026-06-01"]),
                       "next_date": pd.to_datetime(["2023-03-31", "2026-06-02"])})
    c = trade_cost(nr)
    assert abs(c.iloc[0] - (round_trip("2023-03-30", "2023-03-31", "fut") + 2e-4)) < 1e-12
    assert abs(c.iloc[1] - (round_trip("2026-06-01", "2026-06-02", "fut") + 2e-4)) < 1e-12
    assert c.iloc[1] > c.iloc[0]
    assert trade_cost(nr, -1).iloc[1] == c.iloc[1]  # same legs, same rates, reversed order


def test_reversed_cost_straddles_stt_change():
    # fut STT is sell-side only: 0.0125% to 2024-09-30, 0.02% from 2024-10-01.
    # Long (buy 09-30, sell 10-01) pays the new STT; short (sell 09-30, buy 10-01) the old.
    nr = pd.DataFrame({"date": pd.to_datetime(["2024-09-30"]),
                       "next_date": pd.to_datetime(["2024-10-01"])})
    # hand-typed: stamp 2e-5, txn 1.88e-5 -> 2.3364e-5 with sebi+gst (old), 2.1594e-5 (new),
    # slippage 2e-4 both sides. long = buy old + sell new incl. STT 2e-4; short = sell old
    # incl. STT 1.25e-4 + buy new.
    assert abs(trade_cost(nr, 1).iloc[0] - 4.64958e-4) < 1e-10
    assert abs(trade_cost(nr, -1).iloc[0] - 3.89958e-4) < 1e-10


def write_clean(tmp_path):
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2014-01-01", periods=900)
    px = 8000 * np.exp(np.cumsum(rng.normal(0, 0.008, len(dates))))
    op = px * np.exp(rng.normal(0.0003, 0.004, len(dates)))
    idx = pd.DataFrame({"date": dates, "index": "Nifty 50", "open": np.r_[px[0], op[1:]],
                        "high": px * 1.01, "low": px * 0.99, "close": px})
    other = idx.assign(index="Nifty Bank")
    yh = idx.rename(columns={"index": "ticker"}).assign(ticker="^BSESN")
    fut = pd.DataFrame({"date": dates, "symbol": "NIFTY",
                        "expiry": dates[-1] + pd.Timedelta(days=15),
                        "open": idx.open, "high": idx.high, "low": idx.low, "close": px,
                        "last": np.nan, "contracts": 10, "oi": 10})
    c = tmp_path / "clean"
    c.mkdir()
    pd.concat([idx, other]).to_parquet(c / "index_daily.parquet")
    yh.to_parquet(c / "yahoo_daily.parquet")
    fut.to_parquet(c / "fut_daily.parquet")
    return c


def test_run_smoke(tmp_path):
    c = write_clean(tmp_path)
    assert len(trading_days(c)) == 900
    md = run(c, tmp_path / "res")
    assert "long net (entry close)" in md and (tmp_path / "res" / "futures.csv").exists()


def test_signal_variant_is_diagnostic_only(tmp_path):
    c = write_clean(tmp_path)
    md = run(c, tmp_path / "res")
    head = md.split("Futures night return minus index gap")[0]
    assert SIG not in head  # not in the headline table
    assert "DIAGNOSTIC, not tradable before 2026-12-07" in md
    assert "n_trials = 2: the distinct strategies tested here (NIFTY always-long, NIFTY " \
           "signal-timed (diagnostic))" in md


def test_deflated_sharpe_uses_dev_only():
    rng = np.random.default_rng(1)
    ix = pd.bdate_range("2023-01-02", "2025-06-30")
    a = pd.Series(rng.normal(2e-4, 1e-2, len(ix)), index=ix)
    b = pd.Series(rng.normal(0, 1e-2, len(ix)), index=ix)
    t1, k = deflated_table({"a": a, "b": b})
    a2 = a.copy()
    a2[a2.index >= "2025-01-01"] += 0.05  # holdout must not move it
    t2, _ = deflated_table({"a": a2, "b": b})
    assert k == 2 and t1.equals(t2)
    dev = ix < "2025-01-01"
    srs = [a[dev].mean() / a[dev].std(ddof=1), b[dev].mean() / b[dev].std(ddof=1)]
    want = deflated_sharpe(a[dev], 2, float(np.var(srs, ddof=1)))
    assert t1.loc["a", "deflated_sharpe_prob"] == want and t1.loc["a", "n_dev"] == dev.sum()
