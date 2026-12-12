import numpy as np
import pandas as pd

from src.gapsize import walk_forward_quantiles


def _ds(g):
    return pd.DataFrame({"overnight_gap": g}, index=pd.bdate_range("2012-01-02", periods=len(g)))


def test_har_quantiles_only_use_past():
    rng = np.random.default_rng(1)
    g = rng.normal(0, 0.005, 700)
    a = walk_forward_quantiles(_ds(g), refit_every=20)
    k = 500
    g2 = g.copy()
    g2[k:] += rng.normal(0, 0.05, len(g) - k)
    b = walk_forward_quantiles(_ds(g2), refit_every=20)
    cols = [c for c in a.columns if c.startswith(("har", "hist"))]
    early = a.index[a.index < _ds(g).index[k - 1]]
    assert len(early) > 10
    pd.testing.assert_frame_equal(a.loc[early, cols], b.loc[early, cols])


def test_coverage_on_iid_normal():
    rng = np.random.default_rng(2)
    fc = walk_forward_quantiles(_ds(rng.normal(0, 0.005, 3000)))
    for m in ("har", "hist"):
        d = fc.dropna(subset=[f"{m}_q05"])
        cov = ((d.actual >= d[f"{m}_q05"]) & (d.actual <= d[f"{m}_q95"])).mean()
        assert abs(cov - 0.90) < 0.03, (m, cov)


def test_run_writes_report(tmp_path):
    from src.gapsize import run
    from tests.test_study_futures import write_clean
    md = run(write_clean(tmp_path), tmp_path / "res")
    assert "band_coverage" in md and (tmp_path / "res" / "gapsize.csv").exists()
