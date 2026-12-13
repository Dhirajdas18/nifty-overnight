# Known minor issues

Small issues reviewers found during the build and left for later. None changes a reported number as far as the reviews could tell; they were not re-checked after the final fix wave.

## Code
- `src/store.py`: `type(clean)(clean)` coerces a path oddly; use `Path(clean)`.
- `src/calendar.py` shadows the standard-library `calendar` module if `src/` is ever put on `sys.path` (fine under `python -m` and package imports).
- `requests` is imported directly in `src/http.py` and `src/store.py` but is not declared in `pyproject.toml` (it arrives through yfinance).
- `src/http.py` and the Yahoo fetcher sleep after the final failed attempt before raising (about 6 s wasted per failure).
- `src/nse_parse.py`: columns are assigned on a filtered slice; add `.copy()` to avoid `SettingWithCopyWarning` on older pandas.
- `annual_stats` CAGR compounds n returns over (n−1)-interval years (a test locks this behaviour).
- `deflated_sharpe` returns NaN/inf when `n_trials <= 1`; its trial count treats gross and net as separate trials.
- `gap_days` ends up in `feature_columns` (known in advance, but not planned as a feature).
- `schedule()` caches a mutable DataFrame.
- A NaN Nifty close gives an empty options table silently.
- Study constants live in the study modules, not `config.py`; the stocks study uses Newey-West with 3 lags; duplicate 15:25 bars are not guarded.
- The `clean-cache` concurrency group (the `data` merge job and `bars`) keeps one pending job: a third arrival cancels the pending one. Scheduled runs don't overlap; manual dispatches can.
- The tables exist only in the Actions cache, which GitHub drops after 7 days without access. `bars` reads it every weekday; if it is lost, runs restart from the 2026-12-13 snapshot in git, and Yahoo's 5-minute bars older than about 60 days can't be fetched again.

- XGBoost results differ slightly between machines (Apple ARM vs the x86 GitHub runner) despite `random_state=42`: about 0.2 points of out-of-sample R² before 2025. README numbers come only from the GitHub `study` run.

## Tests
- No test that a `FetchError` mid-run keeps the progress already saved, or that a retry recovers.
- No test for `regime_label`, special-session exclusion in the options study, a dated cost-rate change, or zero-night edge cases.
- Several tests assert row counts rather than values (option values, cash `prev_close`, top-200 truncation, the stocks night-minus-day test).
- No positive control that `egarch=True` yields EGARCH columns; no assert that compared loss frames share an index.
- No tests for the GIFT and participant wiring in the workflows.
