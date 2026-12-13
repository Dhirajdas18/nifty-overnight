import pandas as pd

from src.calendar import trading_days
from src.nse_parse import parse_index, parse_participant
from tests.conftest import FIX

D = pd.Timestamp("2026-12-11")


def test_parse_index_fixture():
    df = parse_index(D, (FIX / "index_20261211.csv").read_bytes())
    assert set(df["index"]) == {"Nifty 50", "Nifty Bank", "India VIX"}
    n = df[df["index"] == "Nifty 50"].iloc[0]
    assert (n.open, n.close) == (25590.35, 25921.8)


def test_parse_participant_fixture():
    df = parse_participant(D, (FIX / "participant_20261211.csv").read_bytes())
    assert set(df.client_type) == {"Client", "DII", "FII", "Pro", "TOTAL"}
    fii = df[df.client_type == "FII"].iloc[0]
    assert fii.fut_idx_long == 48515 and fii.opt_idx_put_short == 758970
    assert df.fut_stk_short.dtype == "float64"


def test_trading_days_flags_saturday(tmp_path):
    dates = pd.to_datetime(["2026-12-10", "2026-12-11", "2026-12-12", "2026-12-14"])
    pd.DataFrame({"date": dates, "index": "Nifty 50", "open": 1.0, "high": 1.0, "low": 1.0,
                  "close": 1.0}).to_parquet(tmp_path / "index_daily.parquet")
    t = trading_days(tmp_path)
    assert t.special.tolist() == [False, False, True, False]
    assert t.loc["2026-12-11", "gap_days"] == 1 and t.loc["2026-12-12", "gap_days"] == 2


def test_parse_index_2012_name_s_and_p_cnx_nifty():
    # before 2013-02 NSE called the Nifty 50 "S&P CNX Nifty"; it was silently dropped
    df = parse_index(pd.Timestamp("2012-06-12").date(), (FIX / "index_20120612.csv").read_bytes())
    assert sorted(df["index"]) == ["Nifty 50", "Nifty Bank"]
