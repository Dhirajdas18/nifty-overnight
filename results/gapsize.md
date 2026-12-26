# Overnight gap-size forecasts

Walk-forward, expanding window, refit every 20 sessions. Pinball in bp of price.
HAR: log(gap^2) on log mean gap^2 over 1/5/22 sessions; quantiles = exp(fit/2) x empirical quantiles of training standardized gaps.

## NIFTY

Scored on 1664 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1178 | 8.868 | 21.83 | 6.024 | 0.8871 |
| ('dev', 'egarch') | 1178 | 8.619 | 21.8 | 5.933 | 0.8854 |
| ('dev', 'hist') | 1178 | 9.825 | 22 | 7.816 | 0.8727 |
| ('holdout', 'har') | 486 | 7.135 | 18.95 | 6.302 | 0.8971 |
| ('holdout', 'egarch') | 486 | 7.111 | 19.02 | 6.222 | 0.9095 |
| ('holdout', 'hist') | 486 | 7.499 | 18.94 | 7.399 | 0.9115 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.1242 | 1.222 | 1178 |
| holdout | 0.01279 | 0.2097 | 486 |

## BANKNIFTY

Scored on 1664 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1178 | 10.78 | 28.35 | 8.372 | 0.8846 |
| ('dev', 'egarch') | 1178 | 10.32 | 28.28 | 8.216 | 0.8896 |
| ('dev', 'hist') | 1178 | 12.28 | 28.47 | 10.59 | 0.8642 |
| ('holdout', 'har') | 486 | 7.672 | 20.61 | 6.886 | 0.9136 |
| ('holdout', 'egarch') | 486 | 7.676 | 20.74 | 6.995 | 0.9239 |
| ('holdout', 'hist') | 486 | 8.472 | 20.89 | 8.204 | 0.9342 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.229 | 1.52 | 1178 |
| holdout | -0.08005 | -1.263 | 486 |
