import os
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from . import http
from .config import CLEAN, PAUSE


def _atomic(path, write):
    tmp = path.with_name(path.name + ".tmp")
    write(tmp)
    os.replace(tmp, path)


RECENT_DAYS = 7  # a 404 this young may be a file NSE has not published yet


def today_ist() -> date:
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


def fetch_days(dataset, url_fn, parse_fn, start: date, end: date, max_minutes: float,
               clean=CLEAN, pause: float = PAUSE, before_save=None, today: date | None = None
               ) -> dict:
    """Fetch weekdays in [start, end] not yet in the status file; append parsed rows to parquet.

    Only HTTP 404 is logged `missing`, and only for dates more than RECENT_DAYS before `today`
    (IST); a younger 404 is counted `pending`, not logged, and retried next run. Any other
    failure (incl. a 200 parse_fn rejects with None) raises.
    parse_fn returning an empty DataFrame is a valid file with no rows: logged `ok`, nothing stored.
    Status and parquet are saved every 25 days and on exit, so a stop loses nothing.
    before_save() runs before each save, so side tables can be on disk before any day is marked ok.
    """
    clean = type(clean)(clean)
    (clean / "_status").mkdir(parents=True, exist_ok=True)
    spath, ppath = clean / "_status" / f"{dataset}.txt", clean / f"{dataset}.parquet"
    lines = spath.read_text().splitlines() if spath.exists() else []
    done = {ln.split()[0] for ln in lines}
    frames, new_lines, counts = [], [], {"ok": 0, "missing": 0, "pending": 0}
    recent = (today or today_ist()) - timedelta(days=RECENT_DAYS)
    deadline = time.monotonic() + max_minutes * 60
    session = requests.Session()

    def save():
        if before_save:
            before_save()
        if frames:
            old = pd.read_parquet(ppath) if ppath.exists() else None
            df = pd.concat(([old] if old is not None else []) + frames, ignore_index=True)
            df = df.drop_duplicates()
            _atomic(ppath, lambda p: df.to_parquet(p, index=False))
            frames.clear()
        if new_lines:
            text = "\n".join(lines + new_lines) + "\n"
            _atomic(spath, lambda p: p.write_text(text))
            lines.extend(new_lines)
            new_lines.clear()

    d = start
    try:
        while d <= end and time.monotonic() < deadline:
            if d.weekday() < 5 and d.isoformat() not in done:
                url = url_fn(d)
                raw = http.get(url, session)
                if raw is None and d > recent:  # maybe not published yet: retry next run
                    counts["pending"] += 1
                elif raw is None:  # 404 only: no file that day
                    new_lines.append(f"{d.isoformat()} missing")
                    counts["missing"] += 1
                else:
                    out = parse_fn(d, raw)
                    if out is None:  # unrecognised body, e.g. HTML "Access Denied"
                        raise http.FetchError(url, "200 but unparseable")
                    if len(out):  # empty frame = valid file, no rows (holiday)
                        out = out.copy()
                        out.insert(0, "date", pd.Timestamp(d))
                        frames.append(out)
                    new_lines.append(f"{d.isoformat()} ok")
                    counts["ok"] += 1
                if len(new_lines) >= 25:
                    save()
                time.sleep(pause)
            d += timedelta(days=1)
    finally:
        save()
    return counts
