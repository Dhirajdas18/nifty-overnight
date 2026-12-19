# Overnight gap-size forecasts

Walk-forward, expanding window, refit every 20 sessions. Pinball in bp of price.
HAR: log(gap^2) on log mean gap^2 over 1/5/22 sessions; quantiles = exp(fit/2) x empirical quantiles of training standardized gaps.

## NIFTY

Scored on 1663 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1181 | 9.208 | 22.13 | 6.007 | 0.8865 |
| ('dev', 'egarch') | 1181 | 8.864 | 22.12 | 5.941 | 0.884 |
| ('dev', 'hist') | 1181 | 10.25 | 22.28 | 7.838 | 0.8704 |
| ('holdout', 'har') | 482 | 7.167 | 19.03 | 6.324 | 0.8963 |
| ('holdout', 'egarch') | 482 | 7.145 | 19.09 | 6.241 | 0.9108 |
| ('holdout', 'hist') | 482 | 7.533 | 19.01 | 7.422 | 0.9108 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.1395 | 1.228 | 1181 |
| holdout | 0.01492 | 0.2416 | 482 |

## BANKNIFTY

Scored on 1663 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1181 | 11.14 | 28.68 | 8.359 | 0.8831 |
| ('dev', 'egarch') | 1181 | 10.57 | 28.63 | 8.236 | 0.8882 |
| ('dev', 'hist') | 1181 | 12.74 | 28.78 | 10.61 | 0.8628 |
| ('holdout', 'har') | 482 | 7.711 | 20.69 | 6.909 | 0.9129 |
| ('holdout', 'egarch') | 482 | 7.711 | 20.81 | 7.018 | 0.9232 |
| ('holdout', 'hist') | 482 | 8.507 | 20.95 | 8.222 | 0.9336 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.2491 | 1.518 | 1181 |
| holdout | -0.07842 | -1.228 | 482 |
