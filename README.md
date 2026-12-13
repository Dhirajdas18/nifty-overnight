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

The official-data studies (`python -m src.cli report ...`) use NSE index, F&O, cash and participant files plus Yahoo for SENSEX and global features. Every extra feature is tagged by when it is known: `close_print` (known once the 15:30 IST close is printed; not tradable at that close before 2026-12-07, because index futures stopped trading at 15:30 until then) or `pre_open` (known only between the close and the next open).

Calendar rule, the same in every study (`src/calendar.py`): sessions are the union of dates in `index_daily`, `fut_daily` and `cm_daily`. A night t -> next session is dropped (and counted) when either end is a special session (weekend session or a Muhurat session from `src/special_sessions.csv`, each date with its source) or when the next session has no index row. Sessions that have F&O or cash data but no index row are listed under "Data gaps" in `results/base.md`. Dev/holdout splits use the date the return happens (the target date).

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

This quick start is the legacy Yahoo-only path (`run_project.py`), kept for comparison; the official-data pipeline is described under "Cloud pipeline". Its data are downloaded using Yahoo Finance symbols `^NSEI` and `^BSESN`. Yahoo Finance is a convenient research source, not an exchange-certified data vendor. Verify corporate/index history, holidays, missing sessions, and opening-price conventions before using results for trading.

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
- The legacy `run_project.py` output still includes an illustrative close-to-open signal row (flat 2 bp cost, 252-day annualisation). `results/base.md` omits it: the trading question is answered in `results/futures.md` with dated costs, calendar-time annualisation and the thresholds in `src/config.py`.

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
.github/workflows/   ci, data (fetch), bars, study
data/clean/          parquet tables + _status/ (written by the data workflow)
results/             study reports (written by the study workflow)
src/
  cli.py             fetch <dataset> | report <name>
  http.py store.py   download with retries; resumable per-day fetch
  nse_parse.py nseix_parse.py yahoo.py   file parsers / Yahoo download
  calendar.py special_sessions.csv       sessions and the night rule
  regimes.py config.py costs.py cost_schedule.csv
  features.py features_extra.py models.py validation.py evaluation.py diagnostics.py
  report_base.py gapsize.py study_features.py study_futures.py study_options.py
  study_stocks.py closecheck.py           one module per results/<name>.md
  data.py reporting.py                    legacy Yahoo-only path (run_project.py)
tests/               unit tests on fixtures (tests/fixtures/)
```

## Costs

Statutory costs only, dated in `src/cost_schedule.csv` (STT, stamp duty, NSE transaction charges, SEBI fee, GST on charges). Brokerage is excluded. Slippage is added separately from `config.SLIPPAGE`. Rows marked `UNVERIFIED`, or whose earlier dates were not checked, could not be sourced; they are:

| Component | Instrument | Date range | What is unverified |
|---|---|---|---|
| Stamp duty (buy) | futures, options | 2010-01-01 to 2020-07-01 | state-wise duty replaced by one assumed uniform rate |
| NSE transaction charge | futures, options | 2010-01-01 to 2021-01-01 | rate before 2021 |
| SEBI fee | futures, options | 2010-01-01 onward | confirmed only as the current rate, earlier history not checked |
| GST on charges | futures, options | 2010-01-01 to 2017-07-01 | service tax was lower than the 18% used |

STT is sourced for the whole span: futures 0.017% until 2013-05-31 and 0.01% from 2013-06-01 (NSE circular 1/2013); options 0.017% until 2016-05-31 and 0.05% from 2016-06-01 (Finance Act 2016).

## Cloud pipeline (official data)

Nothing runs on a local schedule. GitHub Actions fetches public daily files into `data/clean/*.parquet` (status per day in `data/clean/_status/`), runs the studies and commits the results.

| Workflow | When | Does |
|---|---|---|
| `ci.yml` | push, PR | ruff and pytest |
| `data.yml` | Saturday 02:00 UTC, manual | `fetch index`, then `participant fo cm gift yahoo` in parallel; resumable, so dispatch it again until the status files reach 2010. Manual input `fo_reset` runs `fetch fo --reset` |
| `bars.yml` | weekdays 11:30 UTC | `fetch bars`: last 60 days of Nifty 5-minute bars |
| `study.yml` | after every `data.yml` run (any outcome), manual | `report all`, commits `results/`; a study that errors gets `error: <msg>` in its .md, the others still run, and the job then fails |

Fetches stop at yesterday (IST), never today. A 404 is logged `missing` only when the date is more than 7 days old; a younger 404 may be an unpublished file and is retried on the next run. Each workflow has its own concurrency group (`data-run`, `data-commit`, `bars`, `study`); pushes retry with `git pull --rebase`, and the workflows write disjoint paths.

`fetch fo --reset` deletes `fut_daily`, `opt_daily` and `_status/fut_daily.txt` (a marker file makes an interrupted reset finish on the next fo fetch), then re-fetches from 2010. Run it once after a change to the F&O parser: futures close = settlement price (`SttlmPric` / `SETTLE_PR`, falling back to the close only where it is blank, with the count printed), option strikes kept within +-10% of the file's own underlying.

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
