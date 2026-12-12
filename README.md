# NIFTY 50 & SENSEX Overnight Quantitative Forecasting

A reproducible Python research project forecasting the next trading session's **opening gap** from information available at the current session's close.

## Target

For index \(i\) and session \(t\):

\[
y_{i,t+1} = \log\left(\frac{Open_{i,t+1}}{Close_{i,t}}\right)
\]

The opening-price forecast is:

\[
\widehat{Open}_{i,t+1} = Close_{i,t}\exp(\widehat{y}_{i,t+1})
\]

NIFTY and SENSEX are modelled independently. Their lagged returns and contemporaneously available cross-index features can be used as predictors.

## Important timing convention

At the close of session \(t\), the forecast is made for the next available trading session. Features use data through session \(t\), and the target is shifted from the next observed session. The model does **not** use next-session OHLC values as predictors.

The base project deliberately uses daily Indian index OHLCV data only. It does not silently merge US closing prices or macro releases with ambiguous timestamps. Global features can be added later only after timestamp alignment is verified.

## Quick start

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python run_project.py --start 2010-01-01
```

Data are downloaded using Yahoo Finance symbols `^NSEI` and `^BSESN`. Yahoo Finance is a convenient research source, not an exchange-certified data vendor. Verify corporate/index history, holidays, missing sessions, and opening-price conventions before using results for trading.

Outputs are written to `outputs/`:
- `diagnostics_<index>.csv`
- `walk_forward_<index>.csv`
- `metrics_<index>.csv`
- `latest_forecast_<index>.csv`
- `feature_importance_<index>.csv` (when XGBoost is available)
- `forecast_comparison.png`

## Models

1. Zero-return benchmark.
2. Rolling historical-mean benchmark.
3. Ridge regression for expected gap magnitude.
4. Logistic regression for probability of a positive gap.
5. XGBoost regression and classification (optional dependency).
6. EGARCH-t one-step conditional-variance forecast, refitted on the expanding history (risk diagnostic, not a directional model).

The walk-forward engine uses an expanding training window and refits periodically. The target at each forecast origin is not used until it has become observable.

## Validation design

- Chronological data only; no random train/test split.
- Initial training period: 60% of observations.
- Remaining observations: sequential out-of-sample forecasts.
- Model refit every 20 observations by default.
- At each origin, training rows are restricted to rows whose next-session target is already known.
- Model features are lagged/rolling quantities known at the forecast close.
- Metrics are calculated only on the walk-forward out-of-sample predictions.

For a final research paper, also run sensitivity checks using different initial windows and refit frequencies, and reserve a final untouched period for model selection discipline.

## Metrics

Regression:
- MAE and RMSE in log-return units and basis points.
- Out-of-sample \(R^2\) relative to the zero-return benchmark.

Classification:
- Accuracy, balanced accuracy, ROC-AUC, Brier score, log loss.
- AUC/log loss can be undefined in a small window containing one class; the script handles this.

Trading diagnostics:
- Long-gap signal when predicted probability and expected return exceed configurable thresholds.
- A simple close-to-open underlying proxy, before costs.
- The script includes an illustrative underlying close-to-open signal proxy: long when logistic P(up) >= 55%, short when <= 45%, otherwise flat, with a configurable-style 2 bp round-trip assumption in the scoring code. This is not an options backtest. Option P&L requires option-chain data, bid/ask, implied volatility, Greeks, expiry, fills, and realistic costs.

## Statistical diagnostics

For the overnight-gap series:
- ADF unit-root test.
- Ljung-Box test on returns and squared returns.
- ARCH-LM test.
- Skewness and excess kurtosis.
- Descriptive statistics.

Interpretation:
- ADF tests whether the series is consistent with a unit root; it does not prove predictability.
- Ljung-Box on returns tests linear serial dependence.
- Ljung-Box on squared returns and ARCH-LM investigate volatility clustering.
- Heavy tails motivate Student-t innovations for volatility modelling.

## Mathematical model notes

### Ridge regression

\[
y_{t+1} = \beta_0 + X_t'\beta + \epsilon_{t+1}
\]

\[
\widehat{\beta} = \arg\min_\beta
\left\{\sum_t(y_{t+1}-\beta_0-X_t'\beta)^2+
\lambda\|\beta\|_2^2\right\}
\]

Regularisation stabilises estimates when lagged indicators are correlated.

### Logistic regression

\[
P(y_{t+1}>0\mid X_t)=
\frac{1}{1+\exp[-(\beta_0+X_t'\beta)]}
\]

The probability is useful only if it is calibrated out of sample.

### EGARCH

A typical EGARCH(1,1) log-variance equation is:

\[
\log \sigma_t^2 = \omega +
\beta\log\sigma_{t-1}^2 +
\alpha(|z_{t-1}|-E|z|)+\gamma z_{t-1}
\]

It models conditional variance and asymmetry. It does not, by itself, forecast the sign of the overnight gap.

### XGBoost

Gradient-boosted trees fit nonlinear interactions between lagged returns, ranges, volatility, and cross-index features. Use shallow trees and regularisation because daily index samples are relatively small.

## Research cautions

1. Index opening prints can be noisy and may differ from executable prices.
2. Daily close/open data do not represent option-premium returns.
3. A small positive hit-rate edge can disappear after transaction costs.
4. Evaluate calibration and stability, not accuracy alone.
5. Avoid using same-day US closing data if it was not available at the Indian close.
6. For global variables, store event/market timestamps and apply an explicit availability lag.
7. Do not interpret feature importance as causal inference.
8. Do not deploy without independent data checks, paper trading, and execution-aware backtesting.

## Project structure

```text
nifty_sensex_overnight_quant/
├── data/
├── outputs/
├── src/
│   ├── data.py
│   ├── features.py
│   ├── diagnostics.py
│   ├── models.py
│   ├── validation.py
│   └── reporting.py
├── run_project.py
├── requirements.txt
└── README.md
```

## Costs

Statutory costs only, dated in `src/cost_schedule.csv` (STT, stamp duty, NSE transaction charges, SEBI fee, GST on charges). Brokerage is excluded. Slippage is added separately from `config.SLIPPAGE`. Rows marked `UNVERIFIED`, or whose earlier dates were not checked, could not be sourced; they are:

| Component | Instrument | Date range | What is unverified |
|---|---|---|---|
| STT (sell) | options | 2010-01-01 to 2016-04-01 | 0.017% rate, from memory; 2016-04-01 start date also unverified |
| Stamp duty (buy) | futures, options | 2010-01-01 to 2020-07-01 | state-wise duty replaced by one assumed uniform rate |
| NSE transaction charge | futures, options | 2010-01-01 to 2021-01-01 | rate before 2021 |
| SEBI fee | futures, options | 2010-01-01 onward | confirmed only as the current rate, earlier history not checked |
| GST on charges | futures, options | 2010-01-01 to 2017-07-01 | service tax was lower than the 18% used |
| STT (sell) | futures | 2010-01-01 to 2023-04-01 | earlier dates not checked (the csv does not mark this UNVERIFIED) |

## Cloud pipeline (official data)

Nothing runs on a local schedule. GitHub Actions fetches public daily files into `data/clean/*.parquet` (status per day in `data/clean/_status/`), runs the studies and commits the results.

| Workflow | When | Does |
|---|---|---|
| `ci.yml` | push, PR | ruff and pytest |
| `data.yml` | Saturday 02:00 UTC, manual | `fetch index`, then `participant fo cm gift yahoo` in parallel; resumable, so dispatch it again until the status files reach 2010 |
| `bars.yml` | weekdays 11:30 UTC | `fetch bars`: last 60 days of Nifty 5-minute bars |
| `study.yml` | after `data.yml` succeeds, manual | `report all`, commits `results/` |

Local commands (same code the workflows run; fetching needs network):

```bash
uv sync
uv run python -m src.cli fetch index --start 2024-01-01 --max-minutes 10
uv run python -m src.cli report all   # base gapsize features futures options stocks close
```

## Results

Every number below is printed by the report code into `results/<name>.md` (plus CSV). Headline numbers are filled in after the first full cloud run.

- `results/base.md`: base models on official data, NIFTY, BANKNIFTY, SENSEX, dev vs holdout
- `results/gapsize.md`: gap-size quantile forecasts (HAR, EGARCH, historical)
- `results/features.md`: feature-set experiments
- `results/futures.md`: overnight drift via index futures, after dated costs
- `results/options.md`: overnight short straddle
- `results/stocks.md`: night vs day returns across the top-50 stocks
- `results/close.md`: official close vs last 5-minute bar
