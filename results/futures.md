# Overnight drift via index futures

Buy nearest contract (expiry strictly after t) at close t, sell at next session open.
Futures close = settlement (last-half-hour VWAP); `last` exists from 2024-07-08.
Nights next to a special session (weekend or Muhurat) or into a session with no index row are dropped.
Dev < 2025-01-01, holdout >= 2025-01-01, by the date the return happens. Signal thresholds 0.55/0.45 fixed.

## NIFTY

Nights: 3633, 2012-02-17 to 2026-12-31. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3633 | 2.575 | 2.335 | 0.05997 | 0.6535 | -0.3339 |
| ('dev', 'long gross (entry close)') | 3141 | 3.225 | 2.628 | 0.0767 | 0.8043 | -0.3339 |
| ('holdout', 'long gross (entry close)') | 492 | -1.579 | -0.7401 | -0.04159 | -0.4572 | -0.1234 |
| ('all', 'long net (entry close)') | 3633 | -1.501 | -1.357 | -0.04056 | -0.3808 | -0.5098 |
| ('dev', 'long net (entry close)') | 3141 | -0.5846 | -0.4762 | -0.01897 | -0.1458 | -0.4522 |
| ('holdout', 'long net (entry close)') | 492 | -7.351 | -3.445 | -0.1686 | -2.128 | -0.3047 |
| ('all', 'long gross (entry last, >=UDIFF)') | 610 | -1.546 | -0.8503 | -0.04027 | -0.4827 | -0.1429 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | 0.9485 | 0.2908 | 0.02228 | 0.4503 | -0.02722 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 492 | -2.144 | -1.02 | -0.05474 | -0.6281 | -0.1405 |
| ('all', 'long net (entry last, >=UDIFF)') | 610 | -7.029 | -3.851 | -0.1614 | -2.194 | -0.3572 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -3.332 | -1.018 | -0.08002 | -1.58 | -0.04421 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 492 | -7.916 | -3.761 | -0.18 | -2.319 | -0.3217 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -8.467 | -15.3 | 3130 |
| holdout | -3.505 | -3.806 | 492 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1448 | -2.976 | -2.423 | -0.07326 | -0.9282 | -0.3979 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 956 | -0.6857 | -0.4704 | -0.01951 | -0.22 | -0.1727 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 492 | -7.427 | -3.46 | -0.17 | -2.21 | -0.3023 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 2.233e-05 | 0.6871 | 956 | 0.7031 |
| holdout | -7.583e-06 | -0.1553 | 492 | -0.4836 |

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
| 2026 | 245 | -10.32 | -3.025 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 18 | -11.69 |
| cas_20min | 85 | -7.294 |
| pre_cas | 3530 | -1.31 |

## BANKNIFTY

Nights: 3631, 2012-02-17 to 2026-12-31. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3631 | 4.306 | 3.317 | 0.103 | 0.8815 | -0.316 |
| ('dev', 'long gross (entry close)') | 3140 | 5.014 | 3.45 | 0.1216 | 0.9914 | -0.316 |
| ('holdout', 'long gross (entry close)') | 491 | -0.2251 | -0.09964 | -0.009333 | -0.06284 | -0.1056 |
| ('all', 'long net (entry close)') | 3631 | 0.2304 | 0.1771 | -0.001529 | 0.04715 | -0.4815 |
| ('dev', 'long net (entry close)') | 3140 | 1.205 | 0.8287 | 0.02198 | 0.2381 | -0.4156 |
| ('holdout', 'long net (entry close)') | 491 | -6 | -2.66 | -0.1404 | -1.675 | -0.2606 |
| ('all', 'long gross (entry last, >=UDIFF)') | 609 | -0.3591 | -0.1836 | -0.01213 | -0.1068 | -0.1214 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | -0.4568 | -0.1185 | -0.01299 | -0.1845 | -0.03762 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 491 | -0.3356 | -0.1497 | -0.01194 | -0.09464 | -0.1214 |
| ('all', 'long net (entry last, >=UDIFF)') | 609 | -5.844 | -2.986 | -0.1366 | -1.738 | -0.3081 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -4.738 | -1.227 | -0.1118 | -1.913 | -0.05343 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 491 | -6.11 | -2.725 | -0.1427 | -1.723 | -0.2686 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -6.533 | -10.26 | 3129 |
| holdout | 0.3348 | 0.2913 | 491 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1446 | -2.674 | -1.796 | -0.06736 | -0.7087 | -0.3569 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 955 | -1.574 | -0.8268 | -0.04224 | -0.3986 | -0.1812 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 491 | -4.813 | -2.077 | -0.1146 | -1.413 | -0.2157 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 6.376e-05 | 1.131 | 955 | 1.048 |
| holdout | 0.0001186 | 1.097 | 491 | 0.7106 |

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
| 2026 | 245 | -8.389 | -2.318 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 18 | -13.52 |
| cas_20min | 85 | -6.444 |
| pre_cas | 3528 | 0.4613 |

## Deflated Sharpe, dev only

n_trials = 4: the distinct strategies tested here (NIFTY always-long, NIFTY signal-timed (diagnostic), BANKNIFTY always-long, BANKNIFTY signal-timed (diagnostic)); gross/net and entry-close/entry-last versions of one rule count once. Net, entry close. The signal-timed rows are diagnostic (not tradable before 2026-12-07).

| strategy | n_dev | sharpe_per_night | deflated_sharpe_prob |
| --- | --- | --- | --- |
| NIFTY always-long | 3141 | -0.009329 | 0.05947 |
| NIFTY signal-timed (diagnostic) | 956 | -0.01407 | 0.1598 |
| BANKNIFTY always-long | 3140 | 0.01524 | 0.4377 |
| BANKNIFTY signal-timed (diagnostic) | 955 | -0.0255 | 0.08833 |
