"""Base model report on the official data: NIFTY, BANKNIFTY, SENSEX, dev vs holdout."""
from pathlib import Path

import pandas as pd

from .calendar import index_gaps, trading_days
from .config import CLEAN
from .diagnostics import run_diagnostics
from .evaluation import split
from .features import build_dataset
from .validation import latest_fit_forecast, score_predictions, walk_forward


def md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    f = lambda v: f"{v:.4g}" if isinstance(v, float) else str(v)  # noqa: E731
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    rows += ["| " + " | ".join(f(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(rows)


def run(clean=CLEAN, out=Path("results")) -> str:
    lines = ["# Base model report (official data)", "",
             "Target: log(open t+1 / close t) on the official calendar, special sessions dropped. "
             "Dev = before 2025-01-01, holdout = from 2025-01-01. "
             "Split by the date the gap happens (target date). "
             "Models fitted only on past rows. Forecast metrics only: the trading question "
             "(costs, calendar-time Sharpe) is answered in futures.md.", ""]
    gaps = index_gaps(trading_days(clean))
    print(f"data gaps: {len(gaps)} sessions in fut/cm data with no index row")
    lines += ["## Data gaps", "",
              f"{len(gaps)} sessions present in fut_daily/cm_daily but missing from index_daily "
              "(nights into them are dropped by every study)" + (":" if len(gaps) else "."), ""]
    lines += [f"- {d.date()}" for d in gaps] + ([""] if len(gaps) else [])
    table = []
    for name in ["NIFTY", "BANKNIFTY", "SENSEX"]:
        ds = build_dataset(name, clean)
        pred = walk_forward(ds)
        lines += [f"## {name}", ""]
        for part, p in split(pred, ds["target_date"]).items():
            sc = score_predictions(p)
            if len(sc):  # the trading row lives in futures.md (dated costs, calendar time)
                sc = sc[sc["model"] != "logistic_signal_strategy"].dropna(axis=1, how="all")
            lines += [f"### {part} ({len(p)} days)", "", "Metrics", "", md_table(sc), ""]
            table.append(sc.assign(index=name, part=part))
        known = ds.dropna(subset=["target_gap"])
        for part, d in split(known, known["target_date"]).items():
            lines += [f"Diagnostics, {part}", "", md_table(run_diagnostics(d)), ""]
        lines += ["Latest forecast", "", md_table(latest_fit_forecast(ds)), ""]
    text = "\n".join(lines)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "base.md").write_text(text)
    if table:
        pd.concat(table).to_csv(Path(out) / "base.csv", index=False)
    return text
