import numpy as np
import pandas as pd
import pytest

from src import cli
from src.nse_parse import url_index
from src.yahoo import TICKERS


def synthetic_clean(tmp_path):
    rng = np.random.default_rng(0)
    dates = pd.bdate_range("2023-09-01", "2026-06-30")
    n = len(dates)

    def prices():
        px = 15000 * np.exp(np.cumsum(rng.normal(0, 0.008, n)))
        op = px * np.exp(rng.normal(0.0003, 0.004, n))
        return pd.DataFrame({"open": np.r_[px[0], op[1:]], "high": px * 1.01, "low": px * 0.99,
                             "close": px})

    c = tmp_path / "clean"
    c.mkdir()
    nifty = prices().assign(date=dates)
    idx = pd.concat([nifty.assign(index="Nifty 50"),
                     prices().assign(date=dates, index="Nifty Bank"),
                     prices().assign(date=dates, index="India VIX")])
    idx.to_parquet(c / "index_daily.parquet")
    pd.concat([prices().assign(date=dates, ticker=t) for t in TICKERS]).to_parquet(
        c / "yahoo_daily.parquet")
    fut = nifty.assign(symbol="NIFTY", expiry=dates[-1] + pd.Timedelta(days=15), last=np.nan,
                       contracts=10, oi=10)
    fut.drop(columns="index", errors="ignore").to_parquet(c / "fut_daily.parquet")
    near = nifty["close"].round(-2)
    rows = []
    for k in (0, 1):
        for t in ("CE", "PE"):
            rows.append(pd.DataFrame({
                "date": dates, "symbol": "NIFTY", "expiry": dates + pd.Timedelta(days=3),
                "strike": near + 50 * k, "opt_type": t, "open": 100.0, "high": 110.0, "low": 90.0,
                "close": 100.0 + rng.normal(0, 5, n), "last": 100.0, "contracts": 10, "oi": 10,
                "underlying": np.nan}))
    pd.concat(rows).to_parquet(c / "opt_daily.parquet")
    pd.DataFrame({"date": dates, "client_type": "FII", "fut_idx_long": 100.0 + rng.random(n),
                  "fut_idx_short": 90.0, "fut_stk_long": 1.0, "fut_stk_short": 1.0,
                  "opt_idx_call_long": 1.0, "opt_idx_put_long": 1.0, "opt_idx_call_short": 1.0,
                  "opt_idx_put_short": 1.0}).to_parquet(c / "participant.parquet")
    syms = [f"S{i:02d}" for i in range(60)]
    cm = pd.DataFrame([(d, s, 100 * (1 + rng.normal(0, 0.005)), 101, 99, 100.5, 100, 100 + i)
                       for d in dates for i, s in enumerate(syms)],
                      columns=["date", "symbol", "open", "high", "low", "close", "prev_close",
                               "turnover"])
    cm.to_parquet(c / "cm_daily.parquet")
    gd = []
    for s in (1, 2):
        g = prices().assign(date=dates, session=s, expiry=dates[-1] + pd.Timedelta(days=15),
                            settle=100.0, contracts=5)
        gd.append(g[["date", "session", "expiry", "open", "high", "low", "close", "settle",
                     "contracts"]])
    pd.concat(gd).to_parquet(c / "gift_daily.parquet")
    days = dates[dates >= "2026-12-01"] if (dates >= "2026-12-01").any() else dates[-5:]
    bars = [(d + pd.Timedelta(hours=15, minutes=25), 1, 1, 1, 100.0) for d in days]
    pd.DataFrame(bars, columns=["ts", "open", "high", "low", "close"]).to_parquet(
        c / "nifty_5m.parquet")
    return c


def test_report_all_on_fixture_clean_dir(tmp_path):
    c = synthetic_clean(tmp_path)
    out = tmp_path / "res"
    assert cli.report("all", c, out) == []
    for n in cli.REPORTS:
        assert not (out / f"{n}.md").read_text().startswith(("error", "skipped")), n


def test_url_wiring_and_arg_parsing(monkeypatch):
    seen = {}
    monkeypatch.setattr(cli, "fetch", lambda *a, **k: seen.setdefault("a", a))
    cli.main(["fetch", "index", "--start", "2024-01-02", "--max-minutes", "5"])
    assert seen["a"][0] == "index" and str(seen["a"][1]) == "2024-01-02" and seen["a"][2] == 5
    assert url_index(pd.Timestamp("2024-01-02")).endswith("02012024.csv")
    with pytest.raises(SystemExit):
        cli.main(["report", "nope"])


def test_fetch_index_then_fo_and_cm_from_fixtures(tmp_path, monkeypatch):
    from datetime import date

    from src import store
    from tests.conftest import FIX

    d = date(2026, 12, 11)
    files = {"ind_close": "index_20261211.csv", "BhavCopy_NSE_FO": "fo_new_20261211.zip",
             "BhavCopy_NSE_CM": "cm_new.zip"}

    def fake_get(url, session=None, **kw):
        name = next(v for k, v in files.items() if k in url)
        return (FIX / name).read_bytes()

    monkeypatch.setattr(store.http, "get", fake_get)
    c = tmp_path / "clean"
    for ds in ("index", "fo", "cm"):
        cli.fetch(ds, d, 1, clean=c, end=d)
    idx = pd.read_parquet(c / "index_daily.parquet")
    assert (idx["date"] == pd.Timestamp(d)).all() and "Nifty 50" in set(idx["index"])
    fut = pd.read_parquet(c / "fut_daily.parquet")
    assert len(fut) and (fut["date"] == pd.Timestamp(d)).all()
    assert (c / "opt_daily.parquet").exists() and len(pd.read_parquet(c / "cm_daily.parquet"))
    assert (c / "_status" / "fut_daily.txt").read_text() == "2026-12-11 ok\n"


def test_fo_crash_never_leaves_ok_day_without_option_rows(tmp_path, monkeypatch):
    from datetime import date

    from src import store
    from tests.conftest import FIX

    d0 = date(2026, 12, 11)
    c = tmp_path / "clean"
    c.mkdir()
    days = pd.bdate_range("2026-12-07", "2026-12-11")
    pd.DataFrame({"date": days, "index": "Nifty 50", "open": 1.0, "high": 1.0, "low": 1.0,
                  "close": 25000.0}).to_parquet(c / "index_daily.parquet")
    calls = []

    def fake_get(url, session=None, **kw):
        calls.append(url)
        return (FIX / "fo_new_20261211.zip").read_bytes()

    real = cli.parse_fo

    def flaky(d, raw):
        if len(calls) == 4:  # crash on the 4th day, after earlier days were parsed
            raise RuntimeError("boom")
        out = real(d, raw)
        return out[0].assign(date=pd.Timestamp(d)), out[1].assign(date=pd.Timestamp(d))

    monkeypatch.setattr(store.http, "get", fake_get)
    monkeypatch.setattr(cli, "parse_fo", flaky)
    monkeypatch.setattr(store, "PAUSE", 0)
    with pytest.raises(RuntimeError, match="boom"):
        cli.fetch("fo", date(2026, 12, 7), 1, clean=c, end=d0)
    ok = [ln.split()[0] for ln in (c / "_status" / "fut_daily.txt").read_text().splitlines()]
    assert ok == ["2026-12-07", "2026-12-08", "2026-12-09"]
    opt = pd.read_parquet(c / "opt_daily.parquet")
    assert set(opt["date"].dt.strftime("%Y-%m-%d")) == set(ok)


def test_report_skips_missing_table(tmp_path):
    cli.report("futures", tmp_path, tmp_path / "res")
    assert (tmp_path / "res" / "futures.md").read_text() == "skipped: fut_daily missing\n"


def test_yahoo_bars_reject_start_and_minutes():
    for ds in ("yahoo", "bars"):
        with pytest.raises(SystemExit):
            cli.main(["fetch", ds, "--max-minutes", "5"])


def test_yahoo_refuses_shrinking_table(tmp_path, monkeypatch):
    from src import yahoo

    old = pd.DataFrame({"date": pd.to_datetime(["2020-01-01", "2020-01-02"]), "ticker": "^N225",
                        "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0})
    old.to_parquet(tmp_path / "yahoo_daily.parquet")
    monkeypatch.setattr(yahoo, "download_daily", lambda: old.iloc[:1])
    with pytest.raises(RuntimeError, match=r"\^N225"):
        yahoo.refresh_daily(tmp_path)


def test_data_workflow_commands_parse(tmp_path):
    import shlex
    from pathlib import Path

    import yaml

    wf = yaml.safe_load((Path(__file__).parents[1] / ".github/workflows/data.yml").read_text())
    seen = []
    for job in wf["jobs"].values():
        combos = job.get("strategy", {}).get("matrix", {}).get("include", [{}])
        for combo in combos:
            for step in job["steps"]:
                run = step.get("run", "")
                if "src.cli" not in run:
                    continue
                for k, v in combo.items():
                    run = run.replace("${{ matrix.%s }}" % k, str(v))
                reset = "${{ inputs.fo_reset && '--reset' || '' }}"
                for flag in ({"", "--reset"} if reset in run else {""}):
                    r = run.replace(reset, flag)
                    assert "${{" not in r, r
                    a = cli.parse(shlex.split(r.split("src.cli", 1)[1]))
                    seen.append(a.dataset + (" reset" if a.reset else ""))
    assert sorted(seen) == sorted(["index", "participant", "fo", "fo reset", "cm", "gift",
                                   "yahoo"])


def test_report_skip_keeps_existing_result(tmp_path, capsys):
    out = tmp_path / "res"
    out.mkdir()
    (out / "futures.md").write_text("real result\n")
    cli.report("futures", tmp_path, out)
    assert (out / "futures.md").read_text() == "real result\n"
    assert "skipped" in capsys.readouterr().out


def test_fo_fetch_needs_no_index_table(tmp_path, monkeypatch):
    from datetime import date

    from src import store
    from tests.conftest import FIX

    monkeypatch.setattr(store.http, "get",
                        lambda url, session=None: (FIX / "fo_new_20261211.zip").read_bytes())
    c = tmp_path / "clean"
    d = date(2026, 12, 11)
    cli.fetch("fo", d, 1, clean=c, end=d)  # no index_daily.parquet anywhere
    assert len(pd.read_parquet(c / "opt_daily.parquet"))


def test_fetch_defaults_to_yesterday_ist(tmp_path, monkeypatch):
    from datetime import date

    seen = {}
    monkeypatch.setattr(cli, "today_ist", lambda: date(2026, 12, 15))
    monkeypatch.setattr(cli, "fetch_days", lambda *a, **k: seen.setdefault("end", a[4]) and {})
    cli.fetch("index", date(2026, 12, 1), 1, clean=tmp_path)
    assert seen["end"] == date(2026, 12, 14)


def test_fo_reset_deletes_tables_and_finishes_interrupted_reset(tmp_path):
    from datetime import date

    c = tmp_path / "clean"
    (c / "_status").mkdir(parents=True)
    keep = c / "index_daily.parquet"
    for f in (*cli.FO_FILES, "index_daily.parquet"):
        (c / f).write_text("x")
    cli.fetch("fo", date(2026, 12, 2), 1, clean=c, end=date(2026, 12, 1), reset=True)
    assert not any((c / f).exists() for f in cli.FO_FILES) and keep.exists()
    # a reset that died after its marker: the next plain fo fetch completes it first
    for f in cli.FO_FILES:
        (c / f).write_text("x")
    (c / "_status" / "fut_daily.reset").touch()
    cli.fetch("fo", date(2026, 12, 2), 1, clean=c, end=date(2026, 12, 1))
    assert not any((c / f).exists() for f in cli.FO_FILES)
    assert not (c / "_status" / "fut_daily.reset").exists()
    with pytest.raises(SystemExit):
        cli.main(["fetch", "cm", "--reset"])


def test_report_all_continues_past_a_failing_study(tmp_path, monkeypatch):
    def boom(clean, out):
        raise ValueError("Not enough observations")

    def ok(clean, out):
        (out / "ok.md").write_text("fine\n")

    out = tmp_path / "res"
    out.mkdir()
    monkeypatch.setattr(cli, "REPORTS", {"bad": boom, "ok": ok})
    assert cli.report("all", tmp_path, out) == ["bad"]
    assert (out / "bad.md").read_text() == "error: ValueError: Not enough observations\n"
    assert (out / "ok.md").read_text() == "fine\n"
    monkeypatch.setattr(cli, "RESULTS", out)
    monkeypatch.setattr(cli, "report", lambda name: cli.REPORTS and ["bad"])
    with pytest.raises(SystemExit) as e:
        cli.main(["report", "all"])
    assert e.value.code == 1


def test_workflow_concurrency_groups_are_not_shared():
    """Only clean-cache is shared, on purpose: the two short jobs that save the cached tables."""
    from pathlib import Path

    import yaml

    groups = []
    for p in sorted((Path(__file__).parents[1] / ".github/workflows").glob("*.yml")):
        wf = yaml.safe_load(p.read_text())
        for name, owner in [("", wf), *wf["jobs"].items()]:
            if "concurrency" in owner:
                groups.append((owner["concurrency"]["group"], f"{p.stem}:{name}".rstrip(":")))
    assert sorted(groups) == [
        ("bars", "bars"),
        ("clean-cache", "bars:bars"),
        ("clean-cache", "data:merge"),
        ("data-run", "data"),
        ("study", "study"),
    ]


def test_base_report_has_data_gaps_and_no_strategy_row(tmp_path):
    c = synthetic_clean(tmp_path)
    cm = pd.read_parquet(c / "cm_daily.parquet")
    extra = cm[cm.date == cm.date.max()].assign(date=pd.Timestamp("2026-07-01"))
    pd.concat([cm, extra]).to_parquet(c / "cm_daily.parquet")  # cm day with no index row
    from src import report_base
    md = report_base.run(c, tmp_path / "res")
    assert "## Data gaps" in md and "- 2026-07-01" in md
    assert "logistic_signal_strategy" not in md and "net_sharpe_annualized" not in md


def test_fetch_gift_passes_a_date_start(monkeypatch, tmp_path):
    import datetime as dt

    seen = []
    monkeypatch.setattr(cli, "fetch_days",
                        lambda name, url, parse, start, *a, **k: seen.append(start))
    try:
        cli._fetch_gift(dt.date(2010, 1, 1), dt.date(2023, 7, 10), 1, tmp_path)
    except Exception:
        pass  # only the start handed to fetch_days matters here
    assert seen and all(type(s) is dt.date and s == dt.date(2023, 7, 3) for s in seen)
