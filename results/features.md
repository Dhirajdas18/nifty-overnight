# Feature-set experiments (NIFTY)

Each set adds columns to the base features. Loss = per-day squared error (ridge) or log loss (logistic), same walk-forward days. Diff = base minus set, so positive means the set helps; t = Newey-West on the per-day difference. Dev = before 2025-01-01, holdout from 2025-01-01, by the date the gap happens. close_print features are known once the 15:30 close is printed; before 2026-12-07 no index futures trade after that print. coverage = share of scored rows where the set's extra features are real values (not median-imputed). 6 sets are compared on two losses, so a single positive t is not evidence on its own (multiple testing).

## dev

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8634 | 2.64e-08 | 0.2036 | 871 | -0.000499 | -0.5663 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | -3.641e-08 | -0.4154 | 871 | 0.001552 | 0.8571 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | -1.179e-07 | -1.215 | 871 | -0.0003508 | -0.5088 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9679 | 1.035e-05 | 6.641 | 871 | 0.1301 | 9.651 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9679 | 9.457e-06 | 6.358 | 871 | 0.09585 | 8.044 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.4191 | 3.262e-06 | 4.126 | 871 | 0.06528 | 4.635 |

## holdout

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8431 | 4.069e-08 | 0.06061 | 478 | 0.002806 | 0.3837 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 6.252e-07 | 2.166 | 478 | 0.004161 | 1.071 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | 1.227e-07 | 1.401 | 478 | 0.01263 | 4.131 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9644 | 5.965e-06 | 1.786 | 478 | 0.04441 | 1.829 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9644 | 9.524e-06 | 3.083 | 478 | 0.1003 | 5.683 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.9958 | 1.427e-05 | 2.619 | 478 | 0.1978 | 8.89 |
