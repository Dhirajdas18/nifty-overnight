# Overnight drift via index futures

Buy nearest contract (expiry strictly after t) at close t, sell at next session open.
Futures close = settlement (last-half-hour VWAP); `last` exists from 2024-07-08.
Nights next to a special session (weekend or Muhurat) or into a session with no index row are dropped.
Dev < 2025-01-01, holdout >= 2025-01-01, by the date the return happens. Signal thresholds 0.55/0.45 fixed.

## NIFTY

Nights: 3380, 2013-02-07 to 2026-12-10. Dropped by the calendar rule: 22 next to a special session, 778 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3380 | 2.614 | 2.242 | 0.06083 | 0.6563 | -0.3339 |
| ('dev', 'long gross (entry close)') | 2902 | 3.308 | 2.535 | 0.07867 | 0.8151 | -0.3339 |
| ('holdout', 'long gross (entry close)') | 478 | -1.598 | -0.7278 | -0.04211 | -0.4579 | -0.1234 |
| ('all', 'long net (entry close)') | 3380 | -1.424 | -1.218 | -0.03882 | -0.3574 | -0.5049 |
| ('dev', 'long net (entry close)') | 2902 | -0.4536 | -0.3475 | -0.01592 | -0.1118 | -0.4522 |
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
| dev | -8.834 | -15.5 | 2891 |
| holdout | -3.637 | -3.892 | 478 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1349 | -3.325 | -2.583 | -0.08126 | -1.048 | -0.391 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 871 | -1.086 | -0.7055 | -0.02902 | -0.3583 | -0.1746 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 478 | -7.404 | -3.327 | -0.1696 | -2.175 | -0.2955 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 2.437e-05 | 0.6847 | 871 | 0.6241 |
| holdout | -8.899e-06 | -0.1718 | 478 | -0.4809 |

Long net by year:

| year | n | bp_per_night | NW_t |
| --- | --- | --- | --- |
| 2013 | 219 | 1.866 | 0.5378 |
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
| pre_cas | 3291 | -1.247 |

## BANKNIFTY

Nights: 3378, 2013-02-07 to 2026-12-10. Dropped by the calendar rule: 22 next to a special session, 778 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3378 | 4.111 | 3.016 | 0.09751 | 0.8322 | -0.316 |
| ('dev', 'long gross (entry close)') | 2901 | 4.802 | 3.127 | 0.1154 | 0.9369 | -0.316 |
| ('holdout', 'long gross (entry close)') | 477 | -0.08888 | -0.03827 | -0.006101 | -0.02453 | -0.1056 |
| ('all', 'long net (entry close)') | 3378 | 0.07303 | 0.05346 | -0.005514 | 0.01478 | -0.4795 |
| ('dev', 'long net (entry close)') | 2901 | 1.04 | 0.6773 | 0.01767 | 0.2029 | -0.4156 |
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
| dev | -6.817 | -10.61 | 2891 |
| holdout | 0.2722 | 0.2306 | 477 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1347 | -2.117 | -1.415 | -0.05428 | -0.5908 | -0.2709 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 870 | -1.368 | -0.697 | -0.03708 | -0.3657 | -0.1352 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 477 | -3.483 | -1.593 | -0.08498 | -1.062 | -0.1824 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 7.53e-05 | 1.53 | 870 | 1.43 |
| holdout | 0.0002326 | 2.101 | 477 | 1.563 |

Long net by year:

| year | n | bp_per_night | NW_t |
| --- | --- | --- | --- |
| 2013 | 219 | 0.5006 | 0.07274 |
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
| pre_cas | 3289 | 0.2623 |

## Deflated Sharpe, dev only

n_trials = 4: the distinct strategies tested here (NIFTY always-long, NIFTY signal-timed (diagnostic), BANKNIFTY always-long, BANKNIFTY signal-timed (diagnostic)); gross/net and entry-close/entry-last versions of one rule count once. Net, entry close. The signal-timed rows are diagnostic (not tradable before 2026-12-07).

| strategy | n_dev | sharpe_per_night | deflated_sharpe_prob |
| --- | --- | --- | --- |
| NIFTY always-long | 2902 | -0.007157 | 0.08475 |
| NIFTY signal-timed (diagnostic) | 871 | -0.02287 | 0.1133 |
| BANKNIFTY always-long | 2901 | 0.013 | 0.3939 |
| BANKNIFTY signal-timed (diagnostic) | 870 | -0.02336 | 0.111 |
