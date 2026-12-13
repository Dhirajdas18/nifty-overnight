from pathlib import Path

import numpy as np
import pandas as pd

from .calendar import nights, trading_days
from .config import CLEAN, HOLDOUT_START, RESULTS, SLIPPAGE
from .costs import rate_in_force
from .evaluation import nw_mean_t
from .regimes import regime_label

COLS = ["date", "next_date", "expiry", "strike", "entry", "exit", "r_gross", "r_net"]


def _leg(date, side: str) -> float:
    """Statutory cost of one option leg as a fraction of its own premium."""
    r = {c: rate_in_force(date, "opt", c, side) for c in ("stt", "stamp", "txn", "sebi", "gst")}
    ch = r["txn"] + r["sebi"]
    return r["stt"] + r["stamp"] + ch + r["gst"] * ch


def straddle_nights(opt, index_daily, calendar, slip_mult: float = 1.0) -> pd.DataFrame:
    """Short ATM straddle sold at close of date t, bought back at next session's open.

    Strike: nearest to Nifty 50 close among strikes with both CE and PE at t (no fallback
    to another strike if the ATM one is stale next day: the night is dropped).
    Costs per leg on its own premium: sell-leg statutory rate (entry date) x entry premium
    + buy-leg rate (exit date) x exit premium + SLIPPAGE["opt"] * slip_mult on each premium.
    Brokerage excluded. Returns are P&L / Nifty close. Dropped-night counts in .attrs:
    special / index_gap (calendar.nights rule), out_of_band (the ATM strike lies outside the
    strikes stored for that expiry on the exit day) and stale (inside the band, no usable exit)."""
    spot = index_daily[index_daily["index"] == "Nifty 50"].set_index("date")["close"]
    cal = nights(calendar)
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
    lost = atm[~atm.set_index(["next_date", "expiry", "strike"]).index.isin(
        n.set_index(["next_date", "expiry", "strike"]).index)]
    rng = opt.groupby(["date", "expiry"])["strike"].agg(["min", "max"])
    r = rng.reindex(pd.MultiIndex.from_arrays([lost["next_date"], lost["expiry"]]))
    oob = int(((lost["strike"].to_numpy() < r["min"].to_numpy())
               | (lost["strike"].to_numpy() > r["max"].to_numpy())).sum())
    n["r_gross"] = (n["entry"] - n["exit"]) / n["spot"]
    sell = np.array([_leg(d, "sell") for d in n["date"]])
    buy = np.array([_leg(d, "buy") for d in n["next_date"]])
    slip = SLIPPAGE["opt"] * slip_mult
    cost = (sell + slip) * n["entry"] + (buy + slip) * n["exit"]
    n["r_net"] = n["r_gross"] - cost / n["spot"]
    n = n.sort_values("date")[COLS].reset_index(drop=True)
    n.attrs = {**cal.attrs, "out_of_band": oob, "stale": len(lost) - oob}
    return n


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
    s = nights.set_index("next_date")  # dev/holdout, year, regime: by the exit (target) date
    a = nights.attrs
    dropped = (f"Dropped: {a['special']} nights next to a special session (weekend or "
               f"Muhurat), {a['index_gap']} into a session with no index row, "
               f"{a['out_of_band']} because the ATM strike was outside the strikes stored on the "
               f"exit day (+-10% band), {a['stale']} by the stale-exit filter (no ATM strike "
               "with both legs contracts>0 and open>0 next session).")
    L = ["# Overnight short ATM straddle, NIFTY", "",
         "Unhedged, before brokerage. Sell at close (t), buy back at next session open. "
         "Return = P&L / Nifty close. Net = gross minus per-leg costs: sell leg (entry date "
         "statutory rate + 0.5% slippage) x entry premium, buy leg (exit date statutory rate "
         "+ 0.5% slippage) x exit premium. Dev < 2025-01-01, holdout >= 2025-01-01 by exit date.",
         dropped, ""]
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
        r = straddle_nights(opt, idx, cal, k).set_index("next_date")["r_net"]
        L += [f"- x{k}: mean {r.mean() * 1e4:.2f} bp, NW t {nw_mean_t(r)[1]:.2f}" if len(r) > 2
              else f"- x{k}: too few nights"]
    L += ["", "## 5 worst nights (net)", "", "| exit date | net bp |", "|---|---|"]
    L += [f"| {d.date()} | {v * 1e4:.1f} |" for d, v in s["r_net"].nsmallest(5).items()]
    text = "\n".join(L) + "\n"
    (out / "options.md").write_text(text)
    return text
