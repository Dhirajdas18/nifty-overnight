from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def plot_forecasts(pred: pd.DataFrame, index_name: str, outdir: Path):
    cols = [c for c in pred.columns if c.startswith("pred_")]
    if not cols:
        return
    ax = pred[["actual_gap"] + cols].tail(250).mul(10000).plot(
        figsize=(14, 6), alpha=0.8
    )
    ax.set_title(f"{index_name}: Actual and forecast overnight gaps (bps)")
    ax.set_ylabel("Basis points")
    ax.set_xlabel("Forecast origin")
    plt.tight_layout()
    plt.savefig(outdir / f"forecast_comparison_{index_name.lower()}.png", dpi=150)
    plt.close()
