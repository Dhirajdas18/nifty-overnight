"""Overnight drift via index futures: buy the close, sell the next open, after dated costs."""
from pathlib import Path

import numpy as np
import pandas as pd

from .calendar import trading_days
from .config import CLEAN, LONG_P, RESULTS, SHORT_P, SLIPPAGE
from .costs import round_trip, schedule
from .evaluation import annual_stats, deflated_sharpe, nw_mean_t, paired, sharpe_diff, split
from .features import build_dataset
from .gapsize import md_table as _md
from .regimes import UDIFF_START, regime_label
from .validation import walk_forward

SYMBOLS = ("NIFTY", "BANKNIFTY")


def night_returns(fut: pd.DataFrame, calendar: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Per session t (special sessions skipped): nearest contract with expiry > t that trades
    on t and on the next session with exit open > 0. Return = exit open / entry - 1."""
    f = fut[fut.symbol == symbol]
    dates = calendar.index[~calendar["special"].to_numpy()]
    nxt = pd.Series(dates, index=dates).shift(-1)
    by_date = {d: g.set_index("expiry") for d, g in f.groupby("date")}
    rows = []
    for t, n in nxt.dropna().items():
        a, b = by_date.get(t), by_date.get(n)
        if a is None or b is None:
            continue
        ok = [e for e in sorted(a.index.intersection(b.index))
              if e > t and b.at[e, "open"] > 0 and a.at[e, "close"] > 0]
        if not ok:
            continue
        e = ok[0]
        c, last, o = a.at[e, "close"], a.at[e, "last"], b.at[e, "open"]
        rows.append({"date": t, "expiry": e, "entry_close": c, "entry_last": last,
                     "exit_open": o, "r_close": o / c - 1,
                     "r_last": o / last - 1 if last > 0 else np.nan, "next_date": n})
    return pd.DataFrame(rows, columns=["date", "expiry", "entry_close", "entry_last",
                                       "exit_open", "r_close", "r_last", "next_date"])


def trade_cost(night: pd.DataFrame, direction=1) -> pd.Series:
    """Statutory round trip at each leg's own date's rates + slippage both sides, per night."""
    starts = schedule().start.to_numpy()
    seg = lambda d: int(np.searchsorted(starts, np.datetime64(d), side="right"))  # noqa: E731
    cache, out = {}, []
    for t, n in zip(night["date"], night["next_date"], strict=True):
        key = (seg(t), seg(n))
        if key not in cache:
            b, s = (t, n) if direction > 0 else (n, t)
            cache[key] = round_trip(b, s, "fut")
        out.append(cache[key] + 2 * SLIPPAGE["fut"])
    return pd.Series(out, index=night["date"])


def _stats(r: pd.Series, label: str) -> dict:
    r = r.dropna()
    row = {"variant": label, "n": len(r)}
    if len(r) < 30:
        return row
    m, t = nw_mean_t(r)
    a = annual_stats(r)
    row.update({"bp_per_night": m * 1e4, "NW_t": t, "cagr": a["cagr"], "sharpe": a["sharpe"],
                "maxdd": a["maxdd"]})
    return row


def _table(variants: dict[str, pd.Series], parts=True) -> pd.DataFrame:
    rows = []
    for name, r in variants.items():
        rows.append({"part": "all", **_stats(r, name)})
        if parts:
            for p, d in split(r.to_frame("r")).items():
                rows.append({"part": p, **_stats(d["r"], name)})
    return pd.DataFrame(rows).set_index(["part", "variant"])


def _symbol(sym, fut, cal, clean, md, csvs):
    nr = night_returns(fut, cal, sym).set_index("date", drop=False)
    cost = trade_cost(nr)
    cost_s = trade_cost(nr, -1)
    nr = nr.drop(columns=["date"])
    nr.index.name = "date"
    tn = nr["next_date"]

    def by_target(s):  # dev/holdout split must use the date the return happens
        return s.set_axis(pd.DatetimeIndex(tn.reindex(s.index)))
    long_c, long_l = nr.r_close, nr.r_last
    v = {"long gross (entry close)": long_c, "long net (entry close)": long_c - cost,
         "long gross (entry last, >=UDIFF)": long_l[long_l.index >= UDIFF_START],
         "long net (entry last, >=UDIFF)": (long_l - cost)[long_l.index >= UDIFF_START]}
    ds = build_dataset(sym, clean)
    gap = np.expm1(ds["target_gap"]).reindex(nr.index)
    sig_note = ""
    try:
        wf = walk_forward(ds)
        p = wf["prob_logistic"].reindex(nr.index)
        s = pd.Series(np.where(p >= LONG_P, 1, np.where(p <= SHORT_P, -1, 0)), index=nr.index)
        s[p.isna()] = np.nan
        c = np.where(s > 0, cost, np.where(s < 0, cost_s, 0))
        sig_net = (s * nr.r_close - c).where(s.notna())
        v["signal-timed net (P>=0.55 long / <=0.45 short)"] = sig_net
    except ValueError as e:
        s, sig_net, sig_note = None, None, f"Signal variant skipped: {e}"
    tbl = _table({k: by_target(x) for k, x in v.items()})
    md += [f"## {sym}", "", f"Nights: {len(nr)}, {nr.index[0].date()} to {nr.index[-1].date()}. "
           f"Costs: dated statutory + {SLIPPAGE['fut']*1e4:.0f} bp slippage per side.", "",
           _md(tbl), ""]
    csvs.append(tbl.reset_index().assign(symbol=sym))
    # index gap vs futures night, same days, gross
    both = by_target(pd.concat([gap.rename("gap"), long_c.rename("fut")], axis=1).dropna())
    pr = {p: paired(d["fut"], d["gap"]) for p, d in split(both).items() if len(d)}
    md += ["Futures night return minus index gap, same days, gross (bp/night, paired NW t):", "",
           _md(pd.DataFrame({p: {"mean_diff_bp": x["mean_diff"] * 1e4, "NW_t": x["t"], "n": x["n"]}
                             for p, x in pr.items()}).T.rename_axis("part")), ""]
    # signal vs always long
    n_trials = len(v)
    if sig_net is not None:
        pair = by_target(
            pd.concat([sig_net.rename("sig"), (long_c - cost).rename("long")], axis=1).dropna())
        sv = {p: {**{k: x for k, x in paired(d.sig, d.long).items()},
                  "JKM_z": sharpe_diff(d.sig, d.long)["z"]} for p, d in split(pair).items()
              if len(d) > 30}
        srs = [x.dropna().mean() / x.dropna().std(ddof=1)
               for x in v.values() if len(x.dropna()) > 30]
        sr_var = float(np.var(srs, ddof=1)) if len(srs) > 1 else 1e-6
        dsr = deflated_sharpe(sig_net.dropna(), n_trials, max(sr_var, 1e-12))
        md += ["Signal-timed minus always-long (net), paired:", "",
               _md(pd.DataFrame(sv).T.rename_axis("part")), "",
               f"Deflated Sharpe probability of signal-timed (n_trials={n_trials}): {dsr:.3f}", ""]
    elif sig_note:
        md += [sig_note, ""]
    # by year, by regime (long net, entry close)
    net = (long_c - cost).dropna()
    yr = pd.DataFrame({y: {"n": len(x), "bp_per_night": x.mean() * 1e4,
                           "NW_t": nw_mean_t(x)[1] if len(x) > 30 else np.nan}
                       for y, x in net.groupby(net.index.year)}).T.rename_axis("year")
    md += ["Long net by year:", "", _md(yr), ""]
    reg = regime_label(net.index).values
    rg = net.groupby(reg).agg(n="size", bp_per_night=lambda x: x.mean() * 1e4)
    rg.index.name = "regime"
    md += ["Long net by regime:", "", _md(rg), ""]


def run(clean=CLEAN, out=RESULTS) -> str:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fut = pd.read_parquet(f"{clean}/fut_daily.parquet")
    cal = trading_days(clean)
    md = ["# Overnight drift via index futures", "",
          "Buy nearest contract (expiry strictly after t) at close t, sell at next session open.",
          "Futures close = settlement (last-half-hour VWAP); `last` exists from 2024-07-08.",
          f"Dev < 2025-01-01, holdout >= 2025-01-01. Signal thresholds {LONG_P}/{SHORT_P} fixed.",
          ""]
    csvs = []
    for sym in SYMBOLS:
        if (fut.symbol == sym).any():
            _symbol(sym, fut, cal, clean, md, csvs)
    pd.concat(csvs).to_csv(out / "futures.csv", index=False)
    text = "\n".join(md)
    (out / "futures.md").write_text(text)
    return text
