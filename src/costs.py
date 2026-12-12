from functools import cache
from pathlib import Path
from typing import Literal

import pandas as pd

SCHEDULE = Path(__file__).parent / "cost_schedule.csv"


@cache
def schedule() -> pd.DataFrame:
    s = pd.read_csv(SCHEDULE, parse_dates=["start"])
    return s.sort_values("start")


def rate_in_force(date, instrument: str, component: str, side: str) -> float:
    """Rate of one component on one side (buy/sell) of a trade on `date`; 0 if none."""
    s = schedule()
    s = s[(s.instrument == instrument) & (s.component == component)
          & s.side.isin([side, "both"]) & (s.start <= pd.Timestamp(date))]
    return float(s.iloc[-1].rate) if len(s) else 0.0


def round_trip(buy_date, sell_date, instrument: Literal["fut", "opt"]) -> float:
    """Statutory cost of buy + sell as a fraction of notional (fut) or premium (opt).
    Each leg pays the rate in force on its own date. Brokerage and slippage excluded."""
    total = 0.0
    for side, date in (("buy", buy_date), ("sell", sell_date)):
        r = {c: rate_in_force(date, instrument, c, side)
             for c in ("stt", "stamp", "txn", "sebi", "gst")}
        charges = r["txn"] + r["sebi"]
        total += r["stt"] + r["stamp"] + charges + r["gst"] * charges
    return total
