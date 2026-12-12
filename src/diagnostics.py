import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox, het_arch
from statsmodels.tsa.stattools import adfuller


def run_diagnostics(df: pd.DataFrame) -> pd.DataFrame:
    y = df["target_gap"].dropna()
    rows = []

    adf = adfuller(y, autolag="AIC")
    rows.append(("ADF_statistic", adf[0]))
    rows.append(("ADF_pvalue", adf[1]))

    for lag in [5, 10, 20]:
        lb = acorr_ljungbox(y, lags=[lag], return_df=True)
        rows.append((f"LjungBox_return_pvalue_lag_{lag}", lb["lb_pvalue"].iloc[0]))

    sq = y ** 2
    for lag in [5, 10, 20]:
        lb = acorr_ljungbox(sq, lags=[lag], return_df=True)
        rows.append((f"LjungBox_squared_pvalue_lag_{lag}", lb["lb_pvalue"].iloc[0]))

    arch_stat, arch_p, _, _ = het_arch(y, nlags=10)
    rows.extend([
        ("ARCH_LM_statistic", arch_stat),
        ("ARCH_LM_pvalue", arch_p),
        ("mean", y.mean()),
        ("std", y.std()),
        ("skewness", y.skew()),
        ("excess_kurtosis", y.kurtosis()),
        ("observations", len(y)),
    ])
    return pd.DataFrame(rows, columns=["diagnostic", "value"])
