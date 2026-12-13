import numpy as np
import pandas as pd

from src.evaluation import (
    annual_stats,
    deflated_sharpe,
    nw_mean_t,
    paired,
    pinball,
    sharpe_diff,
    split,
)


def test_annual_stats_calendar_time():
    idx = pd.bdate_range("2022-01-03", "2024-01-02")
    r = pd.Series(0.001, index=idx)
    s = annual_stats(r)
    years = (idx[-1] - idx[0]).days / 365.25
    assert abs(s["cagr"] - (1.001 ** len(idx)) ** (1 / years) + 1) < 1e-9
    assert abs(s["per_year"] - (len(idx) - 1) / years) < 1e-12
    assert s["maxdd"] == 0


def test_paired_detects_shift():
    rng = np.random.default_rng(0)
    a = pd.Series(rng.normal(0, 0.01, 500))
    p = paired(a + 0.001, a)
    assert abs(p["mean_diff"] - 0.001) < 1e-12 and p["t"] > 100 and p["n"] == 500


def test_pinball_known_value():
    assert np.isclose(pinball([1, 3], [2, 2], 0.9), (0.1 * 1 + 0.9 * 1) / 2)


def test_nw_and_sharpe_diff_and_dsr():
    rng = np.random.default_rng(1)
    a = pd.Series(rng.normal(0.001, 0.01, 1000))
    b = pd.Series(rng.normal(0.0, 0.01, 1000))
    m, t = nw_mean_t(a)
    assert abs(m - a.mean()) < 1e-15 and t > 1
    assert 0 <= deflated_sharpe(a, 10, 0.0001) <= 1
    assert sharpe_diff(a, b)["z"] > 0


def test_split():
    df = pd.DataFrame({"x": 1}, index=pd.to_datetime(["2024-12-31", "2025-01-01"]))
    s = split(df)
    assert len(s["dev"]) == 1 and len(s["holdout"]) == 1


def test_split_by_target_date():
    import pandas as pd

    from src.evaluation import split
    df = pd.DataFrame({"r": [1, 2, 3]}, index=pd.to_datetime(["2024-12-30", "2024-12-31",
                                                                "2025-01-02"]))
    tgt = pd.Series(pd.to_datetime(["2024-12-31", "2025-01-01", None]), index=df.index)
    s = split(df, tgt)
    assert s["dev"].r.tolist() == [1] and s["holdout"].r.tolist() == [2]  # NaT in neither


def test_deflated_sharpe_single_trial_is_psr_vs_zero():
    import numpy as np
    import pandas as pd
    from scipy import stats

    from src.evaluation import deflated_sharpe
    r = pd.Series([0.01, -0.005, 0.02, 0.0, 0.015, -0.01])
    sr = r.mean() / r.std(ddof=1)
    den = np.sqrt(1 - stats.skew(r) * sr + (stats.kurtosis(r, fisher=False) - 1) / 4 * sr**2)
    assert deflated_sharpe(r, 1, 0.0) == stats.norm.cdf(sr * np.sqrt(5) / den)
