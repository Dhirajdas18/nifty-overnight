"""python -m src.cli fetch <dataset> | report <name>."""
import argparse
import functools
import re
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from . import (
    charts,
    closecheck,
    gapsize,
    report_base,
    study_features,
    study_futures,
    study_options,
    study_stocks,
    yahoo,
)
from .config import CLEAN, NSE_START, RESULTS
from .http import FetchError
from .nse_parse import (
    parse_cm,
    parse_fo,
    parse_index,
    parse_participant,
    url_cm,
    url_fo,
    url_index,
    url_participant,
)
from .nseix_parse import parse_gift, url_gift
from .regimes import GIFT_START
from .store import _atomic, fetch_days, today_ist

REPORTS = {
    "base": report_base.run,
    "gapsize": gapsize.run,
    "features": study_features.run,
    "futures": study_futures.run,
    "options": study_options.run,
    "stocks": study_stocks.run,
    "close": closecheck.run,
}
FETCH_CHOICES = ["index", "participant", "fo", "cm", "gift", "yahoo", "bars"]


def _nodate(parse):
    """fetch_days adds the date column itself."""
    def f(d, raw):
        out = parse(d, raw)
        return out.drop(columns="date", errors="ignore") if out is not None else None
    return f


def _atomic_parquet(df, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    _atomic(path, lambda p: df.to_parquet(p, index=False))


FO_FILES = ("fut_daily.parquet", "opt_daily.parquet", "_status/fut_daily.txt")


def reset_fo(clean):
    """Delete fut_daily, opt_daily and their status file. A marker written first makes this
    all-or-nothing: if a run dies midway, the next fo fetch finishes the reset before fetching,
    so a status file never outlives its data and old rows never mix with re-fetched ones."""
    marker = clean / "_status" / "fut_daily.reset"
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.touch()
    for f in FO_FILES:
        (clean / f).unlink(missing_ok=True)
    marker.unlink()


def _fetch_fo(start, end, minutes, clean, reset=False):
    if reset or (clean / "_status" / "fut_daily.reset").exists():
        reset_fo(clean)
    opt_buf, fallbacks = [], [0]

    def parse(d, raw):
        try:
            res = parse_fo(d, raw)
        except ValueError as e:
            raise FetchError(url_fo(d), str(e)) from e
        if res is None:
            return None
        fut, opt = res
        fallbacks[0] += fut.attrs["close_fallbacks"]
        opt_buf.append(opt)
        return fut.drop(columns="date")

    def flush():
        if not opt_buf:
            return
        path = clean / "opt_daily.parquet"
        old = [pd.read_parquet(path)] if path.exists() else []
        df = pd.concat([*old, *opt_buf], ignore_index=True).drop_duplicates()
        _atomic_parquet(df, path)
        opt_buf.clear()  # only after the write succeeded

    print("fo", fetch_days("fut_daily", url_fo, parse, start, end, minutes, clean=clean,
                           before_save=flush),
          f"futures close from ClsPric (no settlement price): {fallbacks[0]} rows")


def _fetch_gift(start, end, minutes, clean):
    start = max(pd.Timestamp(start), GIFT_START).date()
    for s in (1, 2):
        fetch_days(f"gift_s{s}", lambda d, s=s: url_gift(d, s),
                   functools.partial(parse_gift, session=s), start, end, minutes / 2,
                   clean=clean)
    parts = [pd.read_parquet(clean / f"gift_s{s}.parquet") for s in (1, 2)
             if (clean / f"gift_s{s}.parquet").exists()]
    if parts:
        g = pd.concat(parts, ignore_index=True).sort_values(["date", "session"])
        _atomic_parquet(g.reset_index(drop=True), clean / "gift_daily.parquet")


def fetch(dataset, start, minutes, clean=CLEAN, end=None, reset=False):
    clean = Path(clean)
    end = end or today_ist() - timedelta(days=1)  # never today: its files may not exist yet
    start = start or NSE_START
    minutes = 300 if minutes is None else minutes
    if dataset == "yahoo":
        yahoo.refresh_daily(clean)
    elif dataset == "bars":
        print(f"nifty_5m: +{yahoo.update_5m(clean)} rows")
    elif dataset == "fo":
        _fetch_fo(start, end, minutes, clean, reset)
    elif dataset == "gift":
        _fetch_gift(start, end, minutes, clean)
    else:
        name, url, parse = {
            "index": ("index_daily", url_index, parse_index),
            "participant": ("participant", url_participant, parse_participant),
            "cm": ("cm_daily", url_cm, parse_cm),
        }[dataset]
        print(dataset, fetch_days(name, url, _nodate(parse), start, end, minutes, clean=clean))


def report(name, clean=CLEAN, out=RESULTS) -> list[str]:
    """Run one study or all. A study that raises gets "error: <msg>" in its .md and the rest
    still run; returns the names that failed."""
    failed = []
    for n in (REPORTS if name == "all" else [] if name == "charts" else [name]):
        try:
            REPORTS[n](clean, out)
        except FileNotFoundError as e:  # input table not fetched yet: skip, don't fail the run
            m = re.search(r"(\w+)\.parquet", f"{e.filename} {e}")
            table = m[1] if m else "input"
            msg = f"skipped: {table} missing\n"
            target = Path(out) / f"{n}.md"
            if target.exists():  # keep the last real result
                print(f"{n} {msg}", end="")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(msg)
        except Exception as e:
            if name != "all":
                raise
            failed.append(n)
            target = Path(out) / f"{n}.md"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(f"error: {type(e).__name__}: {e}\n")
            print(f"{n} error: {e!r}")
            continue
        print("wrote", Path(out) / f"{n}.md")
    if name in ("all", "charts"):  # README charts, drawn from the CSVs the studies wrote
        charts.run(out=out, img=Path(out).resolve().parent / "docs" / "img")
    return failed


def build_parser():
    p = argparse.ArgumentParser(prog="python -m src.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("dataset", choices=FETCH_CHOICES)
    f.add_argument("--start", type=date.fromisoformat)
    f.add_argument("--max-minutes", type=float)
    f.add_argument("--reset", action="store_true",
                   help="fo only: delete fut_daily, opt_daily and their status file, then fetch")
    r = sub.add_parser("report")
    r.add_argument("name", choices=[*REPORTS, "charts", "all"])
    return p


def parse(argv=None):
    p = build_parser()
    a = p.parse_args(argv)
    if a.cmd == "fetch" and a.dataset in ("yahoo", "bars") and (
            a.start is not None or a.max_minutes is not None):
        p.error(f"--start/--max-minutes do not apply to {a.dataset}")
    if a.cmd == "fetch" and a.reset and a.dataset != "fo":
        p.error("--reset applies only to fo")
    return a


def main(argv=None):
    a = parse(argv)
    if a.cmd == "fetch":
        fetch(a.dataset, a.start, a.max_minutes, reset=a.reset)
    elif report(a.name):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
