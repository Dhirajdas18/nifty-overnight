# Overnight drift via index futures

Buy nearest contract (expiry strictly after t) at close t, sell at next session open.
Futures close = settlement (last-half-hour VWAP); `last` exists from 2024-07-08.
Nights next to a special session (weekend or Muhurat) or into a session with no index row are dropped.
Dev < 2025-01-01, holdout >= 2025-01-01, by the date the return happens. Signal thresholds 0.55/0.45 fixed.

## NIFTY

Nights: 3628, 2012-02-17 to 2026-12-23. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3628 | 2.586 | 2.341 | 0.06025 | 0.6559 | -0.3339 |
| ('dev', 'long gross (entry close)') | 3141 | 3.225 | 2.628 | 0.0767 | 0.8043 | -0.3339 |
| ('holdout', 'long gross (entry close)') | 487 | -1.541 | -0.7154 | -0.04075 | -0.4445 | -0.1234 |
| ('all', 'long net (entry close)') | 3628 | -1.485 | -1.341 | -0.0402 | -0.3767 | -0.5066 |
| ('dev', 'long net (entry close)') | 3141 | -0.5846 | -0.4762 | -0.01897 | -0.1458 | -0.4522 |
| ('holdout', 'long net (entry close)') | 487 | -7.294 | -3.386 | -0.1676 | -2.104 | -0.3002 |
| ('all', 'long gross (entry last, >=UDIFF)') | 605 | -1.534 | -0.8371 | -0.04003 | -0.4776 | -0.1429 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | 0.9485 | 0.2908 | 0.02228 | 0.4503 | -0.02722 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 487 | -2.135 | -1.006 | -0.05461 | -0.6232 | -0.1405 |
| ('all', 'long net (entry last, >=UDIFF)') | 605 | -7 | -3.805 | -0.1609 | -2.179 | -0.3537 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -3.332 | -1.018 | -0.08002 | -1.58 | -0.04421 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 487 | -7.888 | -3.712 | -0.1796 | -2.302 | -0.3181 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -8.467 | -15.3 | 3130 |
| holdout | -3.495 | -3.765 | 487 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1446 | -2.806 | -2.262 | -0.06946 | -0.8731 | -0.3954 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 959 | -0.4978 | -0.338 | -0.01501 | -0.1595 | -0.1755 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 487 | -7.352 | -3.394 | -0.1686 | -2.179 | -0.2971 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 1.878e-05 | 0.5787 | 959 | 0.5928 |
| holdout | -5.728e-06 | -0.1158 | 487 | -0.4437 |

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
| 2026 | 240 | -10.27 | -2.95 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 13 | -11.22 |
| cas_20min | 85 | -7.294 |
| pre_cas | 3530 | -1.31 |

## BANKNIFTY

Nights: 3626, 2012-02-17 to 2026-12-23. Dropped by the calendar rule: 22 next to a special session, 539 with no index row on the next session. Costs: dated statutory + 1 bp slippage per side.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'long gross (entry close)') | 3626 | 4.328 | 3.33 | 0.1036 | 0.8855 | -0.316 |
| ('dev', 'long gross (entry close)') | 3140 | 5.014 | 3.45 | 0.1216 | 0.9914 | -0.316 |
| ('holdout', 'long gross (entry close)') | 486 | -0.1078 | -0.04729 | -0.006508 | -0.03 | -0.1056 |
| ('all', 'long net (entry close)') | 3626 | 0.2573 | 0.1975 | -0.0008811 | 0.05263 | -0.4795 |
| ('dev', 'long net (entry close)') | 3140 | 1.205 | 0.8287 | 0.02198 | 0.2381 | -0.4156 |
| ('holdout', 'long net (entry close)') | 486 | -5.863 | -2.577 | -0.1376 | -1.632 | -0.2578 |
| ('all', 'long gross (entry last, >=UDIFF)') | 604 | -0.2623 | -0.133 | -0.009808 | -0.07775 | -0.1214 |
| ('dev', 'long gross (entry last, >=UDIFF)') | 118 | -0.4568 | -0.1185 | -0.01299 | -0.1845 | -0.03762 |
| ('holdout', 'long gross (entry last, >=UDIFF)') | 486 | -0.2151 | -0.095 | -0.009049 | -0.06042 | -0.1214 |
| ('all', 'long net (entry last, >=UDIFF)') | 604 | -5.73 | -2.906 | -0.1343 | -1.699 | -0.3081 |
| ('dev', 'long net (entry last, >=UDIFF)') | 118 | -4.738 | -1.227 | -0.1118 | -1.913 | -0.05343 |
| ('holdout', 'long net (entry last, >=UDIFF)') | 486 | -5.97 | -2.638 | -0.1398 | -1.678 | -0.2686 |

Futures night return minus index gap, same days, gross (bp/night, paired NW t):

| part | mean_diff_bp | NW_t | n |
| --- | --- | --- | --- |
| dev | -6.533 | -10.26 | 3129 |
| holdout | 0.379 | 0.3261 | 486 |

### Signal-timed variant: DIAGNOSTIC, not tradable before 2026-12-07: the signal uses the 15:30 index close, while the entry is the 15:00-15:30 futures settlement or last trade; futures trade after the close print only from 2026-12-07. Excluded from every headline and verdict.

|  | n | bp_per_night | NW_t | cagr | sharpe | maxdd |
| --- | --- | --- | --- | --- | --- | --- |
| ('all', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 1444 | -2.644 | -1.757 | -0.06677 | -0.6989 | -0.3672 |
| ('dev', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 958 | -1.434 | -0.7508 | -0.039 | -0.3634 | -0.187 |
| ('holdout', 'signal-timed net (P>=0.55 long / <=0.45 short)') | 486 | -5.029 | -2.128 | -0.1195 | -1.462 | -0.2229 |

Signal-timed minus always-long (net), paired (diagnostic):

| part | mean_diff | t | n | JKM_z |
| --- | --- | --- | --- | --- |
| dev | 4.842e-05 | 0.8226 | 958 | 0.7599 |
| holdout | 8.345e-05 | 0.7927 | 486 | 0.4701 |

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
| 2026 | 240 | -8.162 | -2.213 |

Long net by regime:

| regime | n | bp_per_night |
| --- | --- | --- |
| cas_10min | 13 | -11.31 |
| cas_20min | 85 | -6.444 |
| pre_cas | 3528 | 0.4613 |

## Deflated Sharpe, dev only

n_trials = 4: the distinct strategies tested here (NIFTY always-long, NIFTY signal-timed (diagnostic), BANKNIFTY always-long, BANKNIFTY signal-timed (diagnostic)); gross/net and entry-close/entry-last versions of one rule count once. Net, entry close. The signal-timed rows are diagnostic (not tradable before 2026-12-07).

| strategy | n_dev | sharpe_per_night | deflated_sharpe_prob |
| --- | --- | --- | --- |
| NIFTY always-long | 3141 | -0.009329 | 0.06773 |
| NIFTY signal-timed (diagnostic) | 959 | -0.01019 | 0.2005 |
| BANKNIFTY always-long | 3140 | 0.01524 | 0.4634 |
| BANKNIFTY signal-timed (diagnostic) | 958 | -0.02323 | 0.1063 |
