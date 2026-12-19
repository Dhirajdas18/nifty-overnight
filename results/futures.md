# Overnight drift via index futures

Buy nearest contract (expiry strictly after t) at close t, sell at next session open.
Futures close = settlement (last-half-hour VWAP); `last` exists from 2024-07-08.
Nights next to a special session (weekend or Muhurat) or into a session with no index row are dropped.
Dev < 2025-01-01, holdout >= 2025-01-01, by the date the return happens. Signal thresholds 0.55/0.45 fixed.

## NIFTY

Nights: 3624, 2012-02-17 to 2026-12-17. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3624 | 2.599 | 2.351 | 0.06059 | 0.659 | -0.3339 |
| ('dev', 'long gross (entry close)') | 3141 | 3.225 | 2.628 | 0.0767 | 0.8043 | -0.3339 |
| ('holdout', 'long gross (entry close)') | 483 | -1.475 | -0.6794 | -0.03922 | -0.4238 | -0.1234 |
| ('all', 'long net (entry close)') | 3624 | -1.468 | -1.324 | -0.03979 | -0.3721 | -0.5049 |
| ('dev', 'long net (entry close)') | 3141 | -0.5846 | -0.4762 | -0.01897 | -0.1458 | -0.4522 |
| ('holdout', 'long net (entry close)') | 483 | -7.213 | -3.323 | -0.1659 | -2.073 | -0.2977 |
| ('all', 'long gross (entry last, >=UDIFF)') | 601 | -1.488 | -0.8072 | -0.03897 | -0.4619 | -0.1429 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | 0.9485 | 0.2908 | 0.02228 | 0.4503 | -0.02722 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 483 | -2.083 | -0.9742 | -0.05343 | -0.6057 | -0.1405 |
| ('all', 'long net (entry last, >=UDIFF)') | 601 | -6.939 | -3.75 | -0.1597 | -2.153 | -0.3515 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -3.332 | -1.018 | -0.08002 | -1.58 | -0.04421 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 483 | -7.821 | -3.653 | -0.1783 | -2.274 | -0.3157 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -8.467 | -15.3 | 3130 |
| holdout | -3.511 | -3.751 | 483 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1444 | -2.817 | -2.266 | -0.06969 | -0.8736 | -0.3942 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 961 | -0.5217 | -0.355 | -0.01559 | -0.1668 | -0.1738 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 483 | -7.383 | -3.378 | -0.1693 | -2.177 | -0.297 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 2.083e-05 | 0.6446 | 961 | 0.6611 |
| holdout | -1.707e-05 | -0.3554 | 483 | -0.6333 |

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
| 2026 | 236 | -10.15 | -2.869 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 9 | -8.583 |
| cas_20min | 85 | -7.294 |
| pre_cas | 3530 | -1.31 |

## BANKNIFTY

Nights: 3622, 2012-02-17 to 2026-12-17. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3622 | 4.337 | 3.334 | 0.1038 | 0.8869 | -0.316 |
| ('dev', 'long gross (entry close)') | 3140 | 5.014 | 3.45 | 0.1216 | 0.9914 | -0.316 |
| ('holdout', 'long gross (entry close)') | 482 | -0.07553 | -0.03286 | -0.005749 | -0.02093 | -0.1056 |
| ('all', 'long net (entry close)') | 3622 | 0.2704 | 0.2074 | -0.000568 | 0.05528 | -0.4795 |
| ('dev', 'long net (entry close)') | 3140 | 1.205 | 0.8287 | 0.02198 | 0.2381 | -0.4156 |
| ('holdout', 'long net (entry close)') | 482 | -5.815 | -2.537 | -0.1367 | -1.612 | -0.2578 |
| ('all', 'long gross (entry last, >=UDIFF)') | 600 | -0.3002 | -0.1513 | -0.01075 | -0.08871 | -0.1214 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | -0.4568 | -0.1185 | -0.01299 | -0.1845 | -0.03762 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 482 | -0.2619 | -0.1148 | -0.01022 | -0.07328 | -0.1214 |
| ('all', 'long net (entry last, >=UDIFF)') | 600 | -5.753 | -2.899 | -0.1348 | -1.7 | -0.3081 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -4.738 | -1.227 | -0.1118 | -1.913 | -0.05343 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 482 | -6.002 | -2.631 | -0.1405 | -1.68 | -0.2686 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -6.533 | -10.26 | 3129 |
| holdout | 0.2989 | 0.2555 | 482 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1442 | -2.678 | -1.776 | -0.06754 | -0.7052 | -0.3638 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 960 | -1.521 | -0.7977 | -0.04104 | -0.3841 | -0.187 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 482 | -4.981 | -2.09 | -0.1185 | -1.443 | -0.2187 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 4.586e-05 | 0.7825 | 960 | 0.7126 |
| holdout | 8.339e-05 | 0.7855 | 482 | 0.4671 |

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
| 2026 | 236 | -8.104 | -2.161 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 9 | -11.17 |
| cas_20min | 85 | -6.444 |
| pre_cas | 3528 | 0.4613 |

## Deflated Sharpe, dev only

n_trials = 4: the distinct strategies tested here (NIFTY always-long, NIFTY signal-timed (diagnostic), BANKNIFTY always-long, BANKNIFTY signal-timed (diagnostic)); gross/net and entry-close/entry-last versions of one rule count once. Net, entry close. The signal-timed rows are diagnostic (not tradable before 2026-12-07).

| strategy | n_dev | sharpe_per_night | deflated_sharpe_prob |
| --- | --- | --- | --- |
| NIFTY always-long | 3141 | -0.009329 | 0.06396 |
| NIFTY signal-timed (diagnostic) | 961 | -0.01066 | 0.1917 |
| BANKNIFTY always-long | 3140 | 0.01524 | 0.452 |
| BANKNIFTY signal-timed (diagnostic) | 960 | -0.02457 | 0.09585 |
