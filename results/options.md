# Overnight short ATM straddle, NIFTY

Unhedged, before brokerage. Sell at close (t), buy back at next session open. Return = P&L / Nifty close. Net = gross minus per-leg costs: sell leg (entry date statutory rate + 0.5% slippage) x entry premium, buy leg (exit date statutory rate + 0.5% slippage) x exit premium. Dev < 2025-01-01, holdout >= 2025-01-01 by exit date.
Dropped: 22 nights next to a special session (weekend or Muhurat), 778 into a session with no index row, 1 because the ATM strike was outside the strikes stored on the exit day (+-10% band), 3 by the stale-exit filter (no ATM strike with both legs contracts>0 and open>0 next session).

## All nights (gross)

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| all | 3366 | 0.46 | 1.30 | 58.0% |

## All nights (net)

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| all | 3366 | -1.56 | -4.34 | 48.9% |

## Net, dev vs holdout

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| dev | 2888 | -1.71 | -4.44 | 48.3% |
| holdout | 478 | -0.69 | -0.69 | 52.7% |

## Net, by year

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| 2013 | 217 | -1.90 | -2.05 | 48.4% |
| 2014 | 237 | 0.29 | 0.38 | 55.3% |
| 2015 | 230 | -0.84 | -0.85 | 47.8% |
| 2016 | 244 | -1.33 | -1.47 | 45.1% |
| 2017 | 246 | -0.88 | -1.39 | 52.4% |
| 2018 | 244 | -3.70 | -4.12 | 37.3% |
| 2019 | 243 | -0.22 | -0.23 | 50.2% |
| 2020 | 249 | -4.20 | -1.50 | 50.2% |
| 2021 | 244 | -6.55 | -3.86 | 38.1% |
| 2022 | 246 | -0.61 | -0.53 | 54.1% |
| 2023 | 244 | -0.05 | -0.10 | 50.4% |
| 2024 | 244 | -0.38 | -0.63 | 50.0% |
| 2025 | 246 | 0.15 | 0.16 | 55.7% |
| 2026 | 232 | -1.58 | -0.90 | 49.6% |

## Net, by regime

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| cas_10min | 5 | 4.47 | 3.03 | 80.0% |
| cas_20min | 85 | 1.72 | 2.09 | 57.6% |
| pre_cas | 3276 | -1.66 | -4.50 | 48.6% |

## Net slippage sensitivity (x0, x1, x2)

- x0: mean 0.17 bp, NW t 0.47
- x1: mean -1.56 bp, NW t -4.34
- x2: mean -3.29 bp, NW t -8.85

## 5 worst nights (net)

| exit date | net bp |
|---|---|
| 2026-02-03 | -290.0 |
| 2021-10-05 | -232.9 |
| 2025-04-07 | -224.5 |
| 2020-03-13 | -213.0 |
| 2020-05-04 | -183.6 |
