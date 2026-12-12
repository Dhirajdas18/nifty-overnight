import argparse
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", category=FutureWarning)

from src import report_base
from src.config import CLEAN
from src.data import download_all
from src.diagnostics import run_diagnostics
from src.features import make_dataset
from src.reporting import plot_forecasts
from src.validation import latest_fit_forecast, score_predictions, walk_forward


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2010-01-01")
    parser.add_argument("--refit-every", type=int, default=20)
    parser.add_argument("--initial-fraction", type=float, default=0.60)
    args = parser.parse_args()

    outdir = Path("outputs")
    outdir.mkdir(exist_ok=True)
    datadir = Path("data")
    datadir.mkdir(exist_ok=True)

    raw = download_all(args.start)
    for name, frame in raw.items():
        frame.to_csv(datadir / f"{name.lower()}_ohlcv.csv")

    for name, other_name in [("NIFTY", "SENSEX"), ("SENSEX", "NIFTY")]:
        ds = make_dataset(name, raw[name], raw[other_name])
        ds.to_csv(datadir / f"{name.lower()}_model_dataset.csv")

        diag = run_diagnostics(ds)
        diag.to_csv(outdir / f"diagnostics_{name.lower()}.csv", index=False)

        pred = walk_forward(
            ds, initial_fraction=args.initial_fraction,
            refit_every=args.refit_every
        )
        pred.to_csv(outdir / f"walk_forward_{name.lower()}.csv")

        metrics = score_predictions(pred)
        metrics.to_csv(outdir / f"metrics_{name.lower()}.csv", index=False)

        latest = latest_fit_forecast(ds)
        latest.to_csv(outdir / f"latest_forecast_{name.lower()}.csv", index=False)

        plot_forecasts(pred, name, outdir)

        print(f"\n===== {name} =====")
        print("\nDiagnostics:")
        print(diag.to_string(index=False))
        print("\nWalk-forward metrics:")
        print(metrics.to_string(index=False))
        print("\nLatest forecast:")
        print(latest.to_string(index=False))
    if (CLEAN / "index_daily.parquet").exists():  # official-data report
        report_base.run(CLEAN, Path("results"))


if __name__ == "__main__":
    main()
