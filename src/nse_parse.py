import io
import zipfile

import pandas as pd

from src.regimes import UDIFF_START

KEEP_INDICES = {"Nifty 50", "Nifty Bank", "India VIX"}
# names NSE used before 2015-11 (S&P CNX Nifty until 2013-02)
RENAMED = {"s&p cnx nifty": "Nifty 50", "cnx nifty": "Nifty 50", "cnx bank": "Nifty Bank"}
PART_COLS = ["fut_idx_long", "fut_idx_short", "fut_stk_long", "fut_stk_short",
             "opt_idx_call_long", "opt_idx_put_long", "opt_idx_call_short", "opt_idx_put_short"]


def url_index(d):
    return f"https://archives.nseindia.com/content/indices/ind_close_all_{d:%d%m%Y}.csv"


def parse_index(d, raw: bytes):
    text = raw.decode("utf-8", "replace")
    if not text.lstrip().lower().startswith("index name"):
        return None
    df = pd.read_csv(io.StringIO(text))
    df.columns = df.columns.str.strip()
    name = df["Index Name"].astype(str).str.strip()
    out = pd.DataFrame({"index": name.map(lambda s: RENAMED.get(s.lower(), s))})
    for k, c in [("open", "Open Index Value"), ("high", "High Index Value"),
                 ("low", "Low Index Value"), ("close", "Closing Index Value")]:
        out[k] = pd.to_numeric(df[c], errors="coerce")
    return out[out["index"].isin(KEEP_INDICES)].dropna(subset=["close"]).reset_index(drop=True)


def url_participant(d):
    return f"https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_{d:%d%m%Y}.csv"


_PART_HEADER = ["Future Index Long", "Future Index Short", "Future Stock Long",
                "Future Stock Short",
                "Option Index Call Long", "Option Index Put Long", "Option Index Call Short",
                "Option Index Put Short", "Option Stock Call Long", "Option Stock Put Long",
                "Option Stock Call Short", "Option Stock Put Short", "Total Long Contracts",
                "Total Short Contracts"]


def parse_participant(d, raw: bytes):
    lines = raw.decode("utf-8", "replace").splitlines()
    norm = [ln.lower().replace("_", " ") for ln in lines]
    head = next((i for i, ln in enumerate(norm)  # title optional; CLIENT_TYPE before ~2013
                 if ln.startswith("client type") and "future index long" in ln), None)
    if head is None:
        if any("future index long" in ln for ln in norm):  # NSE file with labels shifted
            return pd.DataFrame(columns=["client_type", *PART_COLS])  # (2013-08-22): skip day
        first = next((i for i, ln in enumerate(norm) if ln.startswith("client,")), None)
        if first is None or not any("participant wise" in ln for ln in norm[:first]):
            return None
        # header row missing (2014-02-24): rows keep the standard column order
        lines = ["Client Type," + ",".join(_PART_HEADER)] + lines[first:]
        head = 0
    df = pd.read_csv(io.StringIO("\n".join(lines[head:])))
    df.columns = (df.columns.str.strip().str.lower().str.replace("future", "fut")
                  .str.replace("option", "opt").str.replace("index", "idx")
                  .str.replace("stock", "stk").str.replace(" ", "_"))
    df["client_type"] = df["client_type"].astype(str).str.strip()
    df = df[df["client_type"].ne("") & df["client_type"].ne("nan")]
    for c in PART_COLS:  # float: some days publish fractional contract counts
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", "").str.strip(),
                              errors="coerce").astype("float64")
    return df[["client_type", *PART_COLS]].reset_index(drop=True)


FO_SYMBOLS = {"NIFTY", "BANKNIFTY"}
OPT_BAND = 0.10      # keep strikes within +-10% of the file's own Nifty underlying
OPT_EXPIRIES = 2
CM_TOP_N = 200
_BASE = "https://nsearchives.nseindia.com"
_NUM = ["open", "high", "low", "close", "last", "contracts", "oi"]
# source column per clean column: (new UDiFF, old)
_FO_COLS = {
    "symbol": ("TckrSymb", "SYMBOL"), "expiry": ("XpryDt", "EXPIRY_DT"),
    "strike": ("StrkPric", "STRIKE_PR"), "opt_type": ("OptnTp", "OPTION_TYP"),
    "open": ("OpnPric", "OPEN"), "high": ("HghPric", "HIGH"), "low": ("LwPric", "LOW"),
    "close": ("ClsPric", "CLOSE"), "last": ("LastPric", None),
    "contracts": ("TtlTradgVol", "CONTRACTS"), "oi": ("OpnIntrst", "OPEN_INT"),
    "underlying": ("UndrlygPric", None),
}


def _mon(d):
    return pd.Timestamp(d).strftime("%b").upper()


def _new(d):
    return pd.Timestamp(d) >= UDIFF_START


def url_fo(d):
    if _new(d):
        return f"{_BASE}/content/fo/BhavCopy_NSE_FO_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    m = _mon(d)
    return f"{_BASE}/content/historical/DERIVATIVES/{d:%Y}/{m}/fo{d:%d}{m}{d:%Y}bhav.csv.zip"


def url_cm(d):
    if _new(d):
        return f"{_BASE}/content/cm/BhavCopy_NSE_CM_0_0_0_{d:%Y%m%d}_F_0000.csv.zip"
    m = _mon(d)
    return f"{_BASE}/content/historical/EQUITIES/{d:%Y}/{m}/cm{d:%d}{m}{d:%Y}bhav.csv.zip"


def _read_zip_csv(raw: bytes):
    if not raw.startswith(b"PK"):
        return None
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        df = pd.read_csv(z.open(z.namelist()[0]), low_memory=False)
    df.columns = df.columns.astype(str).str.strip()
    return df  # extra "Unnamed" columns (trailing comma, re-written files) are never selected


def parse_fo(d, raw: bytes):
    """(futures, options) of NIFTY/BANKNIFTY from one F&O bhavcopy; None if not a zip CSV.

    Futures close = settlement price (half-hour VWAP): SttlmPric (new) / SETTLE_PR (old); falls
    back to ClsPric/CLOSE where that is blank or 0, counted in fut.attrs["close_fallbacks"].
    Options: NIFTY, nearest OPT_EXPIRIES live expiries, strikes within OPT_BAND of the file's own
    underlying (median UndrlygPric of NIFTY options, else the near NIFTY future's settlement)."""
    df = _read_zip_csv(raw)
    if df is None:
        return None
    new = _new(d)
    if new:
        fut_t, opt_t, fmt = "IDF", "IDO", "%Y-%m-%d"
        tp = df["FinInstrmTp"]
    else:
        fut_t, opt_t, fmt = "FUTIDX", "OPTIDX", "%d-%b-%Y"
        tp = df["INSTRUMENT"]
    tp = tp.astype(str).str.strip()
    sym = df[_FO_COLS["symbol"][0 if new else 1]].astype(str).str.strip()
    keep = sym.isin(FO_SYMBOLS) & tp.isin([fut_t, opt_t])
    out = pd.DataFrame({"date": pd.Timestamp(d).normalize()}, index=df.index)
    for k, cols in _FO_COLS.items():
        c = cols[0] if new else cols[1]
        out[k] = df[c] if c else float("nan")
    out["symbol"] = sym
    exp = pd.to_datetime(out["expiry"], format=fmt, errors="coerce")
    if fmt == "%d-%b-%Y":  # files before ~2013 write two-digit years: 31-May-12
        exp = exp.fillna(pd.to_datetime(out["expiry"], format="%d-%b-%y", errors="coerce"))
    if (exp.isna() & keep).any():  # other symbols and blank trailing rows are dropped anyway
        raise ValueError(f"unparsed expiry: {out.loc[exp.isna(), 'expiry'].iloc[0]}")
    out["expiry"] = exp
    for c in [*_NUM, "strike", "underlying"]:
        out[c] = pd.to_numeric(out[c], errors="coerce").astype("float64")
    # settlement is the half-hour VWAP; CLOSE/ClsPric of a future can differ from it
    settle = pd.to_numeric(df["SttlmPric" if new else "SETTLE_PR"], errors="coerce")
    is_fut = keep & (tp == fut_t)
    fallback = is_fut & ~(settle > 0)
    out["close"] = out["close"].where(~is_fut | fallback, settle)
    fut = out[is_fut].drop(columns=["strike", "opt_type", "underlying"]).reset_index(drop=True)
    fut.attrs["close_fallbacks"] = int(fallback.sum())
    opt = out[keep & (tp == opt_t) & (sym == "NIFTY")].copy()
    opt["opt_type"] = opt["opt_type"].astype(str).str.strip()
    live = sorted(opt.loc[opt["expiry"] >= out["date"].iloc[0], "expiry"].unique())
    opt = opt[opt["expiry"].isin(live[:OPT_EXPIRIES])]
    if len(opt):
        und = opt["underlying"][opt["underlying"] > 0].median()
        if not und > 0:
            nf = fut[(fut["symbol"] == "NIFTY") & (fut["close"] > 0)].sort_values("expiry")
            if nf.empty:
                raise ValueError(f"{d}: NIFTY options but no underlying price in the file")
            und = float(nf["close"].iloc[0])
        opt = opt[(opt["strike"] - und).abs() <= OPT_BAND * und]
    return fut, opt.reset_index(drop=True)


def parse_cm(d, raw: bytes):
    df = _read_zip_csv(raw)
    if df is None:
        return None
    if _new(d):
        df = df[df["FinInstrmTp"] == "STK"]
        m = {"TckrSymb": "symbol", "SctySrs": "series", "OpnPric": "open", "HghPric": "high",
             "LwPric": "low", "ClsPric": "close", "PrvsClsgPric": "prev_close",
             "TtlTrfVal": "turnover"}
    else:
        m = {"SYMBOL": "symbol", "SERIES": "series", "OPEN": "open", "HIGH": "high", "LOW": "low",
             "CLOSE": "close", "PREVCLOSE": "prev_close", "TOTTRDVAL": "turnover"}
    out = df[list(m)].rename(columns=m)
    out = out[out["series"].astype(str).str.strip() == "EQ"].drop(columns="series")
    out["symbol"] = out["symbol"].astype(str).str.strip()
    for c in out.columns[1:]:
        out[c] = pd.to_numeric(out[c], errors="coerce").astype("float64")
    out = out.nlargest(CM_TOP_N, "turnover")
    out.insert(0, "date", pd.Timestamp(d).normalize())
    return out.reset_index(drop=True)
