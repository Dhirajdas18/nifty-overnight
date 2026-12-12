import pandas as pd

UDIFF_START = pd.Timestamp("2024-07-08")
GIFT_START = pd.Timestamp("2023-07-03")
CAS_START = pd.Timestamp("2026-08-03")  # closing auction for F&O stocks
CAS_10MIN = pd.Timestamp("2026-12-07")  # auction 15:30-15:40, index F&O trade to 15:45


def regime_label(dates: pd.DatetimeIndex) -> pd.Series:
    d = pd.DatetimeIndex(dates)
    lab = pd.Series("pre_cas", index=d)
    lab[d >= CAS_START] = "cas_20min"
    lab[d >= CAS_10MIN] = "cas_10min"
    return lab
