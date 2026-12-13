# Stocks: night vs day cross-section

Descriptive, no costs. Night = open / prev_close - 1 (prev_close adjusted by NSE); day = close / open - 1. Universe: top 50 by prior-month median turnover. Stock-days dropped by the calendar rule (night next to a special session or into a session with no index row): 22 + 539 nights. night_minus_day: paired Newey-West t on the per-day difference of the cross-sectional mean night and day returns.

## Pooled equal-weight daily mean (bp), Newey-West t

         n_days  night_bp  night_t  day_bp  day_t  night_minus_day_bp  night_minus_day_t
dev      3144.0    14.571   10.610 -11.401 -6.395              25.972             12.251
holdout   478.0     3.207    0.965  -1.726 -0.498               4.933              1.151

## Past-12-month overnight sort, Q5 - Q1 next-month mean daily return (bp)

         n_months  night_spread_bp  night_spread_t  day_spread_bp  day_spread_t
dev         154.0           13.319           7.237        -19.263        -8.708
holdout      24.0            8.266           2.765        -15.120        -2.946
