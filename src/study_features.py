"""Feature-set experiments on NIFTY: each set vs base with ridge and logistic."""
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

from .config import CLEAN, FEATURE_SETS
from .evaluation import paired, split
from .features import build_dataset
from .features_extra import FEATURES, add_features
from .models import build_models
from .report_base import md_table
from .validation import walk_forward


def _ridge_logistic():
    m = build_models()
    return {k: m[k] for k in ("ridge", "logistic")}


def daily_losses(ds: pd.DataFrame) -> pd.DataFrame:
    with mock.patch("src.validation.build_models", _ridge_logistic):
        p = walk_forward(ds)
    pr = p["prob_logistic"].clip(1e-6, 1 - 1e-6)
    y = p["actual_direction"]
    return pd.DataFrame({
        "sq_ridge": (p["pred_ridge"] - p["actual_gap"]) ** 2,
        "ll_logistic": -(y * np.log(pr) + (1 - y) * np.log(1 - pr)),
    })


def run(clean=CLEAN, out=Path("results")) -> str:
    base_ds = build_dataset("NIFTY", clean)
    losses = {n: daily_losses(add_features(base_ds, c, clean)) for n, c in FEATURE_SETS.items()}
    lines = ["# Feature-set experiments (NIFTY)", "",
             "Each set adds columns to the base features. Loss = per-day squared error (ridge) or "
             "log loss (logistic), same walk-forward days. Diff = base minus set, so positive "
             "means the set helps; t = Newey-West on the per-day difference. "
             "Dev = before 2025-01-01, holdout from 2025-01-01.", ""]
    for part in ("dev", "holdout"):
        rows = []
        for name, cols in FEATURE_SETS.items():
            if name == "base":
                continue
            row = {"set": name, "known": "at_close"}
            if any(FEATURES[c][1] == "pre_open" for c in cols):
                row["known"] = "pre_open (forecasts the open; not tradable at the close)"
            for k in ("sq_ridge", "ll_logistic"):
                s = split(losses[name][[k]])[part][k]
                b = split(losses["base"][[k]])[part][k]
                r = paired(b, s)
                row.update({f"{k} diff": r["mean_diff"], f"{k} t": r["t"], "n": r["n"]})
            rows.append(row)
        lines += [f"## {part}", "", md_table(pd.DataFrame(rows)), ""]
    text = "\n".join(lines)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "features.md").write_text(text)
    return text
