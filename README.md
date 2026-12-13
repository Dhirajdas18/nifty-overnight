# NIFTY Overnight Gap

[![CI](https://github.com/Dhirajdas18/nifty-overnight/actions/workflows/ci.yml/badge.svg)](https://github.com/Dhirajdas18/nifty-overnight/actions/workflows/ci.yml)
[![Study](https://github.com/Dhirajdas18/nifty-overnight/actions/workflows/study.yml/badge.svg)](https://github.com/Dhirajdas18/nifty-overnight/actions/workflows/study.yml)

The Nifty's return split into the night (yesterday's close to today's open) and the day, measured
on official NSE files from 2012 to 2026-12-11, and tested for whether the night can be captured
after dated trading costs through index futures, option straddles or single stocks. Data, studies
and charts are refreshed every week by GitHub Actions.

## Features

- [x] Overnight futures: the near-month Nifty and Bank Nifty future bought at the close and sold at the next open, after dated costs
- [x] Forecasting the gap: ridge, gradient boosting, XGBoost and logistic models, walk-forward on unseen nights
- [x] Extra data: Asian and US markets, Indian ADRs, GIFT Nifty, FII positions and calendar effects against the base model
- [x] Gap size: HAR, EGARCH and historical quantile forecasts scored with pinball loss
- [x] Overnight short straddle on the Nifty, each leg charged at its own date's costs
- [x] Single stocks: night against day returns for the 50 most traded stocks
- [x] Closing print: the official close against the last five-minute bar, before and after the closing auction

## Findings

Development is every night before 2025-01-01; the holdout is 2025-01-01 onward. bp = 0.01%. t is a Newey-West t-statistic: beyond ±2, unlikely to be noise. Every number comes from `results/*.md`, written by `python -m src.cli report all`.

In short: the overnight gap is real and its size predictable, but neither index futures nor the overnight straddle earns money after costs.

### 1. Holding index futures overnight loses money after costs

<a href="docs/img/futures.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/futures.png"><img src="docs/img/futures.gif" alt="Cumulative overnight return of Nifty and Bank Nifty futures before and after costs, 2012 to 2026" width="720"></picture></a>

Every night the nearest-expiry future is bought at the day's settlement price and sold at the next
session's open (`src/study_futures.py`). Nights next to a special session or into a session with no
index data are dropped (3,619 Nifty nights from 2012-02-17). Costs are the statutory rates in force
on each leg's own date plus 1 bp of slippage per side. Before 2025 is development; 2025 onward is a
holdout never used to choose anything.

- **Before costs there was a small drift.** Nifty made +3.2 bp a night before 2025 (t 2.6), Bank Nifty +5.0 bp (t 3.5).
- **Costs took all of it.** After costs Nifty made −0.6 bp a night before 2025 (t −0.5) and Bank Nifty +1.2 bp (t 0.8).
- **The holdout was worse.** From 2025 Nifty lost 7.3 bp a night after costs (t −3.3) and Bank Nifty 5.8 bp (t −2.5).
- **Futures capture less than the index gap.** The futures night return trailed the index gap by 8.5 bp a night before 2025 (t −15.3).

### 2. No model can call the direction of the gap

<a href="docs/img/models.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/models.png"><img src="docs/img/models.gif" alt="Out-of-sample R squared of four regression models and AUC above a coin flip of three classifiers, before 2025 and from 2025" width="720"></picture></a>

Ridge, gradient boosting and XGBoost forecast the size of the next gap and logistic, gradient
boosting and XGBoost classifiers its sign, from features known at the close (`src/report_base.py`).
Each model is refitted every 20 nights on past rows only; the first 60% of nights are training only,
leaving 966 scored nights before 2025 and 478 from 2025.

- **Size: almost nothing explained.** The best model, XGBoost, explains 5.2% of the gap's variance before 2025 and 0.2% from 2025.
- **Direction: a coin flip.** The best AUC is 0.57 in both periods and balanced accuracy is 0.49–0.50.
- **Trading the signal changed nothing.** Signal-timed futures against always long: t 0.64 before 2025, −0.36 from 2025; the signal needs the 15:30 close, so it was not tradable before 2026-12-07 anyway.

### 3. What predicts the open arrives after the close

<a href="docs/img/features.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/features.png"><img src="docs/img/features.gif" alt="Gain over the base model, as a t-statistic, from six sets of extra data, before 2025 and from 2025" width="720"></picture></a>

Each set of extra columns is added to the base Nifty model and compared with it on the same
walk-forward nights by the per-night difference in squared error, with a Newey-West t-statistic
(`src/study_features.py`). Sets marked with * are only known overnight, after futures stop trading.

- **Overnight data helps a lot.** US markets (t 6.8), Indian ADRs (6.5) and GIFT Nifty (4.1) all improve the forecast before 2025; Indian ADRs (t 3.1) and GIFT Nifty (2.6) still do from 2025.
- **But it cannot be traded at the close.** All three arrive after the Indian close, so they forecast the open without giving a price to trade at.
- **Data known at the close adds nothing reliable.** Asian markets, calendar effects and FII positions are near zero before 2025; calendar effects (t 2.1) and FII positions on log loss (3.7) pass 2 only from 2025, two of 24 comparisons.

### 4. The size of the gap is forecastable

<a href="docs/img/gapsize.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gapsize.png"><img src="docs/img/gapsize.gif" alt="Pinball loss of HAR, EGARCH and past-quantile forecasts of the Nifty gap at three quantiles, before 2025 and from 2025" width="720"></picture></a>

HAR (a regression on average squared gaps over 1, 5 and 22 sessions) and EGARCH forecast the 5%,
50% and 95% quantiles of the next gap, refitted every 20 sessions on past data, against plain
historical quantiles (`src/gapsize.py`). Scored by pinball loss on 1,661 common nights.

- **Volatility models beat past quantiles in the tails.** Nifty before 2025: 9.4 against 10.4 bp at the 5% quantile, 6.0 against 7.8 bp at 95%.
- **Their bands are honest.** The 90% bands cover 88–93% of nights for Nifty and Bank Nifty.
- **HAR and EGARCH are tied.** Difference t 1.2 before 2025 and 0.3 from 2025.

### 5. Selling the overnight straddle loses after costs

<a href="docs/img/options.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/options.png"><img src="docs/img/options.gif" alt="Cumulative overnight P&L of a short at-the-money Nifty straddle before and after costs, 2012 to 2026" width="720"></picture></a>

Each night the at-the-money Nifty call and put with the nearest expiry are sold at the close and
bought back at the next open (`src/study_options.py`), 3,605 nights. Each leg pays its own date's
statutory costs plus 0.5% of the premium as slippage. P&L is in basis points of the Nifty.

- **Gross, a tiny edge.** +0.6 bp a night (t 1.8), winning 58% of nights.
- **Net, a loss.** −1.5 bp a night after costs (t −4.2); with zero slippage +0.3 bp (t 0.9).
- **Rare nights are brutal.** The worst night lost 290 bp of the index.
- **Since the closing auction, too few nights to judge.** 90 nights, +1.7 to +4.5 bp.

### 6. Stocks rise at night and fall by day, less so lately

<a href="docs/img/stocks.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/stocks.png"><img src="docs/img/stocks.gif" alt="Cumulative average night and day returns of the 50 most traded stocks, 2012 to 2026" width="720"></picture></a>

Each month's 50 most traded stocks (by the prior month's median turnover) are averaged equally
each day: night = open over the previous close, day = close over open (`src/study_stocks.py`).
Before costs; it describes the pattern, it is not a tested strategy.

- **A large split before 2025.** Night +14.6 bp a day, day −11.4 bp; the gap of 26.0 bp has t 12.3.
- **Much smaller from 2025.** The gap is 4.9 bp (t 1.2).
- **Past night winners kept winning at night.** Top minus bottom quintile by past-year night return: +13.3 bp a day next month before 2025 (t 7.2), +8.3 bp from 2025 (t 2.8).

### 7. The 15:25 bar tracks the close only in the 20-minute auction

<a href="docs/img/close.png"><picture><source media="(prefers-reduced-motion: reduce)" srcset="docs/img/close.png"><img src="docs/img/close.gif" alt="Difference between the 15:25 five-minute bar close and the official Nifty close, by day" width="720"></picture></a>

The official Nifty close is compared with the close of the 15:25 five-minute bar
(`src/closecheck.py`) for the days Yahoo still serves bars, split by closing-auction regime.

- **20-minute auction: close.** Mean absolute gap 1.6 bp over 54 days.
- **10-minute auction: not close.** 11.9 bp over 5 days.

## Quick start

```bash
uv sync
uv run pytest -q                                          # offline tests on fixtures
uv run python -m src.cli fetch index --start 2024-01-01   # also: participant, fo, cm, gift,
                                                          # yahoo, bars
uv run python -m src.cli report all                       # every study -> results/, then charts
                                                          # -> docs/img; one study: base, gapsize,
                                                          # features, futures, options, stocks,
                                                          # close, charts
```

`data/clean/` in git is a snapshot from 2026-12-13, so `report all` runs without downloading.
Newer tables stay in the GitHub Actions cache and are never committed: NSE, NSE IX and Yahoo
terms forbid republishing their data.
`python run_project.py --start 2010-01-01` still runs the original Yahoo-only version of the models.

## Design

- `src/cli.py`: `fetch <dataset>` and `report <name>`; a study that fails writes `error: …` to
  its report and the others still run.
- `src/http.py`, `src/store.py`: downloads with retries; a resumable per-day fetch that keeps a
  status file of every weekday (`ok`, `missing` or `pending`) and saves atomically.
- `src/nse_parse.py`, `src/nseix_parse.py`, `src/yahoo.py`: parsers for NSE index, F&O (old and
  UDiFF formats), cash and participant files, NSE IX GIFT Nifty files and Yahoo data.
- `src/calendar.py`, `src/special_sessions.csv`: trading sessions from the exchange files and the
  night rule; weekend and Muhurat sessions each have two sources.
- `src/costs.py`, `src/cost_schedule.csv`: statutory costs dated by leg (STT, stamp duty, exchange
  charge, SEBI fee, GST), each with a source.
- `src/features.py`, `src/features_extra.py`, `src/models.py`, `src/validation.py`: features,
  models and the walk-forward loop.
- `src/evaluation.py`: Newey-West t, paired tests, the Jobson-Korkie/Memmel Sharpe difference,
  deflated Sharpe (development nights only) and pinball loss.
- `src/report_base.py`, `src/gapsize.py`, `src/study_*.py`, `src/closecheck.py`: one module per
  `results/<name>.md`, each also writing the CSV behind its chart.
- `src/charts.py`, `src/plots.py`: one chart per finding, drawn only from `results/*.csv`.
- `.github/workflows/`: `ci` (ruff, pytest) on every push; `data` every Saturday fetches new days
  into the Actions cache; `bars` adds Nifty 5-minute bars to it each weekday; `study` runs after
  each `data` run on the newest cached tables and commits `results/` and `docs/img/`.
- Conventions: the target is $\log(Open_{t+1}/Close_t)$; inputs are known by the close of $t$ (or,
  for `pre_open` features, before the next open). The development/holdout split uses the date the
  return happens. Returns are annualised by calendar time. Until 2026-12-07 futures stopped
  trading at 15:30, so a signal that needs the close was not tradable then; such results are
  labelled diagnostic.
- Data: NSE F&O and cash files from 2010-01-04, index files from 2012-02-21 (none earlier),
  India VIX from 2014-05-14, participant open interest from 2012-01-02, NSE IX GIFT Nifty from
  2023-07-03, Yahoo for SENSEX, Asian and US indices, Indian ADRs and USD/INR. The futures close
  is the settlement price. A night is dropped when either end is a special session or the next
  session has no index data.
- Costs: brokerage excluded; slippage 1 bp a side for futures, 0.5% of premium for options. Not
  fully sourced: stamp duty before 2020-07-01 (one assumed rate), the NSE transaction charge
  before 2021, the SEBI fee before today's rate, and GST before 2017-07-01 (service tax was
  lower). Minor open issues are in `docs/known-issues.md`.
- Charts: the garch-volatility palette and style; README charts are animated GIFs with a static
  PNG for reduced-motion users.

Research only, not investment advice. MIT licence.
