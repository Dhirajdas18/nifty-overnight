from datetime import date

import pandas as pd
import pytest

from src import http, store

LATER = date(2027, 1, 1)  # every fixture date is older than the recent-404 window


class R:
    def __init__(self, code, content=b"x"):
        self.status_code, self.content = code, content


class S:
    def __init__(self, code):
        self.code, self.calls = code, 0

    def get(self, *a, **k):
        self.calls += 1
        return R(self.code)


def test_get_404_returns_none():
    assert http.get("u", S(404), backoff=0) is None


def test_get_500_raises():
    s = S(500)
    with pytest.raises(http.FetchError, match="u"):
        http.get("u", s, backoff=0)
    assert s.calls == 3


def test_get_403_raises_not_missing():
    with pytest.raises(http.FetchError):
        http.get("u", S(403), backoff=0)


def test_fetch_days_resumes(tmp_path, monkeypatch):
    calls = []

    def fake_get(url, session=None):
        calls.append(url)
        return None if url.endswith("2026-12-10") else b"ok"

    monkeypatch.setattr(store.http, "get", fake_get)
    parse = lambda d, raw: pd.DataFrame({"v": [1.0]})  # noqa: E731
    args = ("t", lambda d: d.isoformat(), parse, date(2026, 12, 9), date(2026, 12, 14), 5)
    r = store.fetch_days(*args, clean=tmp_path, pause=0, today=LATER)
    assert r == {"ok": 3, "missing": 1, "pending": 0}  # 9, 10(404), 11, 14; weekend skipped
    n = len(calls)
    assert store.fetch_days(*args, clean=tmp_path, pause=0, today=LATER) == {
        "ok": 0, "missing": 0, "pending": 0}
    assert len(calls) == n
    status = (tmp_path / "_status" / "t.txt").read_text()
    assert "2026-12-10 missing" in status and "2026-12-12" not in status
    assert len(pd.read_parquet(tmp_path / "t.parquet")) == 3


def test_unparseable_200_raises_and_keeps_progress(tmp_path, monkeypatch):
    monkeypatch.setattr(store.http, "get",
                        lambda url, session=None: b"<html>Access Denied</html>" if "12-11" in url
                        else b"ok")
    parse = lambda d, raw: pd.DataFrame({"v": [1.0]}) if raw == b"ok" else None  # noqa: E731
    with pytest.raises(http.FetchError, match="2026-12-11"):
        store.fetch_days("t", lambda d: d.isoformat(), parse, date(2026, 12, 9),
                         date(2026, 12, 14), 5, clean=tmp_path, pause=0)
    status = (tmp_path / "_status" / "t.txt").read_text()
    assert status == "2026-12-09 ok\n2026-12-10 ok\n"  # progress saved, 12-11 not marked missing
    assert len(pd.read_parquet(tmp_path / "t.parquet")) == 2


def test_empty_parse_is_ok_with_no_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(store.http, "get", lambda url, session=None: b"hdr only")
    parse = lambda d, raw: pd.DataFrame({"v": []})  # noqa: E731
    r = store.fetch_days("t", lambda d: d.isoformat(), parse, date(2026, 12, 9),
                         date(2026, 12, 9), 5, clean=tmp_path, pause=0)
    assert r == {"ok": 1, "missing": 0, "pending": 0}
    assert (tmp_path / "_status" / "t.txt").read_text() == "2026-12-09 ok\n"


def test_recent_404_is_pending_not_missing(tmp_path, monkeypatch):
    # 404 on 2026-12-11 with today = 2026-12-14 IST: may be unpublished, so not logged; an old
    # 404 (2026-12-01) is logged missing. Next run retries 12-11 and finds the file.
    calls = []
    monkeypatch.setattr(store.http, "get", lambda url, session=None: calls.append(url))
    parse = lambda d, raw: pd.DataFrame({"v": [1.0]})  # noqa: E731
    r = store.fetch_days("t", lambda d: d.isoformat(), parse, date(2026, 12, 1),
                         date(2026, 12, 1), 5, clean=tmp_path, pause=0, today=date(2026, 12, 14))
    assert r == {"ok": 0, "missing": 1, "pending": 0}
    r = store.fetch_days("t", lambda d: d.isoformat(), parse, date(2026, 12, 11),
                         date(2026, 12, 11), 5, clean=tmp_path, pause=0, today=date(2026, 12, 14))
    assert r == {"ok": 0, "missing": 0, "pending": 1}
    assert (tmp_path / "_status" / "t.txt").read_text() == "2026-12-01 missing\n"
    monkeypatch.setattr(store.http, "get", lambda url, session=None: b"ok")
    r = store.fetch_days("t", lambda d: d.isoformat(), parse, date(2026, 12, 11),
                         date(2026, 12, 11), 5, clean=tmp_path, pause=0, today=date(2026, 12, 14))
    assert r == {"ok": 1, "missing": 0, "pending": 0}
