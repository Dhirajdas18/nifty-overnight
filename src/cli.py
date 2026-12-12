"""python -m src.cli fetch <dataset> | report <name>."""
import argparse
import functools
import re
from datetime import date
from pathlib import Path

import pandas as pd

from . import (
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
from .store import _atomic, fetch_days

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


def _fetch_fo(start, end, minutes, clean):
    idx = pd.read_parquet(clean / "index_daily.parquet")
    close = idx[idx["index"] == "Nifty 50"].set_index("date")["close"]
    opt_buf = []

    def parse(d, raw):
        ts = pd.Timestamp(d)
        if ts not in close.index:
            raise FetchError(url_fo(d), f"no Nifty 50 close for {d}: fetch index first")
        res = parse_fo(d, raw, float(close[ts]))
        if res is None:
            return None
        fut, opt = res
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

    fetch_days("fut_daily", url_fo, parse, start, end, minutes, clean=clean, before_save=flush)


def _fetch_gift(start, end, minutes, clean):
    start = max(start, GIFT_START)
    for s in (1, 2):
        fetch_days(f"gift_s{s}", lambda d, s=s: url_gift(d, s),
                   functools.partial(parse_gift, session=s), start, end, minutes / 2,
                   clean=clean)
    parts = [pd.read_parquet(clean / f"gift_s{s}.parquet") for s in (1, 2)
             if (clean / f"gift_s{s}.parquet").exists()]
    if parts:
        g = pd.concat(parts, ignore_index=True).sort_values(["date", "session"])
        _atomic_parquet(g.reset_index(drop=True), clean / "gift_daily.parquet")


def fetch(dataset, start, minutes, clean=CLEAN, end=None):
    clean = Path(clean)
    end = end or date.today()
    start = start or NSE_START
    minutes = 300 if minutes is None else minutes
    if dataset == "yahoo":
        yahoo.refresh_daily(clean)
    elif dataset == "bars":
        print(f"nifty_5m: +{yahoo.update_5m(clean)} rows")
    elif dataset == "fo":
        _fetch_fo(start, end, minutes, clean)
    elif dataset == "gift":
        _fetch_gift(start, end, minutes, clean)
    else:
        name, url, parse = {
            "index": ("index_daily", url_index, parse_index),
            "participant": ("participant", url_participant, parse_participant),
            "cm": ("cm_daily", url_cm, parse_cm),
        }[dataset]
        print(dataset, fetch_days(name, url, _nodate(parse), start, end, minutes, clean=clean))


def report(name, clean=CLEAN, out=RESULTS):
    for n in (REPORTS if name == "all" else [name]):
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
        print("wrote", Path(out) / f"{n}.md")


def build_parser():
    p = argparse.ArgumentParser(prog="python -m src.cli")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("dataset", choices=FETCH_CHOICES)
    f.add_argument("--start", type=date.fromisoformat)
    f.add_argument("--max-minutes", type=float)
    r = sub.add_parser("report")
    r.add_argument("name", choices=[*REPORTS, "all"])
    return p


def parse(argv=None):
    p = build_parser()
    a = p.parse_args(argv)
    if a.cmd == "fetch" and a.dataset in ("yahoo", "bars") and (
            a.start is not None or a.max_minutes is not None):
        p.error(f"--start/--max-minutes do not apply to {a.dataset}")
    return a


def main(argv=None):
    a = parse(argv)
    if a.cmd == "fetch":
        fetch(a.dataset, a.start, a.max_minutes)
    else:
        report(a.name)


if __name__ == "__main__":
    main()
