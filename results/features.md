# Feature-set experiments (NIFTY)

Each set adds columns to the base features. Loss = per-day squared error (ridge) or log loss (logistic), same walk-forward days. Diff = base minus set, so positive means the set helps; t = Newey-West on the per-day difference. Dev = before 2025-01-01, holdout from 2025-01-01, by the date the gap happens. close_print features are known once the 15:30 close is printed; before 2026-12-07 no index futures trade after that print. coverage = share of scored rows where the set's extra features are real values (not median-imputed). 6 sets are compared on two losses, so a single positive t is not evidence on its own (multiple testing).

## dev

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8644 | 6.808e-08 | 0.5748 | 966 | -0.0003475 | -0.3933 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 1.719e-08 | 0.2034 | 966 | 0.001254 | 0.66 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | -1.103e-07 | -1.169 | 966 | -0.0003666 | -0.4965 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9689 | 9.973e-06 | 6.788 | 966 | 0.128 | 9.82 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9689 | 8.793e-06 | 6.466 | 966 | 0.0894 | 7.95 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.3778 | 2.851e-06 | 4.122 | 966 | 0.05709 | 4.485 |

## holdout

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8431 | 6.194e-08 | 0.0938 | 478 | 0.002065 | 0.2803 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 6.304e-07 | 2.146 | 478 | 0.004726 | 1.196 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | 1.387e-07 | 1.562 | 478 | 0.009105 | 3.716 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9644 | 5.889e-06 | 1.745 | 478 | 0.04251 | 1.701 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9644 | 9.56e-06 | 3.14 | 478 | 0.09944 | 5.743 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.9958 | 1.437e-05 | 2.63 | 478 | 0.1973 | 8.866 |
