import pandas as pd

from src.costs import rate_in_force, round_trip, schedule


def test_round_trip_fut_dates():
    old = round_trip("2019-06-03", "2019-06-04", "fut")
    assert old < round_trip("2026-06-01", "2026-06-02", "fut")
    assert rate_in_force("2026-06-01", "fut", "stt", "sell") == 0.0005
    assert rate_in_force("2026-06-01", "fut", "stt", "buy") == 0.0


def test_opt_stt_dated():
    assert rate_in_force("2026-06-01", "opt", "stt", "sell") == 0.0015
    assert rate_in_force("2025-06-01", "opt", "stt", "sell") == 0.001


def test_schedule_has_sources():
    s = schedule()
    assert s.source.str.contains("http").all()
    assert pd.api.types.is_datetime64_any_dtype(s.start)


def test_round_trip_numeric_ordinary_date():
    # buy: stamp 2e-5 + 1.18*(1.73e-5 + 1e-6); sell: stt 5e-4 + the same charges
    charges = 1.18 * (1.73e-5 + 1e-6)
    assert abs(round_trip("2026-06-01", "2026-06-02", "fut") - (2e-5 + 5e-4 + 2 * charges)) < 1e-12


def test_round_trip_uses_sell_date_stt():
    straddle = round_trip("2026-03-31", "2026-04-01", "fut")
    old = round_trip("2026-03-31", "2026-03-31", "fut")
    assert abs((straddle - old) - (0.0005 - 0.0002)) < 1e-12
    assert abs(straddle - (2e-5 + 0.0005 + 2 * 1.18 * (1.73e-5 + 1e-6))) < 1e-12


def test_stt_history_2010_2016():
    # NSE circular 1/2013: fut STT 0.017% -> 0.01% from 2013-06-01; options 0.017% -> 0.05%
    # from 2016-06-01 (Finance Act 2016)
    assert rate_in_force("2013-05-31", "fut", "stt", "sell") == 0.00017
    assert rate_in_force("2013-06-01", "fut", "stt", "sell") == 0.0001
    assert rate_in_force("2016-05-31", "opt", "stt", "sell") == 0.00017
    assert rate_in_force("2016-06-01", "opt", "stt", "sell") == 0.0005
