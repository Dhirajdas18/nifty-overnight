# Overnight gap-size forecasts

Walk-forward, expanding window, refit every 20 sessions. Pinball in bp of price.
HAR: log(gap^2) on log mean gap^2 over 1/5/22 sessions; quantiles = exp(fit/2) x empirical quantiles of training standardized gaps.

## NIFTY

Scored on 1661 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1184 | 9.383 | 22.22 | 5.997 | 0.8877 |
| ('dev', 'egarch') | 1184 | 9.044 | 22.21 | 5.946 | 0.8834 |
| ('dev', 'hist') | 1184 | 10.42 | 22.38 | 7.836 | 0.8699 |
| ('holdout', 'har') | 477 | 7.209 | 19.08 | 6.349 | 0.8952 |
| ('holdout', 'egarch') | 477 | 7.183 | 19.15 | 6.264 | 0.9099 |
| ('holdout', 'hist') | 477 | 7.571 | 19.07 | 7.456 | 0.9099 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.1335 | 1.172 | 1184 |
| holdout | 0.01492 | 0.2388 | 477 |

## BANKNIFTY

Scored on 1661 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1184 | 11.37 | 28.8 | 8.366 | 0.8826 |
| ('dev', 'egarch') | 1184 | 10.81 | 28.75 | 8.252 | 0.8868 |
| ('dev', 'hist') | 1184 | 12.98 | 28.91 | 10.61 | 0.8623 |
| ('holdout', 'har') | 477 | 7.754 | 20.8 | 6.936 | 0.9119 |
| ('holdout', 'egarch') | 477 | 7.753 | 20.92 | 7.047 | 0.9224 |
| ('holdout', 'hist') | 477 | 8.545 | 21.06 | 8.251 | 0.9329 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.2423 | 1.487 | 1184 |
| holdout | -0.07961 | -1.249 | 477 |
