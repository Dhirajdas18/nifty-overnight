"""README charts, one per finding, drawn only from the committed results/*.csv files.

python -m src.cli report charts (also runs after the studies in `report all`).
Writes docs/img/<name>.png and an animated .gif of each (plots.save)."""

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import plots
from .config import HOLDOUT_START

IMG = Path("docs/img")
SYM = {"NIFTY": plots.SERIES[0], "BANKNIFTY": plots.SERIES[1]}
PART = {"dev": plots.SERIES[0], "holdout": plots.SERIES[1]}
PART_LABEL = {"dev": "before 2025", "holdout": "2025 onward (holdout)"}


def _holdout_line(ax) -> None:
    ax.axvline(pd.Timestamp(HOLDOUT_START), color=plots.MUTED, lw=1, ls="--")
    ax.text(pd.Timestamp(HOLDOUT_START), 1.0, " holdout", transform=ax.get_xaxis_transform(),
            va="top", ha="left", fontsize=9, color=plots.TEXT_2)


def _years(ax) -> None:
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def futures(res: Path, img: Path) -> None:
    n = pd.read_csv(res / "futures_nights.csv", parse_dates=["date"]).sort_values("date")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.axhline(0, color=plots.TEXT_2, lw=0.8)
    for sym, g in n.groupby("symbol"):
        c = SYM.get(sym, plots.SERIES[2])
        name = "Nifty" if sym == "NIFTY" else "Bank Nifty"
        for col, ls, lab in (("gross", (0, (4, 3)), "before costs"), ("net", "-", "after costs")):
            y = g[col].cumsum() * 100
            ax.plot(g["date"], y, color=c, ls=ls, lw=2 if col == "net" else 1.4)
            plots.label_line_end(ax, g["date"].iloc[-1], y.iloc[-1], f"{name} {lab}", c)
    _holdout_line(ax)
    _years(ax)
    ax.set_title("Buying index futures at the close, selling at the next open")
    ax.set_ylabel("Cumulative return (% of price, summed)")
    plots.save(fig, img, "futures")


def models(res: Path, img: Path) -> None:
    b = pd.read_csv(res / "base.csv")
    b = b[b["index"] == "NIFTY"]
    reg = ["hist_mean", "ridge", "hist_gbr", "xgb_reg"]
    clf = ["logistic", "hist_gbc", "xgb_clf"]
    names = {"hist_mean": "Past average", "ridge": "Ridge", "hist_gbr": "Gradient boosting",
             "xgb_reg": "XGBoost", "logistic": "Logistic", "hist_gbc": "Gradient boosting",
             "xgb_clf": "XGBoost"}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6))
    w = 0.38
    for i, part in enumerate(("dev", "holdout")):
        p = b[b["part"] == part].set_index("model")
        x = np.arange(len(reg)) + (i - 0.5) * w
        a1.bar(x, p.loc[reg, "OOS_R2_vs_zero"] * 100, w, color=PART[part], label=PART_LABEL[part])
        x = np.arange(len(clf)) + (i - 0.5) * w
        a2.bar(x, p.loc[clf, "ROC_AUC"] - 0.5, w, color=PART[part], label=PART_LABEL[part])
    a1.axhline(0, color=plots.TEXT_2, lw=0.8)
    a1.set_xticks(range(len(reg)), [names[m] for m in reg])
    a1.set_title("Size of the gap: share explained")
    a1.set_ylabel("Out-of-sample R² (%)")
    a2.axhline(0, color=plots.TEXT_2, lw=0.8)
    a2.set_xticks(range(len(clf)), [names[m] for m in clf])
    a2.set_title("Up or down: better than a coin flip?")
    a2.set_ylabel("AUC above 0.5 (coin flip = 0)")
    a2.legend(loc="upper right")
    fig.tight_layout()
    plots.save(fig, img, "models")


def features(res: Path, img: Path) -> None:
    f = pd.read_csv(res / "features.csv")
    names = {"asia": "Asian markets", "calendar": "Calendar", "fii": "FII positions",
             "us": "US markets*", "adr": "Indian ADRs*", "gift": "GIFT Nifty*"}
    order = list(names)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    h = 0.38
    for i, part in enumerate(("dev", "holdout")):
        p = f[f["part"] == part].set_index("set").reindex(order)
        y = np.arange(len(order)) + (i - 0.5) * h
        ax.barh(y, p["sq_ridge t"], h, color=PART[part], label=PART_LABEL[part])
    for v in (-2, 2):
        ax.axvline(v, color=plots.MUTED, lw=1, ls="--")
    ax.axvline(0, color=plots.TEXT_2, lw=0.8)
    ax.set_yticks(range(len(order)), [names[s] for s in order])
    ax.invert_yaxis()
    ax.set_title("Which extra data improves the forecast of the next open")
    ax.set_xlabel("Gain over the base model (t-statistic; beyond ±2 = unlikely to be noise)")
    ax.legend(loc="lower right")
    ax.text(0.99, 0.02, "* known only overnight, after the Indian close",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=9, color=plots.TEXT_2)
    plots.save(fig, img, "features")


def gapsize(res: Path, img: Path) -> None:
    g = pd.read_csv(res / "gapsize.csv")
    g = g[g["index"] == "NIFTY"]
    mods = {"har": ("HAR", plots.SERIES[0]), "egarch": ("EGARCH", plots.SERIES[2]),
            "hist": ("Past quantiles", plots.TEXT_2)}
    qs = [("pinball_q05_bp", "5% quantile\n(big falls)"), ("pinball_q50_bp", "median"),
          ("pinball_q95_bp", "95% quantile\n(big rises)")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    w = 0.26
    for ax, part in zip(axes, ("dev", "holdout"), strict=True):
        p = g[g["part"] == part].set_index("model")
        for i, (m, (lab, c)) in enumerate(mods.items()):
            x = np.arange(len(qs)) + (i - 1) * w
            ax.bar(x, [p.at[m, q] for q, _ in qs], w, color=c, label=lab)
        ax.set_xticks(range(len(qs)), [q for _, q in qs])
        ax.set_title(f"Nifty, {PART_LABEL[part]}")
    axes[0].set_ylabel("Forecast error (pinball loss, bp; lower is better)")
    axes[1].legend(loc="upper right")
    fig.tight_layout()
    plots.save(fig, img, "gapsize")


def options(res: Path, img: Path) -> None:
    o = pd.read_csv(res / "options.csv", parse_dates=["next_date"]).sort_values("next_date")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.axhline(0, color=plots.TEXT_2, lw=0.8)
    for col, c, ls, lab in (("r_gross", plots.MUTED, (0, (4, 3)), "before costs"),
                            ("r_net", plots.SERIES[0], "-", "after costs")):
        y = o[col].cumsum() * 100
        ax.plot(o["next_date"], y, color=c, ls=ls)
        plots.label_line_end(ax, o["next_date"].iloc[-1], y.iloc[-1], lab, c)
    _holdout_line(ax)
    _years(ax)
    ax.set_title("Selling the Nifty at-the-money straddle at the close, buying back at the open")
    ax.set_ylabel("Cumulative P&L (% of Nifty, summed)")
    plots.save(fig, img, "options")


def stocks(res: Path, img: Path) -> None:
    d = pd.read_csv(res / "stocks_daily.csv", parse_dates=["date"]).sort_values("date")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.axhline(0, color=plots.TEXT_2, lw=0.8)
    for col, c, lab in (("night", plots.SERIES[0], "night (close to open)"),
                        ("day", plots.SERIES[1], "day (open to close)")):
        y = d[col].cumsum() * 100
        ax.plot(d["date"], y, color=c)
        plots.label_line_end(ax, d["date"].iloc[-1], y.iloc[-1], lab, c)
    _holdout_line(ax)
    _years(ax)
    ax.set_title("50 most traded stocks: average return at night and during the day")
    ax.set_ylabel("Cumulative return (%, summed, before costs)")
    plots.save(fig, img, "stocks")


def close(res: Path, img: Path) -> None:
    c = pd.read_csv(res / "close.csv", parse_dates=["date"]).sort_values("date")
    regimes = {"cas_10min": ("10-minute auction", plots.SERIES[1]),
               "cas_20min": ("20-minute auction", plots.SERIES[0])}
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.axhline(0, color=plots.TEXT_2, lw=0.8)
    for r, (lab, col) in regimes.items():
        g = c[c["regime"] == r]
        if len(g):
            ax.scatter(g["date"], g["diff_bp"], s=26, color=col, label=lab)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.set_title("15:25 five-minute bar close against the official Nifty close")
    ax.set_ylabel("Bar close minus official close (bp)")
    ax.legend(loc="lower right")
    plots.save(fig, img, "close")


CHARTS = [futures, models, features, gapsize, options, stocks, close]


def run(out=Path("results"), img=IMG) -> list[Path]:
    """Draw every chart whose CSV exists (charts read results only, never the data)."""
    plots.style()
    res, img = Path(out), Path(img)
    for chart in CHARTS:
        try:
            chart(res, img)
        except (FileNotFoundError, KeyError, ValueError, IndexError) as e:  # thin or missing CSV
            plt.close("all")
            print(f"chart {chart.__name__} skipped: {e!r}")
    return sorted(img.glob("*.png"))
