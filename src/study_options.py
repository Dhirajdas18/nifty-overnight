from pathlib import Path

import numpy as np
import pandas as pd

from .calendar import trading_days
from .config import CLEAN, HOLDOUT_START, RESULTS, SLIPPAGE
from .costs import round_trip
from .evaluation import nw_mean_t
from .regimes import regime_label

COLS = ["date", "expiry", "strike", "entry", "exit", "r_gross", "r_net"]


def straddle_nights(opt, index_daily, calendar, slip_mult: float = 1.0) -> pd.DataFrame:
    """Short ATM straddle sold at close of date t, bought back at next session's open.

    Strike: nearest to Nifty 50 close among strikes with both CE and PE at t (no fallback
    to another strike if the ATM one is stale next day: the night is dropped).
    Costs, as a fraction of the entry premium: statutory round_trip(buy=exit date,
    sell=entry date, "opt") + 2 * SLIPPAGE["opt"] * slip_mult. Brokerage excluded."""
    spot = index_daily[index_daily["index"] == "Nifty 50"].set_index("date")["close"]
    cal = calendar[~calendar["special"] & calendar["next_date"].notna()]
    cal = cal[~cal["next_date"].map(calendar["special"]).fillna(True).astype(bool)]
    o = opt.merge(cal[["next_date"]], left_on="date", right_index=True)
    o = o[(o["expiry"] >= o["next_date"]) & (o["contracts"] > 0) & (o["close"] > 0)]
    o = o[o["expiry"] == o.groupby("date")["expiry"].transform("min")]
    leg = o.pivot_table(index=["date", "expiry", "strike"], columns="opt_type", values="close")
    leg = leg.reindex(columns=["CE", "PE"]).dropna().reset_index()
    leg["spot"] = leg["date"].map(spot)
    leg = leg.dropna(subset=["spot"])
    leg["d"] = (leg["strike"] - leg["spot"]).abs()
    atm = leg.sort_values(["date", "d", "strike"]).groupby("date").head(1).copy()
    atm["entry"] = atm["CE"] + atm["PE"]
    atm["next_date"] = atm["date"].map(cal["next_date"])
    ex = opt[(opt["contracts"] > 0) & (opt["open"] > 0)]
    ex = ex.pivot_table(index=["date", "expiry", "strike"], columns="opt_type", values="open")
    ex = ex.reindex(columns=["CE", "PE"]).dropna()
    ex = (ex["CE"] + ex["PE"]).rename("exit").reset_index().rename(columns={"date": "next_date"})
    n = atm.merge(ex, on=["next_date", "expiry", "strike"])
    n["r_gross"] = (n["entry"] - n["exit"]) / n["spot"]
    stat = [round_trip(b, s, "opt") for b, s in zip(n["next_date"], n["date"], strict=True)]
    cost = (np.array(stat) + 2 * SLIPPAGE["opt"] * slip_mult) * n["entry"]
    n["r_net"] = n["r_gross"] - cost / n["spot"]
    return n.sort_values("date")[COLS].reset_index(drop=True)


def _row(name, r) -> str:
    r = r.dropna()
    if len(r) < 3:
        return f"| {name} | {len(r)} | | | |"
    m, t = nw_mean_t(r)
    return f"| {name} | {len(r)} | {m * 1e4:.2f} | {t:.2f} | {(r > 0).mean():.1%} |"


def _table(groups, r) -> list[str]:
    out = ["| group | nights | mean bp | NW t | hit |", "|---|---|---|---|---|"]
    out += [_row(str(k), r[g]) for k, g in groups]
    return out + [""]


def run(clean=CLEAN, out=RESULTS) -> str:
    clean, out = Path(clean), Path(out)
    opt = pd.read_parquet(clean / "opt_daily.parquet")
    idx = pd.read_parquet(clean / "index_daily.parquet")
    cal = trading_days(clean)
    nights = straddle_nights(opt, idx, cal)
    out.mkdir(parents=True, exist_ok=True)
    nights.to_csv(out / "options.csv", index=False)
    s = nights.set_index("date")
    L = ["# Overnight short ATM straddle, NIFTY", "",
         "Unhedged, before brokerage. Sell at close (t), buy back at next session open. "
         "Return = P&L / Nifty close. Net = gross - (statutory round trip + 2 x 0.5% "
         "slippage) x entry premium. Special sessions excluded.", ""]
    for nm, col in (("gross", "r_gross"), ("net", "r_net")):
        L += [f"## All nights ({nm})", ""]
        L += _table([("all", s.index == s.index)], s[col])
    L += ["## Net, dev vs holdout", ""]
    dev = s.index < HOLDOUT_START
    L += _table([("dev", dev), ("holdout", ~dev)], s["r_net"])
    L += ["## Net, by year", ""]
    L += _table([(y, s.index.year == y) for y in sorted(set(s.index.year))], s["r_net"])
    reg = regime_label(s.index).to_numpy()
    L += ["## Net, by regime", ""]
    L += _table([(g, reg == g) for g in sorted(set(reg))], s["r_net"])
    L += ["## Net slippage sensitivity (x0, x1, x2)", ""]
    for k in (0, 1, 2):
        r = straddle_nights(opt, idx, cal, k).set_index("date")["r_net"]
        L += [f"- x{k}: mean {r.mean() * 1e4:.2f} bp, NW t {nw_mean_t(r)[1]:.2f}" if len(r) > 2
              else f"- x{k}: too few nights"]
    L += ["", "## 5 worst nights (net)", "", "| date | net bp |", "|---|---|"]
    L += [f"| {d.date()} | {v * 1e4:.1f} |" for d, v in s["r_net"].nsmallest(5).items()]
    text = "\n".join(L) + "\n"
    (out / "options.md").write_text(text)
    return text
