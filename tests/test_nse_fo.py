import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

from src.nse_parse import parse_cm, parse_fo, url_cm, url_fo

FIX = Path(__file__).parent / "fixtures"


def raw(name):
    return (FIX / name).read_bytes()


def test_urls_switch_at_udiff_start():
    assert url_fo(dt.date(2026, 12, 11)).endswith("BhavCopy_NSE_FO_0_0_0_20261211_F_0000.csv.zip")
    assert url_fo(dt.date(2024, 6, 28)).endswith("DERIVATIVES/2024/JUN/fo28JUN2024bhav.csv.zip")
    assert url_cm(dt.date(2026, 12, 11)).endswith("BhavCopy_NSE_CM_0_0_0_20261211_F_0000.csv.zip")
    assert url_cm(dt.date(2024, 6, 28)).endswith("EQUITIES/2024/JUN/cm28JUN2024bhav.csv.zip")


def test_parse_fo_new_fixture():
    d = dt.date(2026, 12, 11)
    fut, opt = parse_fo(d, raw("fo_new_20261211.zip"), 25921.80)
    r = fut[(fut.symbol == "NIFTY") & (fut.expiry == "2026-12-29")]
    assert len(r) == 1 and r.close.iloc[0] == 26016.70 and r["last"].iloc[0] == 26014.00
    assert set(fut.symbol) <= {"NIFTY", "BANKNIFTY"}
    assert set(opt.symbol) == {"NIFTY"} and opt.expiry.nunique() <= 2 and len(opt) > 0
    assert set(opt.opt_type) <= {"CE", "PE"}
    assert ((opt.strike / 25921.80 - 1).abs() <= 0.05).all()
    assert (opt.date == pd.Timestamp(d)).all()
    assert opt.underlying.notna().all()
    assert len(parse_fo(d, raw("fo_new_20261211.zip"), 1000.0)[1]) == 0  # band filter bites


def test_parse_fo_old_fixture():
    fut, opt = parse_fo(dt.date(2024, 6, 28), raw("fo_old_20240628.zip"), 24100.0)
    r = fut[(fut.symbol == "NIFTY") & (fut.expiry == "2024-07-25")]
    assert len(r) == 1 and r.close.iloc[0] == 24132.25 and np.isnan(r["last"].iloc[0])
    assert set(opt.symbol) == {"NIFTY"} and opt.expiry.nunique() <= 2 and len(opt) > 0
    assert opt.underlying.isna().all()


def test_parse_fo_old_trailing_comma_column():
    # real old files end every row with a comma: header gets an empty-named column
    import io
    import zipfile
    csv = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,"
           "CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP,\n"
           "FUTIDX,NIFTY,25-Jul-2024,0,XX,1,2,0.5,1.5,1.6,10,1,5,1,28-JUN-2024,\n")
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", csv)
    fut, opt = parse_fo(dt.date(2024, 6, 28), b.getvalue(), 24000.0)
    assert fut.close.iloc[0] == 1.6 and len(opt) == 0


def test_parse_fo_garbage_is_none():
    assert parse_fo(dt.date(2026, 12, 11), b"<html>nope", 1.0) is None
    assert parse_cm(dt.date(2026, 12, 11), b"<html>nope") is None


def test_parse_cm_new_and_old():
    for name, d in [("cm_new.zip", dt.date(2026, 12, 11)), ("cm_old.zip", dt.date(2024, 6, 28))]:
        cm = parse_cm(d, raw(name))
        assert 0 < len(cm) <= 200
        assert list(cm.columns) == [
            "date", "symbol", "open", "high", "low", "close", "prev_close", "turnover"]
        assert cm.prev_close.notna().all() and cm.symbol.is_unique
        assert cm.turnover.is_monotonic_decreasing
