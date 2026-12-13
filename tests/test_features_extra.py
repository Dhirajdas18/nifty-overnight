import numpy as np
import pandas as pd

from src.config import FEATURE_SETS
from src.features_extra import FEATURES, add_features, asia, calendar, fii

DAYS = pd.bdate_range("2024-03-01", periods=520)


def _write(tmp_path):
    rng = np.random.default_rng(1)
    n = len(DAYS)

    def px(seed_scale=0.01):
        c = 100 * np.exp(np.cumsum(rng.normal(0, seed_scale, n)))
        return c, c * (1 + rng.normal(0, 0.002, n))

    idx = []
    for name in ("Nifty 50", "Nifty Bank"):
        c, o = px()
        idx.append(pd.DataFrame({"date": DAYS, "index": name, "open": o,
                                 "high": np.maximum(o, c) * 1.002,
                                 "low": np.minimum(o, c) * 0.998, "close": c}))
    pd.concat(idx).to_parquet(tmp_path / "index_daily.parquet")
    y = []
    for t in ["^BSESN", "^N225", "^HSI", "^KS11", "^GSPC", "INFY", "HDB", "IBN", "WIT", "RDY"]:
        c, o = px()
        y.append(pd.DataFrame({"date": DAYS, "ticker": t, "open": o, "high": np.maximum(o, c),
                               "low": np.minimum(o, c), "close": c}))
    y = pd.concat(y)
    y.to_parquet(tmp_path / "yahoo_daily.parquet")
    pd.DataFrame({"date": DAYS, "client_type": "FII", "fut_idx_long": np.arange(n) + 100.0,
                  "fut_idx_short": 100.0}).to_parquet(tmp_path / "participant.parquet")
    exp = pd.Timestamp("2024-03-28")
    pd.DataFrame({"date": DAYS, "symbol": "NIFTY", "expiry": exp}).to_parquet(
        tmp_path / "fut_daily.parquet")
    g = pd.concat([pd.DataFrame({"date": DAYS, "session": s, "expiry": exp,
                                 "close": 100.0 + s * (np.arange(len(DAYS)) % 3)}) for s in (1, 2)])
    g.to_parquet(tmp_path / "gift_daily.parquet")
    return y


def test_close_print_features_known_by_close(tmp_path):
    y = _write(tmp_path)
    t = DAYS[300]
    f = asia(tmp_path, DAYS)
    n225 = y[y["ticker"] == "^N225"].set_index("date")["close"]
    assert np.isclose(f.loc[t, "n225_ret"], np.log(n225[t] / n225[DAYS[299]]))
    # changing a later Asian close must not move the feature at t
    y2 = y.copy()
    y2.loc[(y2["ticker"] == "^N225") & (y2["date"] > t), "close"] *= 2
    y2.to_parquet(tmp_path / "yahoo_daily.parquet")
    assert np.isclose(asia(tmp_path, DAYS).loc[t, "n225_ret"], f.loc[t, "n225_ret"])
    # fii at t uses the participant file of t-1: long share at 299 = 399/(399+100)
    p = fii(tmp_path, DAYS)
    assert np.isclose(p.loc[t, "fii_long_share"], (299 + 100) / (299 + 100 + 100))
    assert np.isnan(p.iloc[0]["fii_long_share"])


def test_pre_open_tagging():
    assert {k: v[1] for k, v in FEATURES.items()} == {
        "asia": "close_print", "calendar": "close_print", "fii": "close_print",
        "us": "pre_open", "adr": "pre_open", "gift": "pre_open"}


def test_feature_sets_reference_registry():
    assert FEATURE_SETS["base"] == []
    assert all(c in FEATURES for cols in FEATURE_SETS.values() for c in cols)
    assert set(FEATURES) == {c for cols in FEATURE_SETS.values() for c in cols}


def test_calendar_flags(tmp_path):
    _write(tmp_path)
    dates = pd.DatetimeIndex(["2024-03-26", "2024-03-27", "2024-03-28", "2024-03-29", "2024-04-02"])
    f = calendar(tmp_path, dates)
    assert list(f["expiry_today"]) == [0, 0, 1, 0, 0]
    assert list(f["expiry_next"]) == [0, 1, 0, 0, 0]
    assert list(f["pre_holiday"]) == [0, 0, 0, 1, 0]  # Fri 29 -> Tue 2 skips a Monday
    assert f.loc["2024-03-29", "next_weekday"] == 1


def test_study_features_smoke(tmp_path):
    from src.report_base import run as base_run
    from src.study_features import run

    _write(tmp_path)
    txt = run(tmp_path, tmp_path / "res")
    assert "not tradable at the close" in txt and "## holdout" in txt
    assert (tmp_path / "res" / "features.md").exists()
    assert "## SENSEX" in base_run(tmp_path, tmp_path / "res")
    assert add_features(pd.DataFrame(index=DAYS), ["asia"], tmp_path).shape[1] == 3


def test_walk_forward_models_and_egarch_off(tmp_path):
    from src.features import build_dataset
    from src.study_features import _ridge_logistic
    from src.validation import walk_forward

    _write(tmp_path)
    p = walk_forward(build_dataset("NIFTY", tmp_path), models=_ridge_logistic(), egarch=False)
    assert {"pred_ridge", "prob_logistic"} <= set(p.columns)
    assert not any(c.startswith("egarch") or c.startswith("pred_hist_gbr") for c in p.columns)
