# Overnight drift via index futures

Buy nearest contract (expiry strictly after t) at close t, sell at next session open.
Futures close = settlement (last-half-hour VWAP); `last` exists from 2024-07-08.
Nights next to a special session (weekend or Muhurat) or into a session with no index row are dropped.
Dev < 2025-01-01, holdout >= 2025-01-01, by the date the return happens. Signal thresholds 0.55/0.45 fixed.

## NIFTY

Nights: 3619, 2012-02-17 to 2026-12-10. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3619 | 2.588 | 2.338 | 0.06031 | 0.656 | -0.3339 |
| ('dev', 'long gross (entry close)') | 3141 | 3.225 | 2.628 | 0.0767 | 0.8043 | -0.3339 |
| ('holdout', 'long gross (entry close)') | 478 | -1.598 | -0.7278 | -0.04211 | -0.4579 | -0.1234 |
| ('all', 'long net (entry close)') | 3619 | -1.474 | -1.327 | -0.03993 | -0.3733 | -0.5049 |
| ('dev', 'long net (entry close)') | 3141 | -0.5846 | -0.4762 | -0.01897 | -0.1458 | -0.4522 |
| ('holdout', 'long net (entry close)') | 478 | -7.315 | -3.333 | -0.168 | -2.097 | -0.2977 |
| ('all', 'long gross (entry last, >=UDIFF)') | 596 | -1.566 | -0.8422 | -0.0408 | -0.4853 | -0.1429 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | 0.9485 | 0.2908 | 0.02228 | 0.4503 | -0.02722 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 478 | -2.187 | -1.012 | -0.05582 | -0.6341 | -0.1405 |
| ('all', 'long net (entry last, >=UDIFF)') | 596 | -6.999 | -3.749 | -0.1608 | -2.168 | -0.3515 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -3.332 | -1.018 | -0.08002 | -1.58 | -0.04421 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 478 | -7.904 | -3.652 | -0.1799 | -2.292 | -0.3157 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -8.467 | -15.3 | 3130 |
| holdout | -3.637 | -3.892 | 478 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1442 | -2.821 | -2.264 | -0.06972 | -0.8742 | -0.3942 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 964 | -0.5066 | -0.3458 | -0.01521 | -0.1619 | -0.1738 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 478 | -7.488 | -3.387 | -0.1713 | -2.203 | -0.297 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 2.076e-05 | 0.6446 | 964 | 0.6614 |
| holdout | -1.725e-05 | -0.3554 | 478 | -0.6366 |

Long net by year:

| year | n | bp_per_night | NW_t |
| --- | --- | --- | --- |
| 2012 | 212 | -2.845 | -0.7581 |
| 2013 | 246 | 2 | 0.6431 |
| 2014 | 239 | 0.6013 | 0.1163 |
| 2015 | 237 | 1.905 | 0.5029 |
| 2016 | 245 | -1.933 | -0.473 |
| 2017 | 246 | 2.978 | 1.513 |
| 2018 | 244 | -4.219 | -1.271 |
| 2019 | 244 | -2.236 | -0.808 |
| 2020 | 250 | -2.092 | -0.235 |
| 2021 | 244 | 3.548 | 1.358 |
| 2022 | 246 | -5.908 | -1.372 |
| 2023 | 245 | 0.7368 | 0.3859 |
| 2024 | 244 | -0.8489 | -0.3652 |
| 2025 | 246 | -3.882 | -1.56 |
| 2026 | 231 | -10.43 | -2.883 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 4 | -22.58 |
| cas_20min | 85 | -7.294 |
| pre_cas | 3530 | -1.31 |

## BANKNIFTY

Nights: 3617, 2012-02-17 to 2026-12-10. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3617 | 4.341 | 3.332 | 0.1039 | 0.8873 | -0.316 |
| ('dev', 'long gross (entry close)') | 3140 | 5.014 | 3.45 | 0.1216 | 0.9914 | -0.316 |
| ('holdout', 'long gross (entry close)') | 477 | -0.08888 | -0.03827 | -0.006101 | -0.02453 | -0.1056 |
| ('all', 'long net (entry close)') | 3617 | 0.2797 | 0.2143 | -0.0003499 | 0.05714 | -0.4795 |
| ('dev', 'long net (entry close)') | 3140 | 1.205 | 0.8287 | 0.02198 | 0.2381 | -0.4156 |
| ('holdout', 'long net (entry close)') | 477 | -5.809 | -2.508 | -0.1365 | -1.604 | -0.2578 |
| ('all', 'long gross (entry last, >=UDIFF)') | 595 | -0.3321 | -0.1659 | -0.01154 | -0.09781 | -0.1214 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | -0.4568 | -0.1185 | -0.01299 | -0.1845 | -0.03762 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 477 | -0.3012 | -0.1306 | -0.0112 | -0.08393 | -0.1214 |
| ('all', 'long net (entry last, >=UDIFF)') | 595 | -5.767 | -2.881 | -0.1351 | -1.699 | -0.3081 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -4.738 | -1.227 | -0.1118 | -1.913 | -0.05343 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 477 | -6.021 | -2.612 | -0.1409 | -1.678 | -0.2686 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -6.533 | -10.26 | 3129 |
| holdout | 0.2722 | 0.2306 | 477 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1440 | -2.424 | -1.639 | -0.0616 | -0.6431 | -0.3435 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 963 | -1.566 | -0.8366 | -0.04202 | -0.3966 | -0.1984 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 477 | -4.156 | -1.785 | -0.1002 | -1.229 | -0.185 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 3.428e-05 | 0.6008 | 963 | 0.4893 |
| holdout | 0.0001653 | 1.735 | 477 | 1.252 |

Long net by year:

| year | n | bp_per_night | NW_t |
| --- | --- | --- | --- |
| 2012 | 212 | 3.017 | 0.6375 |
| 2013 | 246 | 0.9547 | 0.1556 |
| 2014 | 239 | 8.941 | 2.253 |
| 2015 | 237 | 6.418 | 1.299 |
| 2016 | 245 | 0.5185 | 0.1124 |
| 2017 | 246 | 7.548 | 2.716 |
| 2018 | 244 | -7.926 | -2.009 |
| 2019 | 244 | 2.935 | 0.9028 |
| 2020 | 250 | 0.4116 | 0.04085 |
| 2021 | 244 | 0.6962 | 0.1739 |
| 2022 | 246 | -5.256 | -0.9727 |
| 2023 | 245 | 0.2181 | 0.09629 |
| 2024 | 243 | -2.277 | -0.7957 |
| 2025 | 245 | -3.619 | -1.359 |
| 2026 | 231 | -8.14 | -2.125 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 4 | -17.08 |
| cas_20min | 85 | -6.444 |
| pre_cas | 3528 | 0.4613 |

## Deflated Sharpe, dev only

n_trials = 4: the distinct strategies tested here (NIFTY always-long, NIFTY signal-timed (diagnostic), BANKNIFTY always-long, BANKNIFTY signal-timed (diagnostic)); gross/net and entry-close/entry-last versions of one rule count once. Net, entry close. The signal-timed rows are diagnostic (not tradable before 2026-12-07).

| strategy | n_dev | sharpe_per_night | deflated_sharpe_prob |
| --- | --- | --- | --- |
| NIFTY always-long | 3141 | -0.009329 | 0.062 |
| NIFTY signal-timed (diagnostic) | 964 | -0.01036 | 0.1916 |
| BANKNIFTY always-long | 3140 | 0.01524 | 0.4458 |
| BANKNIFTY signal-timed (diagnostic) | 963 | -0.02538 | 0.08983 |
