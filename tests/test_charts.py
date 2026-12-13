import numpy as np
import pandas as pd

from src import charts, plots


def _fake_results(res):
    days = pd.bdate_range("2023-01-02", "2026-06-30")
    rng = np.random.default_rng(0)
    r = lambda: rng.normal(0, 0.005, len(days))  # noqa: E731
    pd.concat([pd.DataFrame({"date": days, "gross": r(), "net": r(), "symbol": s})
               for s in ("NIFTY", "BANKNIFTY")]).to_csv(res / "futures_nights.csv", index=False)
    models = ["hist_mean", "ridge", "hist_gbr", "xgb_reg", "logistic", "hist_gbc", "xgb_clf"]
    pd.DataFrame([{"model": m, "OOS_R2_vs_zero": 0.01, "ROC_AUC": 0.55, "index": "NIFTY",
                   "part": p} for p in ("dev", "holdout") for m in models]
                 ).to_csv(res / "base.csv", index=False)
    sets = ["asia", "calendar", "fii", "us", "adr", "gift"]
    pd.DataFrame([{"part": p, "set": s, "sq_ridge t": 1.0} for p in ("dev", "holdout")
                  for s in sets]).to_csv(res / "features.csv", index=False)
    pd.DataFrame([{"part": p, "model": m, "pinball_q05_bp": 9.0, "pinball_q50_bp": 20.0,
                   "pinball_q95_bp": 6.0, "index": "NIFTY"} for p in ("dev", "holdout")
                  for m in ("har", "egarch", "hist")]).to_csv(res / "gapsize.csv", index=False)
    pd.DataFrame({"next_date": days, "r_gross": r(), "r_net": r()}).to_csv(
        res / "options.csv", index=False)
    pd.DataFrame({"date": days, "night": r(), "day": r()}).to_csv(
        res / "stocks_daily.csv", index=False)
    pd.DataFrame({"date": days[-20:], "diff_bp": r()[:20] * 1e4,
                  "regime": ["cas_10min"] * 5 + ["cas_20min"] * 15}).to_csv(
        res / "close.csv", index=False)


def test_every_finding_gets_a_png_and_a_gif(tmp_path, monkeypatch):
    res, img = tmp_path / "results", tmp_path / "img"
    res.mkdir()
    _fake_results(res)
    gifs = []
    monkeypatch.setattr(plots, "_save_gif", lambda fig, path: gifs.append(path.name))
    pngs = charts.run(out=res, img=img)
    names = {"futures", "models", "features", "gapsize", "options", "stocks", "close"}
    assert {p.stem for p in pngs} == names
    assert {g.removesuffix(".gif") for g in gifs} == names
