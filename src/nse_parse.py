import io

import pandas as pd

KEEP_INDICES = {"Nifty 50", "Nifty Bank", "India VIX"}
RENAMED = {"cnx nifty": "Nifty 50", "cnx bank": "Nifty Bank"}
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


def parse_participant(d, raw: bytes):
    lines = raw.decode("utf-8", "replace").splitlines()
    head = next((i for i, ln in enumerate(lines) if "Client Type" in ln), None)  # title optional
    if head is None:
        return None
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
