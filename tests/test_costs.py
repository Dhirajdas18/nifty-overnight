import pandas as pd

from src.costs import rate_in_force, round_trip, schedule


def test_round_trip_fut_dates():
    assert round_trip("2019-06-03", "fut") < round_trip("2026-06-01", "fut")
    assert rate_in_force("2026-06-01", "fut", "stt", "sell") == 0.0005
    assert rate_in_force("2026-06-01", "fut", "stt", "buy") == 0.0


def test_opt_stt_dated():
    assert rate_in_force("2026-06-01", "opt", "stt", "sell") == 0.0015
    assert rate_in_force("2025-06-01", "opt", "stt", "sell") == 0.001


def test_schedule_has_sources():
    s = schedule()
    assert s.source.str.contains("http").all()
    assert pd.api.types.is_datetime64_any_dtype(s.start)
