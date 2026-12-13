"""Overnight drift via index futures: buy the close, sell the next open, after dated costs."""
from pathlib import Path

import numpy as np
import pandas as pd

from .calendar import nights, trading_days
from .config import CLEAN, LONG_P, RESULTS, SHORT_P, SLIPPAGE
from .costs import round_trip, schedule
from .evaluation import annual_stats, deflated_sharpe, nw_mean_t, paired, sharpe_diff, split
from .features import build_dataset
from .gapsize import md_table as _md
from .regimes import UDIFF_START, regime_label
from .validation import walk_forward

SYMBOLS = ("NIFTY", "BANKNIFTY")


def night_returns(fut: pd.DataFrame, calendar: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """Per valid night t -> next session (calendar.nights: no special session at either end,
    index row on the next session): nearest contract with expiry > t that trades on t and on
    the next session with exit open > 0. Return = exit open / entry - 1.
    Nights dropped by the calendar rule are counted in .attrs."""
    f = fut[fut.symbol == symbol]
    valid = nights(calendar)
    nxt = valid["next_date"]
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
    out = pd.DataFrame(rows, columns=["date", "expiry", "entry_close", "entry_last",
                                      "exit_open", "r_close", "r_last", "next_date"])
    out.attrs = dict(valid.attrs)
    return out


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


SIG = "signal-timed net (P>=0.55 long / <=0.45 short)"
DIAG = ("DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, "
        "while the entry is the 15:00-15:30 futures settlement or last trade; futures trade "
        "after the close print only from 2026-12-07. Excluded from every headline and verdict.")


def _symbol(sym, fut, cal, clean, md, csvs, trials, nights_out=None):
    nr = night_returns(fut, cal, sym)
    drops = nr.attrs
    nr = nr.set_index("date", drop=False)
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
    trials[f"{sym} always-long"] = by_target(long_c - cost)
    if nights_out is not None:  # per-night series for the README chart, by target date
        per = pd.DataFrame({"gross": by_target(long_c), "net": by_target(long_c - cost)})
        nights_out.append(per.rename_axis("date").reset_index().assign(symbol=sym))
    ds = build_dataset(sym, clean)
    gap = np.expm1(ds["target_gap"]).reindex(nr.index)
    sig_net, sig_note = None, ""
    try:
        wf = walk_forward(ds)
        p = wf["prob_logistic"].reindex(nr.index)
        s = pd.Series(np.where(p >= LONG_P, 1, np.where(p <= SHORT_P, -1, 0)), index=nr.index)
        s[p.isna()] = np.nan
        c = np.where(s > 0, cost, np.where(s < 0, cost_s, 0))
        sig_net = (s * nr.r_close - c).where(s.notna())
        trials[f"{sym} signal-timed (diagnostic)"] = by_target(sig_net)
    except ValueError as e:
        sig_note = f"Signal variant skipped: {e}"
    tbl = _table({k: by_target(x) for k, x in v.items()})
    md += [f"## {sym}", "", f"Nights: {len(nr)}, {nr.index[0].date()} to {nr.index[-1].date()}. "
           f"Dropped by the calendar rule: {drops['special']} next to a special session, "
           f"{drops['index_gap']} with no index row on the next session. "
           f"Costs: dated statutory + {SLIPPAGE['fut']*1e4:.0f} bp slippage per side.", "",
           _md(tbl), ""]
    csvs.append(tbl.reset_index().assign(symbol=sym))
    # index gap vs futures night, same days, gross
    both = by_target(pd.concat([gap.rename("gap"), long_c.rename("fut")], axis=1).dropna())
    pr = {p: paired(d["fut"], d["gap"]) for p, d in split(both).items() if len(d)}
    md += ["Futures night return minus index gap, same days, gross (bp/night, paired NW t):", "",
           _md(pd.DataFrame({p: {"mean_diff_bp": x["mean_diff"] * 1e4, "NW_t": x["t"], "n": x["n"]}
                             for p, x in pr.items()}).T.rename_axis("part")), ""]
    if sig_net is not None:
        dtbl = _table({SIG: by_target(sig_net)})
        csvs.append(dtbl.reset_index().assign(symbol=sym, diagnostic=True))
        pair = by_target(
            pd.concat([sig_net.rename("sig"), (long_c - cost).rename("long")], axis=1).dropna())
        sv = {p: {**paired(d.sig, d.long), "JKM_z": sharpe_diff(d.sig, d.long)["z"]}
              for p, d in split(pair).items() if len(d) > 30}
        md += [f"### Signal-timed variant: {DIAG}", "", _md(dtbl), "",
               "Signal-timed minus always-long (net), paired (diagnostic):", "",
               _md(pd.DataFrame(sv).T.rename_axis("part")), ""]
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


def deflated_table(trials: dict[str, pd.Series]) -> tuple[pd.DataFrame, int]:
    """Deflated Sharpe of each strategy on its dev nights (split by target date) only.
    n_trials = number of distinct strategies; sr_var = variance of their dev Sharpe ratios."""
    dev = {k: split(r.dropna().to_frame("r"))["dev"]["r"] for k, r in trials.items()}
    dev = {k: r for k, r in dev.items() if len(r) > 30}
    srs = [r.mean() / r.std(ddof=1) for r in dev.values()]
    sr_var = float(np.var(srs, ddof=1)) if len(srs) > 1 else 0.0
    rows = {k: {"n_dev": len(r), "sharpe_per_night": s,
                "deflated_sharpe_prob": deflated_sharpe(r, len(dev), sr_var)}
            for (k, r), s in zip(dev.items(), srs, strict=True)}
    return pd.DataFrame(rows).T.rename_axis("strategy"), len(dev)


def run(clean=CLEAN, out=RESULTS) -> str:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fut = pd.read_parquet(f"{clean}/fut_daily.parquet")
    cal = trading_days(clean)
    md = ["# Overnight drift via index futures", "",
          "Buy nearest contract (expiry strictly after t) at close t, sell at next session open.",
          "Futures close = settlement (last-half-hour VWAP); `last` exists from 2024-07-08.",
          "Nights next to a special session (weekend or Muhurat) or into a session with no "
          "index row are dropped.",
          f"Dev < 2025-01-01, holdout >= 2025-01-01, by the date the return happens. "
          f"Signal thresholds {LONG_P}/{SHORT_P} fixed.", ""]
    csvs, trials, nights_out = [], {}, []
    for sym in SYMBOLS:
        if (fut.symbol == sym).any():
            _symbol(sym, fut, cal, clean, md, csvs, trials, nights_out)
    dt, k = deflated_table(trials)
    if k:
        md += ["## Deflated Sharpe, dev only", "",
               f"n_trials = {k}: the distinct strategies tested here ({', '.join(dt.index)}); "
               "gross/net and entry-close/entry-last versions of one rule count once. Net, entry "
               "close. The signal-timed rows are diagnostic (not tradable before 2026-12-07).", "",
               _md(dt), ""]
    pd.concat(csvs).to_csv(out / "futures.csv", index=False)
    if nights_out:
        pd.concat(nights_out).to_csv(out / "futures_nights.csv", index=False)
    text = "\n".join(md)
    (out / "futures.md").write_text(text)
    return text
