# Feature-set experiments (NIFTY)

Each set adds columns to the base features. Loss = per-day squared error (ridge) or log loss (logistic), same walk-forward days. Diff = base minus set, so positive means the set helps; t = Newey-West on the per-day difference. Dev = before 2025-01-01, holdout from 2025-01-01, by the date the gap happens. close_print features are known once the 15:30 close is printed; before 2026-12-07 no index futures trade after that print. coverage = share of scored rows where the set's extra features are real values (not median-imputed). 6 sets are compared on two losses, so a single positive t is not evidence on its own (multiple testing).

## dev

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8633 | 7.806e-08 | 0.6353 | 958 | -0.0001755 | -0.2014 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 5.091e-09 | 0.06072 | 958 | 0.0009168 | 0.482 |
| fii | close_print (not tradable at the close before 2026-12-07) | 1 | -1.2e-07 | -1.268 | 958 | -0.0004157 | -0.5569 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9687 | 1.005e-05 | 6.808 | 958 | 0.1291 | 9.841 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9687 | 8.662e-06 | 6.355 | 958 | 0.08892 | 7.867 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.381 | 2.965e-06 | 4.228 | 958 | 0.05613 | 4.357 |

## holdout

| set | known | coverage | sq_ridge diff | sq_ridge t | n | ll_logistic diff | ll_logistic t |
|---|---|---|---|---|---|---|---|
| asia | close_print (not tradable at the close before 2026-12-07) | 0.8455 | 7.059e-08 | 0.113 | 492 | 0.002795 | 0.4045 |
| calendar | close_print (not tradable at the close before 2026-12-07) | 1 | 6.271e-07 | 2.163 | 492 | 0.005443 | 1.399 |
| fii | close_print (not tradable at the close before 2026-12-07) | 0.9939 | 1.572e-07 | 1.812 | 492 | 0.009027 | 3.767 |
| us | pre_open (forecasts the open; not tradable at the close) | 0.9654 | 5.328e-06 | 1.615 | 492 | 0.04039 | 1.659 |
| adr | pre_open (forecasts the open; not tradable at the close) | 0.9654 | 9.218e-06 | 3.124 | 492 | 0.09816 | 5.817 |
| gift | pre_open (forecasts the open; not tradable at the close) | 0.9959 | 1.391e-05 | 2.614 | 492 | 0.1972 | 8.957 |
