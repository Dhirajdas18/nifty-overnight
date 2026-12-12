import pandas as pd

from src.nseix_parse import gift_night_ret, parse_gift, url_gift

from .conftest import FIX


def test_url_gift():
    d = pd.Timestamp("2026-12-11")
    assert url_gift(d, 1).endswith("G_T_Bhavcopy_FO_111226.CSV")
    assert url_gift(d, 2).endswith("G_T1_Bhavcopy_FO_111226.CSV")


def test_parse_gift_session2_2023():
    df = parse_gift(None, (FIX / "nseix_T1_030723.csv").read_bytes(), 2)
    r = df.iloc[0]
    assert len(df) == 1 and r.session == 2
    assert r.expiry == pd.Timestamp("2023-07-27") and r.close == 19439 and r.open == 19278.5


def test_parse_gift_skips_untraded():
    raw = b"CONTRACT_D,OPEN_PRICE,HIGH_PRICE,LOW_PRICE,CLOSE_PRIC,SETTLEMENT,TRD_NO_CON\n" \
          b"FUTIDXNIFTYIT27-JUL-2023,9,9,9,9,9,9\n" \
          b"FUTIDXNIFTY27-JUL-2023,0,0,0,,1,0\nFUTIDXNIFTY31-AUG-2023,5,6,4,,1,3\n"
    out = parse_gift(None, raw, 1)
    assert out.expiry.tolist() == [pd.Timestamp("2023-08-31")] and out.close.isna().all()
    assert parse_gift(None, b"<html>Access Denied</html>", 1) is None


def test_gift_night_ret_nan_when_missing():
    t = pd.to_datetime(["2026-12-10", "2026-12-11", "2026-12-14"])
    g = pd.DataFrame({"date": [t[0], t[0], t[1]], "session": [1, 2, 1],
                      "close": [100.0, 101.0, 100.0], "expiry": t[0]})
    r = gift_night_ret(g, pd.DatetimeIndex(t))
    assert abs(r[t[0]] - 0.00995033) < 1e-6
    assert r[t[1:]].isna().all()


def test_gift_night_ret_nan_on_roll_day_and_bad_close():
    t = pd.to_datetime(["2026-12-10", "2026-12-11"])
    g = pd.DataFrame({"date": [t[0], t[0], t[1], t[1]], "session": [1, 2, 1, 2],
                      "close": [100.0, 101.0, 100.0, 0.0],
                      "expiry": [t[0], t[0] + pd.Timedelta(days=30), t[0], t[0]]})
    assert gift_night_ret(g, pd.DatetimeIndex(t)).isna().all()


def test_parse_gift_recognised_file_without_nifty_is_empty():
    raw = ("\ufeffCONTRACT_D,OPEN_PRICE,HIGH_PRICE,LOW_PRICE,CLOSE_PRIC,SETTLEMENT,TRD_NO_CON\n"
           "FUTCOMGOLD27-JUL-2023,0,0,0,,1,0\n")
    out = parse_gift(None, raw.encode("utf-8"), 1)
    assert out is not None and out.empty and "close" in out.columns
