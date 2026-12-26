# Feature-set experiments (NIFTY)

Each set adds columns to the base features. Loss = per-day squared error (ridge) or log loss (logistic), same walk-forward days. Diff = base minus set, so positive means the set helps; t = Newey-West on the per-day difference. Dev = before 2025-01-01, holdout from 2025-01-01, by the date the gap happens. close_print features are known once the 15:30 close is printed; before 2026-12-07 no index futures trade after that print. coverage = share of scored rows where the set's extra features are real values (not median-imputed). 6 sets are compared on two losses, so a single positive t is not evidence on its own (multiple testing).

## dev

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8637 | 6.253e-08 | 0.5207 | 961 | -0.0002037 | -0.2335 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 7.727e-09 | 0.09225 | 961 | 0.00102 | 0.5383 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | -1.148e-07 | -1.225 | 961 | -0.0003559 | -0.4747 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9688 | 9.877e-06 | 6.663 | 961 | 0.128 | 9.75 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9688 | 8.682e-06 | 6.39 | 961 | 0.08877 | 7.875 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.3798 | 2.985e-06 | 4.264 | 961 | 0.05801 | 4.506 |

## holdout

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.846 | 8.801e-08 | 0.1378 | 487 | 0.002542 | 0.361 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 6.24e-07 | 2.135 | 487 | 0.004913 | 1.257 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | 1.555e-07 | 1.778 | 487 | 0.009316 | 3.873 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9651 | 5.403e-06 | 1.619 | 487 | 0.03977 | 1.616 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9651 | 9.364e-06 | 3.134 | 487 | 0.09918 | 5.836 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.9959 | 1.4e-05 | 2.608 | 487 | 0.1953 | 8.766 |
