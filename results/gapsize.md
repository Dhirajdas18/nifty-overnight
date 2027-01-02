# Overnight gap-size forecasts

Walk-forward, expanding window, refit every 20 sessions. Pinball in bp of price.
HAR: log(gap^2) on log mean gap^2 over 1/5/22 sessions; quantiles = exp(fit/2) x empirical quantiles of training standardized gaps.

## NIFTY

Scored on 1666 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1175 | 8.385 | 21.46 | 5.956 | 0.8894 |
| ('dev', 'egarch') | 1175 | 8.353 | 21.41 | 5.874 | 0.886 |
| ('dev', 'hist') | 1175 | 9.223 | 21.63 | 7.775 | 0.8749 |
| ('holdout', 'har') | 491 | 7.089 | 18.83 | 6.264 | 0.8982 |
| ('holdout', 'egarch') | 491 | 7.063 | 18.9 | 6.193 | 0.9104 |
| ('holdout', 'hist') | 491 | 7.461 | 18.83 | 7.368 | 0.9124 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.05267 | 0.7591 | 1175 |
| holdout | 0.007886 | 0.1309 | 491 |

## BANKNIFTY

Scored on 1666 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1175 | 10.32 | 27.94 | 8.307 | 0.886 |
| ('dev', 'egarch') | 1175 | 10.14 | 27.87 | 8.174 | 0.8911 |
| ('dev', 'hist') | 1175 | 11.65 | 28.07 | 10.55 | 0.8664 |
| ('holdout', 'har') | 491 | 7.627 | 20.54 | 6.851 | 0.9124 |
| ('holdout', 'egarch') | 491 | 7.627 | 20.67 | 6.964 | 0.9246 |
| ('holdout', 'hist') | 491 | 8.432 | 20.82 | 8.18 | 0.9348 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.1293 | 1.202 | 1175 |
| holdout | -0.0794 | -1.273 | 491 |
