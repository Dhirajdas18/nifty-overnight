import pandas as pd
import pytest

from src.calendar import trading_days
from src.study_options import run, straddle_nights

D = pd.to_datetime(["2025-03-03", "2025-03-04"])
EXP = pd.Timestamp("2025-03-06")


def _opt(rows):
    cols = ["date", "expiry", "strike", "opt_type", "open", "close", "contracts"]
    return pd.DataFrame(rows, columns=cols)


def _setup(tmp_path, exit_open=(150.0, 150.0), exit_contracts=10):
    idx = pd.DataFrame({"date": D, "index": "Nifty 50", "open": 1.0, "high": 1.0, "low": 1.0,
                        "close": [22010.0, 22000.0]})
    rows = []
    for k, c, p in ((22000, 100.0, 90.0), (22050, 80.0, 120.0)):
        rows += [(D[0], EXP, k, "CE", 0, c, 10), (D[0], EXP, k, "PE", 0, p, 10)]
    rows += [(D[1], EXP, 22000, "CE", exit_open[0], 1, exit_contracts),
             (D[1], EXP, 22000, "PE", exit_open[1], 1, exit_contracts)]
    idx.to_parquet(tmp_path / "index_daily.parquet")
    o = _opt(rows)
    o.to_parquet(tmp_path / "opt_daily.parquet")
    return o, idx, trading_days(tmp_path)


def test_picks_atm_strike(tmp_path):
    o, idx, cal = _setup(tmp_path)
    n = straddle_nights(o, idx, cal)
    assert len(n) == 1 and n.strike[0] == 22000  # spot 22010: 22000 nearer than 22050


def test_short_straddle_sign(tmp_path):
    o, idx, cal = _setup(tmp_path)  # entry 190, exit 300 -> loses money
    n = straddle_nights(o, idx, cal).iloc[0]
    assert n.entry == 190 and n.exit == 300 and n.r_gross == -110 / 22010
    assert n.r_gross < 0


def test_net_cost_charged_per_leg_across_rate_change(tmp_path):
    # entry (sell) 2026-03-31 premium 200; exit (buy) 2026-04-01 premium 300; spot 22010.
    # sell leg, 2026-03-31: STT 0.001; stamp is buy-only -> 0; txn 0.0003503 + sebi 1e-6;
    #   gst 0.18 * 0.0003513 = 0.000063234 -> 0.001414534; + slippage 0.005 = 0.006414534
    #   x 200 = 1.2829068
    # buy leg, 2026-04-01: STT is sell-only -> 0; stamp 3e-5; same txn+sebi+gst
    #   -> 0.000444534; + slippage 0.005 = 0.005444534 x 300 = 1.6333602
    # (the 2026-04-01 STT hike to 0.0015 would apply only to a sell leg on that date)
    # gross -100; net = (-100 - 2.916267) / 22010 = -0.00467588673
    d = pd.to_datetime(["2026-03-31", "2026-04-01"])
    exp = pd.Timestamp("2026-04-07")
    idx = pd.DataFrame({"date": d, "index": "Nifty 50", "open": 1.0, "high": 1.0, "low": 1.0,
                        "close": [22010.0, 22000.0]})
    o = _opt([(d[0], exp, 22000, "CE", 0, 100.0, 10), (d[0], exp, 22000, "PE", 0, 100.0, 10),
              (d[1], exp, 22000, "CE", 150.0, 1, 10), (d[1], exp, 22000, "PE", 150.0, 1, 10)])
    idx.to_parquet(tmp_path / "index_daily.parquet")
    df = straddle_nights(o, idx, trading_days(tmp_path))
    n = df.iloc[0]
    assert n.entry == 200 and n.exit == 300
    assert n.r_net == pytest.approx(-0.00467588673, abs=1e-11)
    assert df.attrs == {"special": 0, "index_gap": 0, "out_of_band": 0, "stale": 0}


def test_drop_counts_stale_and_special(tmp_path):
    d = pd.to_datetime(["2025-03-03", "2025-03-04", "2025-03-08"])  # Mon, Tue, Sat (special)
    exp = pd.Timestamp("2025-03-13")
    idx = pd.DataFrame({"date": d, "index": "Nifty 50", "open": 1.0, "high": 1.0, "low": 1.0,
                        "close": 22000.0})
    o = _opt([(d[0], exp, 22000, "CE", 0, 100.0, 10), (d[0], exp, 22000, "PE", 0, 90.0, 10),
              (d[1], exp, 22000, "CE", 0.0, 1, 10), (d[1], exp, 22000, "PE", 5.0, 1, 10),
              (d[1], exp, 22000, "CE", 0, 100.0, 10), (d[1], exp, 22000, "PE", 0, 90.0, 10)])
    idx.to_parquet(tmp_path / "index_daily.parquet")
    df = straddle_nights(o, idx, trading_days(tmp_path))
    assert df.empty and df.attrs == {"special": 1, "index_gap": 0, "out_of_band": 0, "stale": 1}


def test_rejects_stale_exit_open(tmp_path):
    o, idx, cal = _setup(tmp_path, exit_open=(0.0, 2.0))
    assert straddle_nights(o, idx, cal).empty
    o, idx, cal = _setup(tmp_path, exit_contracts=0)
    assert straddle_nights(o, idx, cal).empty


def test_run_writes_report(tmp_path):
    _setup(tmp_path)
    txt = run(tmp_path, tmp_path / "out")
    assert "unhedged" in txt.lower() and (tmp_path / "out" / "options.csv").exists()


def test_out_of_band_exit_counted_apart_from_stale(tmp_path):
    # exit day stores only strikes 23000-23500 (market moved up): ATM 22000 is out of band
    idx = pd.DataFrame({"date": D, "index": "Nifty 50", "open": 1.0, "high": 1.0, "low": 1.0,
                        "close": [22000.0, 23300.0]})
    o = _opt([(D[0], EXP, 22000, "CE", 0, 100.0, 10), (D[0], EXP, 22000, "PE", 0, 90.0, 10),
              (D[1], EXP, 23000, "CE", 5.0, 1, 10), (D[1], EXP, 23500, "PE", 5.0, 1, 10)])
    idx.to_parquet(tmp_path / "index_daily.parquet")
    df = straddle_nights(o, idx, trading_days(tmp_path))
    assert df.empty and df.attrs == {"special": 0, "index_gap": 0, "out_of_band": 1, "stale": 0}


def test_holdout_split_by_exit_date(tmp_path):
    d = pd.to_datetime(["2024-12-31", "2025-01-01"])
    idx = pd.DataFrame({"date": d, "index": "Nifty 50", "open": 1.0, "high": 1.0, "low": 1.0,
                        "close": 22000.0})
    o = _opt([(d[0], EXP, 22000, "CE", 0, 100.0, 10), (d[0], EXP, 22000, "PE", 0, 90.0, 10),
              (d[1], EXP, 22000, "CE", 50.0, 1, 10), (d[1], EXP, 22000, "PE", 50.0, 1, 10)])
    idx.to_parquet(tmp_path / "index_daily.parquet")
    o.to_parquet(tmp_path / "opt_daily.parquet")
    md = run(tmp_path, tmp_path / "out")
    dev_hold = md.split("## Net, dev vs holdout")[1]
    assert "| dev | 0 |" in dev_hold and "| holdout | 1 |" in dev_hold
