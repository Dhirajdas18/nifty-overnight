import numpy as np
import pandas as pd

from src.study_stocks import _returns, monthly_universe, run


def _cm(days, syms, turn=None):
    rows = []
    for d in days:
        for i, s in enumerate(syms):
            t = (turn or {}).get((s, d.month), 100 + i)
            rows.append((d, s, 100, 101, 99, 100.5, 100, t))
    return pd.DataFrame(
        rows, columns=["date", "symbol", "open", "high", "low", "close", "prev_close", "turnover"]
    )


def test_universe_uses_prior_month_only():
    days = pd.bdate_range("2023-01-02", "2024-03-29")
    syms = [f"S{i:02d}" for i in range(60)]
    # in Feb 2024, S00 becomes the top name; March universe must reflect Feb, Feb universe must not
    cm = _cm(days, syms, {("S00", 2): 10_000})
    cm = cm[~((cm.symbol == "S00") & (cm.date.dt.month == 3) & (cm.date.dt.year == 2024))]
    u = monthly_universe(cm)

    def in_month(m):
        return set(u[u.month == pd.Timestamp(m)].symbol)

    assert len(in_month("2024-03-01")) == 50 and "S00" in in_month("2024-03-01")
    assert "S00" not in in_month("2024-02-01")  # Jan turnover low


def test_overnight_uses_prev_close():
    cm = pd.DataFrame(
        {
            "date": [pd.Timestamp("2024-01-02")],
            "symbol": ["A"],
            "open": [102.0],
            "high": [0],
            "low": [0],
            "close": [101.0],
            "prev_close": [100.0],
            "turnover": [1.0],
        }
    )
    r = _returns(cm)
    assert np.isclose(r.night[0], 0.02) and np.isclose(r.day[0], 101 / 102 - 1)


def test_run_writes_report(tmp_path):
    days = pd.bdate_range("2022-01-03", "2026-06-30")
    syms = [f"S{i:02d}" for i in range(60)]
    rng = np.random.default_rng(0)
    cm = _cm(days, syms)
    cm["open"] = 100 * (1 + rng.normal(0, 0.005, len(cm)))
    cm.to_parquet(tmp_path / "cm_daily.parquet")
    md = run(tmp_path, tmp_path / "res")
    assert "dev" in md and "holdout" in md and (tmp_path / "res" / "stocks.md").exists()
