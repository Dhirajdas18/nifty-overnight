# Feature-set experiments (NIFTY)

Each set adds columns to the base features. Loss = per-day squared error (ridge) or log loss (logistic), same walk-forward days. Diff = base minus set, so positive means the set helps; t = Newey-West on the per-day difference. Dev = before 2025-01-01, holdout from 2025-01-01, by the date the gap happens. close_print features are known once the 15:30 close is printed; before 2026-12-07 no index futures trade after that print. coverage = share of scored rows where the set's extra features are real values (not median-imputed). 6 sets are compared on two losses, so a single positive t is not evidence on its own (multiple testing).

## dev

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.864 | 5.737e-08 | 0.4824 | 963 | -0.0003606 | -0.4124 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 2.537e-08 | 0.2971 | 963 | 0.001203 | 0.631 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | -1.129e-07 | -1.23 | 963 | -0.0004389 | -0.5837 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9688 | 1.002e-05 | 6.791 | 963 | 0.1289 | 9.857 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9688 | 8.804e-06 | 6.459 | 963 | 0.0895 | 7.947 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.379 | -3.751e-05 | -1.688 | 963 | -0.1774 | -1.394 |

## holdout

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8447 | 5.711e-08 | 0.08964 | 483 | 0.002809 | 0.4036 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 6.247e-07 | 2.138 | 483 | 0.004704 | 1.201 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | 1.47e-07 | 1.685 | 483 | 0.009168 | 3.849 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9648 | 5.556e-06 | 1.657 | 483 | 0.04049 | 1.634 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9648 | 9.448e-06 | 3.137 | 483 | 0.09989 | 5.828 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.9959 | 1.42e-05 | 2.626 | 483 | 0.1992 | 8.979 |
