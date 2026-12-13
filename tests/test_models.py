import numpy as np
import pandas as pd

from src.features import build_dataset, make_dataset
from src.models import feature_columns


def _ohlc(idx, base):
    c = pd.Series(base, index=idx, dtype=float)
    return pd.DataFrame({"Open": c * 1.001, "High": c * 1.01, "Low": c * 0.99, "Close": c,
                         "Volume": np.nan})


def test_feature_columns_drops_other_levels():
    idx = pd.bdate_range("2024-01-01", periods=80)
    own, other = _ohlc(idx, np.linspace(100, 120, 80)), _ohlc(idx, np.linspace(50, 60, 80))
    d = make_dataset("X", own, other)
    f = feature_columns(d)
    assert f
    banned = {"Open", "High", "Low", "Close", "Volume", "target_gap", "target_direction"}
    assert not banned & set(f)
    assert not [c for c in f if c.startswith("OTHER_")]


def _write_clean(tmp_path, drop_yahoo_day):
    days = pd.bdate_range("2024-03-04", periods=8)
    rows = [(d, "Nifty 50", 100 + i, 101 + i, 99 + i, 100.5 + i) for i, d in enumerate(days)]
    # one Saturday special session
    rows.append((pd.Timestamp("2024-03-09"), "Nifty 50", 105, 106, 104, 105.5))
    pd.DataFrame(rows, columns=["date", "index", "open", "high", "low", "close"]).to_parquet(
        tmp_path / "index_daily.parquet")
    ydays = [d for d in days if d != drop_yahoo_day]
    y = [(d, "^BSESN", 200 + i, 201 + i, 199 + i, 200.5 + i) for i, d in enumerate(ydays)]
    pd.DataFrame(y, columns=["date", "ticker", "open", "high", "low", "close"]).to_parquet(
        tmp_path / "yahoo_daily.parquet")
    return days


def test_build_dataset_uses_calendar_next_row(tmp_path):
    days = _write_clean(tmp_path, drop_yahoo_day=pd.Timestamp("2024-03-06"))
    nifty = build_dataset("NIFTY", clean=tmp_path)
    assert pd.Timestamp("2024-03-09") not in nifty.index  # special session dropped
    t = days[0]
    assert np.isclose(nifty.loc[t, "target_gap"], np.log(101 / 100.5))
    assert "gap_days" not in feature_columns(nifty)  # lives in the `calendar` feature set only
    assert np.isnan(nifty.loc[days[4], "target_gap"])  # Fri -> Sat special: night dropped
    assert np.isnan(nifty.loc[days[5], "overnight_gap"])  # Mon gap spans the Saturday session
    assert nifty.loc[t, "target_date"] == days[1]
    sens = build_dataset("SENSEX", clean=tmp_path)
    assert list(sens.index) == list(nifty.index)
    assert np.isnan(sens.loc[days[1], "target_gap"])  # next day missing: NaN, not stretched
    assert np.isnan(sens.loc[days[2], "target_gap"])  # the missing day's own row
    assert np.isclose(sens.loc[days[0], "target_gap"], np.log(201 / 200.5))
