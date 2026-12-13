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
    fut, opt = parse_fo(d, raw("fo_new_20261211.zip"))
    r = fut[(fut.symbol == "NIFTY") & (fut.expiry == "2026-12-29")]
    assert len(r) == 1 and r.close.iloc[0] == 26016.70 and r["last"].iloc[0] == 26014.00
    assert set(fut.symbol) <= {"NIFTY", "BANKNIFTY"}
    assert set(opt.symbol) == {"NIFTY"} and opt.expiry.nunique() <= 2 and len(opt) > 0
    assert set(opt.opt_type) <= {"CE", "PE"}
    assert ((opt.strike / 25921.80 - 1).abs() <= 0.10).all()  # file's own UndrlygPric
    assert (opt.date == pd.Timestamp(d)).all()
    assert opt.underlying.notna().all()


def test_parse_fo_old_fixture():
    fut, opt = parse_fo(dt.date(2024, 6, 28), raw("fo_old_20240628.zip"))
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
    fut, opt = parse_fo(dt.date(2024, 6, 28), b.getvalue())
    assert fut.close.iloc[0] == 1.6 and len(opt) == 0


def test_parse_fo_garbage_is_none():
    assert parse_fo(dt.date(2026, 12, 11), b"<html>nope") is None
    assert parse_cm(dt.date(2026, 12, 11), b"<html>nope") is None


def test_parse_cm_new_and_old():
    for name, d in [("cm_new.zip", dt.date(2026, 12, 11)), ("cm_old.zip", dt.date(2024, 6, 28))]:
        cm = parse_cm(d, raw(name))
        assert 0 < len(cm) <= 200
        assert list(cm.columns) == [
            "date", "symbol", "open", "high", "low", "close", "prev_close", "turnover"]
        assert cm.prev_close.notna().all() and cm.symbol.is_unique
        assert cm.turnover.is_monotonic_decreasing


def _zip(csv):
    import io
    import zipfile
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("x.csv", csv)
    return b.getvalue()


NEW_HDR = ("TradDt,FinInstrmTp,TckrSymb,XpryDt,StrkPric,OptnTp,OpnPric,HghPric,LwPric,ClsPric,"
           "LastPric,UndrlygPric,SttlmPric,OpnIntrst,TtlTradgVol\n")


def test_new_format_future_close_is_settlement():
    csv = NEW_HDR + ("2026-12-11,IDF,NIFTY,2026-12-29,,,1,2,0.5,26000.0,26001,25990,26010.5,5,9\n"
                     "2026-12-11,IDF,NIFTY,2027-01-25,,,1,2,0.5,26100.0,26101,25990,0,5,9\n")
    fut, opt = parse_fo(dt.date(2026, 12, 11), _zip(csv))
    assert fut.close.tolist() == [26010.5, 26100.0]  # settlement; ClsPric only where it is 0
    assert fut.attrs["close_fallbacks"] == 1 and opt.empty


def test_option_band_uses_files_own_underlying():
    # underlying 20000: +-10% keeps 18100 and 21900, drops 17900 and 22100. No index needed.
    rows = "".join(f"2026-12-11,IDO,NIFTY,2026-12-15,{k},{t},1,2,0.5,{k / 100},1,20000,1,5,9\n"
                   for k in (17900, 18100, 21900, 22100) for t in ("CE", "PE"))
    fut, opt = parse_fo(dt.date(2026, 12, 11), _zip(NEW_HDR + rows))
    assert sorted(set(opt.strike)) == [18100.0, 21900.0]
    assert opt.loc[(opt.strike == 18100) & (opt.opt_type == "PE"), "close"].iloc[0] == 181.0


def test_old_format_band_uses_near_future_settlement():
    hdr = ("INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,"
           "CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI,TIMESTAMP\n")
    rows = ("FUTIDX,NIFTY,25-Jul-2024,0,XX,1,2,0.5,10010,10000,10,1,5,1,28-JUN-2024\n"
            "FUTIDX,NIFTY,29-Aug-2024,0,XX,1,2,0.5,30000,30000,10,1,5,1,28-JUN-2024\n"
            "OPTIDX,NIFTY,04-Jul-2024,10900,CE,1,2,0.5,5,5,10,1,5,1,28-JUN-2024\n"
            "OPTIDX,NIFTY,04-Jul-2024,11100,CE,1,2,0.5,5,5,10,1,5,1,28-JUN-2024\n")
    fut, opt = parse_fo(dt.date(2024, 6, 28), _zip(hdr + rows))
    assert opt.strike.tolist() == [10900.0]  # band around the near future's settlement 10000


def test_old_fo_two_digit_year_expiry():
    import datetime as dt

    raw = (FIX / "fo_old_20120514.zip").read_bytes()
    fut, opt = parse_fo(dt.date(2012, 5, 14), raw)
    assert pd.Timestamp("2012-05-31") in set(fut["expiry"])
    assert fut["expiry"].notna().all()


def test_participant_2012_uppercase_header():
    import datetime as dt

    from src.nse_parse import parse_participant

    df = parse_participant(dt.date(2012, 1, 2), (FIX / "participant_20120102.csv").read_bytes())
    row = df.set_index("client_type").loc["FII"]
    assert row["fut_idx_long"] == 55396 and row["fut_idx_short"] == 1387


def test_participant_with_shifted_labels_is_skipped_not_misread():
    from src.nse_parse import parse_participant

    df = parse_participant(dt.date(2013, 8, 22), (FIX / "participant_20130822.csv").read_bytes())
    assert df is not None and df.empty
    assert parse_participant(dt.date(2013, 8, 22), b"<html>Access Denied</html>") is None


def test_participant_without_header_row_uses_standard_columns():
    from src.nse_parse import parse_participant

    df = parse_participant(dt.date(2014, 2, 24), (FIX / "participant_20140224.csv").read_bytes())
    row = df.set_index("client_type").loc["FII"]
    assert row["fut_idx_long"] == 266471 and row["opt_idx_put_short"] == 190908
