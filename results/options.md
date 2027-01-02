# Overnight short ATM straddle, NIFTY

Unhedged, before brokerage. Sell at close (t), buy back at next session open. Return = P&L / Nifty close. Net = gross minus per-leg costs: sell leg (entry date statutory rate + 0.5% slippage) x entry premium, buy leg (exit date statutory rate + 0.5% slippage) x exit premium. Dev < 2025-01-01, holdout >= 2025-01-01 by exit date.
Dropped: 22 nights next to a special session (weekend or Muhurat), 539 into a session with no index row, 1 because the ATM strike was outside the strikes stored on the exit day (+-10% band), 3 by the stale-exit filter (no ATM strike with both legs contracts>0 and open>0 next session).

## All nights (gross)

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| all | 3619 | 0.63 | 1.85 | 58.2% |

## All nights (net)

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| all | 3619 | -1.47 | -4.22 | 48.8% |

## Net, dev vs holdout

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| dev | 3127 | -1.60 | -4.31 | 48.2% |
| holdout | 492 | -0.64 | -0.65 | 52.6% |

## Net, by year

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| 2012 | 210 | -0.01 | -0.01 | 48.6% |
| 2013 | 246 | -1.91 | -2.31 | 47.2% |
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
| 2026 | 245 | -1.45 | -0.87 | 49.4% |
| 2027 | 1 | | | |

## Net, by regime

| group | nights | mean bp | NW t | hit |
|---|---|---|---|---|
| cas_10min | 19 | 2.07 | 2.01 | 57.9% |
| cas_20min | 85 | 1.72 | 2.09 | 57.6% |
| pre_cas | 3515 | -1.56 | -4.39 | 48.5% |

## Net slippage sensitivity (x0, x1, x2)

- x0: mean 0.33 bp, NW t 0.96
- x1: mean -1.47 bp, NW t -4.22
- x2: mean -3.26 bp, NW t -9.08

## 5 worst nights (net)

| exit date | net bp |
|---|---|
| 2026-02-03 | -290.0 |
| 2021-10-05 | -232.9 |
| 2025-04-07 | -224.5 |
| 2020-03-13 | -213.0 |
| 2020-05-04 | -183.6 |
