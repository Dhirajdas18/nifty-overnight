from pathlib import Path

import numpy as np
import pandas as pd

from .regimes import regime_label


def run(clean: Path, out: Path) -> str:
    """Official Nifty 50 close vs close of the 15:25 five-minute bar, in bp, by closing regime."""
    clean, out = Path(clean), Path(out)
    idx = pd.read_parquet(clean / "index_daily.parquet")
    idx = idx[idx["index"] == "Nifty 50"].set_index("date")["close"]
    b = pd.read_parquet(clean / "nifty_5m.parquet")
    b = b[b["ts"].dt.strftime("%H:%M") == "15:25"]
    bar = b.assign(date=b["ts"].dt.normalize()).set_index("date")["close"]
    d = pd.concat([idx.rename("official"), bar.rename("bar")], axis=1, join="inner").dropna()
    d["diff_bp"] = (d["bar"] / d["official"] - 1) * 1e4
    d["regime"] = regime_label(d.index).to_numpy()
    g = d.groupby("regime")["diff_bp"]
    tab = pd.DataFrame(
        {
            "n": g.size(),
            "mean_bp": g.mean(),
            "mean_abs_bp": g.apply(lambda x: x.abs().mean()),
            "p95_abs_bp": g.apply(lambda x: np.nanpercentile(x.abs(), 95)),
        }
    )
    md = (
        "# Closing print check\n\nOfficial Nifty 50 close vs close of the 15:25 five-minute bar "
        "(bar close / official close - 1, bp).\n\n" + tab.round(3).to_string() + "\n"
    )
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "close.csv")
    (out / "close.md").write_text(md)
    return md
