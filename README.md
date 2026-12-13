# NIFTY overnight gap research

Indian index returns split into two very different pieces: the night (yesterday's close to today's open) and the day (open to close). This project measures the night piece on official exchange data from 2010 onward, then asks whether any of it can actually be captured after real, dated trading costs: through index futures, through short option straddles, or through individual stocks. Every number in the results is produced by code in this repository and refreshed by GitHub Actions, with nothing run by hand.

**Status:** code and tests are complete. The full history (to 2026-12-11) is downloaded and committed, and the `data` workflow adds new days every Saturday. Findings below come from the latest `study` run.

## Features

- [x] Resumable downloaders for NSE index, F&O, cash-market and participant files, NSE IX GIFT Nifty files, and Yahoo daily and 5-minute data, with a per-day status file so an interrupted run carries on where it stopped
- [x] One trading calendar for every study, built from the exchange files, so a night never spans a missing or special session
- [x] Dated statutory costs (STT, stamp duty, exchange charge, SEBI fee, GST), each with a source, charged on each leg at that leg's own date
- [x] Futures study: does the overnight drift survive costs when traded through the near-month future?
- [x] Gap-size forecasts: HAR, EGARCH and historical quantiles, scored with pinball loss on the same nights
- [x] Options study: overnight at-the-money short straddle on NIFTY, with each leg's cost charged on its own premium
- [x] Feature-set experiments: Asian markets, calendar effects, lagged FII positioning, US/ADR/GIFT pre-open data, each compared against the base model on the same nights
- [x] Stocks study: night vs day returns across the 50 most traded stocks, with a paired test
- [x] Closing-print check: official close vs the last 5-minute bar, before and after the December 2026 closing-auction change
- [x] Results from the full study run (data to 2026-12-11)

## Findings

Numbers come from the `study` run on data to 2026-12-11. Dev is every night before 2025-01-01; holdout is 2025-01-01 onward and was never used to choose anything. bp = basis points (0.01%). t is a Newey-West t-statistic; roughly, |t| above 2 means the effect is unlikely to be noise.

1. **Holding index futures overnight does not pay after costs.** Buying the nearest Nifty future at the close and selling at the next open made +3.2 bp a night before costs in dev (t 2.6), but −0.6 bp after dated taxes and 1 bp slippage per side (t −0.5). In the holdout it lost 7.3 bp a night after costs (t −3.3). Bank Nifty is similar: +1.2 bp net in dev (t 0.8), −5.8 bp in the holdout (t −2.5). The futures night return also trails the index gap by 8.5 bp a night in dev (t −15.3), so the index gap overstates what a futures trade could capture. (`results/futures.md`)

2. **Models cannot call the direction of the gap.** On 1,444 walk-forward nights (the first 60% of history is training only), the best regression, XGBoost, explains 5.2% of the gap's variance in dev and 0.2% in the holdout. The best classifier's AUC is 0.57 in both periods, and balanced accuracy is 0.49-0.50, no better than guessing. Trading on the model's signal instead of always holding long made no difference (t 0.64 dev, −0.36 holdout), and that signal uses the 15:30 close, so it could not have been traded before 2026-12-07 anyway. (`results/base.md`, `results/futures.md`)

3. **What predicts the open is only known after the close.** US index returns, Indian ADRs and GIFT Nifty all improve forecasts of the next open (dev t 6.8, 6.5 and 4.1 on squared error; GIFT holdout t 2.6). All three are only known overnight, after Indian futures stop trading, so they forecast the open but cannot be traded at the close. Information available at the close (Asian markets, calendar effects, FII positions) shows no reliable gain; one holdout result (FII on log loss, t 3.7) is one of 24 comparisons and not evidence on its own. (`results/features.md`)

4. **Gap size is forecastable, direction is not.** HAR and EGARCH volatility models beat plain historical quantiles in the tails (Nifty dev pinball loss 9.4 vs 10.4 bp at the 5% quantile, 6.0 vs 7.8 bp at 95%), and their 90% bands cover 88-93% of nights. HAR and EGARCH are tied (difference t 1.2 dev, 0.3 holdout). (`results/gapsize.md`)

5. **Selling the overnight straddle loses after costs.** Shorting the at-the-money Nifty straddle at the close and buying back at the open made +0.6 bp a night gross (t 1.8, 3,605 nights) and −1.5 bp after costs and 0.5% slippage per leg (t −4.2). With zero slippage it is +0.3 bp (t 0.9), so there is no edge to protect. The worst night lost 290 bp of the index. The 90 nights since the closing auction began are positive (+1.7 to +4.5 bp) but too few to judge. (`results/options.md`)

6. **Large stocks rise at night and fall during the day, but less so lately.** Across the 50 most traded stocks, the average night return was +14.6 bp a day and the day return −11.4 bp in dev, a gap of 26.0 bp (t 12.3). In the holdout the gap is 4.9 bp (t 1.2). Stocks with the strongest past overnight returns kept outperforming at night the next month (dev +13.3 bp a day, t 7.2; holdout +8.3 bp, t 2.8). These figures are before costs and describe the pattern; they are not a tested strategy. (`results/stocks.md`)

7. **The 15:25 bar is a close proxy for the official close only in the 20-minute auction regime.** Its mean absolute gap to the official close is 1.6 bp over 54 days there, against 11.9 bp in the 5 days of the earlier 10-minute regime. (`results/close.md`)

In short: the overnight gap is real and its size is predictable, but with the trades tested here (index futures, the overnight straddle) there is no profit after costs.

## How the research is set up

### Target

For session $t$ and the next trading session $t+1$:

$$y_{t+1} = \log\frac{Open_{t+1}}{Close_t}$$

All inputs are known by the close of session $t$ (or, for features tagged `pre_open`, before the next open). Nothing from session $t+1$ is used as an input.

### Calendar rule

Sessions are the union of dates found in the index, futures and cash-market files (`src/calendar.py`). A night is dropped, and counted in the report, when either end is a special session (a weekend session or a Muhurat session from `src/special_sessions.csv`, every date with two sources) or when the next session has no index data. Sessions with F&O or cash data but no index row are listed under "Data gaps" in `results/base.md`.

### Development and holdout

Everything before 2025-01-01 is development; 2025-01-01 onward is holdout (`HOLDOUT_START` in `src/config.py`). The split uses the date the return happens, so no development row's outcome falls inside the holdout. Models are walk-forward: each forecast is fitted only on rows whose outcome was already known.

### Statistics

- Means are tested with Newey-West t-statistics; strategy pairs with paired tests and the Jobson-Korkie/Memmel Sharpe difference.
- The deflated Sharpe ratio runs on development nights only, counting each genuinely different strategy once.
- Returns are annualised by calendar time, not by an assumed 252 nights.
- The feature report notes that several sets are compared, so one positive t-statistic is not evidence on its own.

### What can actually be traded

The index close is set from 15:00 to 15:30 IST. Until 2026-12-07 index futures also stopped trading at 15:30, so a signal that needs the close could not be traded at that close. Features that need the closing print are tagged `close_print`, and the signal-timed futures variant is labelled diagnostic, not tradable, before 2026-12-07. From that date futures trade until 15:45, after the closing auction.

## Data sources

| Source | Files | From | Notes |
|---|---|---|---|
| NSE | F&O bhavcopy, cash bhavcopy | 2010-01-04 | F&O format changed on 2024-07-08; both formats parsed. Futures close is the settlement price (last half-hour VWAP) |
| NSE | index closes | 2012-02-21 | NSE's archive has no earlier files, so the index-based nights start here. India VIX is in the files only from 2014-05-14 |
| NSE | participant open interest | 2012-01-02 | no earlier files; 2013-08-22 is skipped because NSE shifted that file's row labels |
| NSE IX | GIFT Nifty session 1 and session 2 files | 2023-07-03 | free daily files, no 09:00 price |
| Yahoo Finance | SENSEX, Bank Nifty, Asian and US indices, Indian ADRs, USD/INR | 2007 | Nifty 5-minute bars only for the last ~60 days, appended each weekday |

Downloads pause 0.5 s between files and identify themselves with a plain research user agent. A 404 counts as missing only when the date is more than 7 days old.

## Costs

Statutory costs only, dated in `src/cost_schedule.csv`; brokerage is excluded. Slippage is added per side from `SLIPPAGE` in `src/config.py` (1 bp of notional for futures, 0.5% of premium for options).

STT is sourced for the whole span: futures 0.017% until 2013-05-31 and 0.01% from 2013-06-01 (NSE circular 1/2013), then 0.0125% from 2023-04-01, 0.02% from 2024-10-01 and 0.05% from 2026-04-01. Rows that could not be fully sourced:

| Component | Instrument | Dates | What is not verified |
|---|---|---|---|
| Stamp duty (buy) | futures, options | 2010-01-01 to 2020-07-01 | state-wise duty replaced by one assumed uniform rate |
| NSE transaction charge | futures, options | 2010-01-01 to 2021-01-01 | rate before 2021 |
| SEBI fee | futures, options | 2010-01-01 onward | only the current rate is confirmed |
| GST on charges | futures, options | 2010-01-01 to 2017-07-01 | service tax was lower than the 18% used |

## Quick start

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12.

```bash
git clone https://github.com/Dhirajdas18/nifty-overnight.git
cd nifty-overnight
uv sync
uv run pytest -q                                   # offline tests on fixtures
uv run python -m src.cli fetch index --start 2024-01-01 --max-minutes 10
uv run python -m src.cli report all                # writes results/*.md
```

The first full download ran once on a laptop; since then the `data` workflow keeps it current. `python run_project.py --start 2010-01-01` still runs the original Yahoo-only version of the models for comparison.

## Cloud pipeline

| Workflow | When | Does |
|---|---|---|
| `ci.yml` | push, pull request | ruff and pytest |
| `data.yml` | Saturdays 02:00 UTC, or manually | fetches index first, then participant, F&O, cash, GIFT and Yahoo in parallel, and commits the tables. Resumable: run it again until the status files reach 2010. The `fo_reset` input re-fetches all F&O data after a parser change |
| `bars.yml` | weekdays 11:30 UTC | appends the latest Nifty 5-minute bars |
| `study.yml` | after every `data` run, or manually | runs every study and commits `results/`; one failing study does not stop the others |

Fetches stop at yesterday (IST). Each workflow has its own concurrency group, they write different paths, and every push retries after `git pull --rebase`.

## Design

| Module | Role |
|---|---|
| `src/cli.py` | `fetch <dataset>` and `report <name>` |
| `src/http.py`, `src/store.py` | downloads with retries; resumable per-day fetch with atomic saves |
| `src/nse_parse.py`, `src/nseix_parse.py`, `src/yahoo.py` | file parsers and Yahoo downloads |
| `src/calendar.py`, `src/special_sessions.csv` | trading sessions and the night rule |
| `src/costs.py`, `src/cost_schedule.csv` | dated statutory costs |
| `src/features.py`, `src/features_extra.py`, `src/models.py`, `src/validation.py` | features, models, walk-forward |
| `src/evaluation.py` | Newey-West, paired tests, Sharpe difference, deflated Sharpe, pinball loss |
| `src/report_base.py`, `src/gapsize.py`, `src/study_*.py`, `src/closecheck.py` | one module per `results/<name>.md` |
| `src/data.py`, `src/reporting.py`, `run_project.py` | original Yahoo-only path |

- Only out-of-sample walk-forward predictions are scored.
- Development and holdout are reported side by side; nothing is tuned on the holdout.
- This is research on public data, not trading advice. Opening prints can differ from prices you could actually trade, and a small edge before costs often disappears after them.
