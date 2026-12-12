from datetime import date

import pandas as pd
import pytest

from src import http, store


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
    r = store.fetch_days(*args, clean=tmp_path, pause=0)
    assert r == {"ok": 3, "missing": 1}  # 9, 10(404), 11, 14; weekend skipped
    n = len(calls)
    assert store.fetch_days(*args, clean=tmp_path, pause=0) == {"ok": 0, "missing": 0}
    assert len(calls) == n
    status = (tmp_path / "_status" / "t.txt").read_text()
    assert "2026-12-10 missing" in status and "2026-12-12" not in status
    assert len(pd.read_parquet(tmp_path / "t.parquet")) == 3
