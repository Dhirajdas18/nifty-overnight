"""Base model report on the official data: NIFTY, BANKNIFTY, SENSEX, dev vs holdout."""
from pathlib import Path

import pandas as pd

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
             "Models fitted only on past rows.", ""]
    for name in ["NIFTY", "BANKNIFTY", "SENSEX"]:
        ds = build_dataset(name, clean)
        pred = walk_forward(ds)
        lines += [f"## {name}", ""]
        for part, p in split(pred).items():
            lines += [f"### {part} ({len(p)} days)", "", "Metrics", "",
                      md_table(score_predictions(p)), ""]
        for part, d in split(ds.dropna(subset=["target_gap"])).items():
            lines += [f"Diagnostics, {part}", "", md_table(run_diagnostics(d)), ""]
        lines += ["Latest forecast", "", md_table(latest_fit_forecast(ds)), ""]
    text = "\n".join(lines)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "base.md").write_text(text)
    return text
