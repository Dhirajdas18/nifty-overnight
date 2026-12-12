import pandas as pd

from src.calendar import trading_days
from src.config import SLIPPAGE
from src.costs import rate_in_force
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


def test_net_cost_charged_per_leg_on_own_premium(tmp_path):
    o, idx, cal = _setup(tmp_path)
    o.loc[(o.date == D[0]) & (o.strike == 22000), "close"] = [100.0, 100.0]  # entry 200
    df = straddle_nights(o, idx, cal)
    n = df.iloc[0]
    assert n.entry == 200 and n.exit == 300

    def leg(d, side):
        r = {c: rate_in_force(d, "opt", c, side) for c in ("stt", "stamp", "txn", "sebi", "gst")}
        ch = r["txn"] + r["sebi"]
        return r["stt"] + r["stamp"] + ch + r["gst"] * ch

    s = SLIPPAGE["opt"]
    cost = (leg(D[0], "sell") + s) * 200 + (leg(D[1], "buy") + s) * 300
    assert abs(n.r_net - (-100 - cost) / 22010) < 1e-12
    assert df.attrs == {"special": 0, "stale": 0}


def test_rejects_stale_exit_open(tmp_path):
    o, idx, cal = _setup(tmp_path, exit_open=(0.0, 2.0))
    assert straddle_nights(o, idx, cal).empty
    o, idx, cal = _setup(tmp_path, exit_contracts=0)
    assert straddle_nights(o, idx, cal).empty


def test_run_writes_report(tmp_path):
    _setup(tmp_path)
    txt = run(tmp_path, tmp_path / "out")
    assert "unhedged" in txt.lower() and (tmp_path / "out" / "options.csv").exists()
