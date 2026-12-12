from datetime import date
from pathlib import Path

import pandas as pd

CLEAN = Path("data/clean")
RESULTS = Path("results")
HOLDOUT_START = pd.Timestamp("2025-01-01")
NSE_START = date(2010, 1, 1)
UA = "quant-research/0.1 (personal research)"
PAUSE = 0.5

# per-side slippage: fraction of notional (fut) or of premium (opt)
SLIPPAGE = {"fut": 0.0001, "opt": 0.005}

# feature-set experiments (keys of src.features_extra.FEATURES); fixed before any holdout number
FEATURE_SETS = {"base": [], "asia": ["asia"], "calendar": ["calendar"], "fii": ["fii"],
                "us": ["us"], "adr": ["adr"], "gift": ["gift"]}
