# Overnight gap-size forecasts

Walk-forward, expanding window, refit every 20 sessions. Pinball in bp of price.
HAR: log(gap^2) on log mean gap^2 over 1/5/22 sessions; quantiles = exp(fit/2) x empirical quantiles of training standardized gaps.

## NIFTY

Scored on 1661 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1184 | 9.428 | 22.22 | 5.982 | 0.891 |
| ('dev', 'egarch') | 1184 | 9.078 | 22.21 | 5.967 | 0.8843 |
| ('dev', 'hist') | 1184 | 10.47 | 22.36 | 7.846 | 0.8682 |
| ('holdout', 'har') | 477 | 7.228 | 19.15 | 6.329 | 0.8889 |
| ('holdout', 'egarch') | 477 | 7.182 | 19.2 | 6.272 | 0.9099 |
| ('holdout', 'hist') | 477 | 7.572 | 19.12 | 7.458 | 0.9078 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.1255 | 1.134 | 1184 |
| holdout | 0.01627 | 0.2707 | 477 |

## BANKNIFTY

Scored on 1661 common rows (every model present), split by target date. EGARCH: 0/84 fits failed, 0 forecast failures; first error: None.

|  | n | pinball_q05_bp | pinball_q50_bp | pinball_q95_bp | band_coverage |
| --- | --- | --- | --- | --- | --- |
| ('dev', 'har') | 1184 | 11.36 | 28.81 | 8.431 | 0.8877 |
| ('dev', 'egarch') | 1184 | 10.79 | 28.76 | 8.346 | 0.8885 |
| ('dev', 'hist') | 1184 | 12.94 | 28.91 | 10.6 | 0.8733 |
| ('holdout', 'har') | 477 | 7.773 | 20.79 | 6.931 | 0.9119 |
| ('holdout', 'egarch') | 477 | 7.762 | 20.93 | 7.035 | 0.9245 |
| ('holdout', 'hist') | 477 | 8.572 | 21.08 | 8.257 | 0.9329 |

HAR minus EGARCH pinball (mean over taus, bp; paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | 0.2356 | 1.407 | 1184 |
| holdout | -0.07777 | -1.251 | 477 |
