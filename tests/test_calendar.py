import pandas as pd

from src.calendar import calendar_frame, index_gaps, nights, special_dates, trading_days
from src.study_futures import night_returns

WEEK = pd.to_datetime(["2024-03-04", "2024-03-05", "2024-03-06", "2024-03-07", "2024-03-08"])


def _write(c, index_dates, fut_dates):
    pd.DataFrame({"date": index_dates, "index": "Nifty 50", "open": 100.0, "high": 101.0,
                  "low": 99.0, "close": 100.0}).to_parquet(c / "index_daily.parquet")
    fut = pd.DataFrame({"date": fut_dates, "symbol": "NIFTY",
                        "expiry": pd.Timestamp("2024-03-28"), "open": 100.0, "close": 100.0,
                        "last": float("nan")})
    fut.loc[fut.date == pd.Timestamp("2024-03-07"), "open"] = 102.0  # Thu open
    fut.to_parquet(c / "fut_daily.parquet")


def test_missing_index_day_never_merges_two_sessions(tmp_path):
    # index file for Wed 2024-03-06 missing, futures traded that day (the review's repro)
    _write(tmp_path, WEEK.delete(2), WEEK)
    cal = trading_days(tmp_path)
    assert list(cal.index) == list(WEEK)  # union keeps Wed
    assert list(index_gaps(cal)) == [pd.Timestamp("2024-03-06")]
    ok = nights(cal)
    assert ok.attrs == {"special": 0, "index_gap": 1}  # Tue -> Wed dropped and counted
    assert pd.Timestamp("2024-03-05") not in ok.index
    assert ok.loc["2024-03-06", "next_date"] == pd.Timestamp("2024-03-07")
    nr = night_returns(pd.read_parquet(tmp_path / "fut_daily.parquet"), cal, "NIFTY")
    pairs = list(zip(nr.date.dt.strftime("%m-%d"), nr.next_date.dt.strftime("%m-%d"),
                     strict=True))
    assert pairs == [("03-04", "03-05"), ("03-06", "03-07"), ("03-07", "03-08")]
    assert nr.attrs["index_gap"] == 1


def test_muhurat_weekday_is_special():
    d = pd.to_datetime(["2024-10-31", "2024-11-01", "2024-11-04", "2025-10-20", "2025-10-21",
                        "2025-10-23"])
    cal = calendar_frame(d)
    assert cal.special.tolist() == [False, True, False, False, True, False]
    ok = nights(cal)
    # only Mon 2024-11-04 -> 2025-10-20 (contrived) touches no Muhurat session
    assert list(ok.index) == [pd.Timestamp("2024-11-04")]
    assert ok.attrs == {"special": 4, "index_gap": 0}


def test_special_session_list_is_sourced():
    s = pd.read_csv("src/special_sessions.csv")
    assert s["source"].str.contains("http").all() and s["date"].is_unique
    assert len(special_dates()) == 17 and pd.Timestamp("2026-11-08") in special_dates()
