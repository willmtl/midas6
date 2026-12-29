# This study's ideas inside the live strategies: fixed before the first run (Dec 29, 2026)
Engine: the repo's own `wheel()` (main 894eb2d) with live settings, on free QQQ/SPY closing quotes, Mar 2020 to 12 Dec 2025. Replay loader from prev-day-range/wheel-addon. First check: match backend/_wheel_equity.csv.
4% rule: the repo's saved point-in-time pullback trades (engine/reports/swing_borrow_split_rows.csv, 2017+), 5 slots.
Tune 2020-03..2022, held back 2023..2025-12 (4% rule: 2017-2021, 2022+).

A. Next-day SPY puts on free cash only: 10 delta skipping low gamma, and 16 delta every day. Whole contracts, sold at the bid with fees, only on cash not securing the wheel's put at that close.
   Accounts: $200,000 (the log's) and $1,000,000. 4% rule: empty slots' cash, fractional, and whole contracts at 30% of $200,000. Compared with T-bills on that cash.
B. Signals as rules, 6 signals x 7 uses = 42 wheel variants, plus 4% rule entry skip and early exit. Signal at the close, action next session.
   low gamma / high gamma: SqueezeMetrics GEX/price^2 percentile (252 days) below 1/3 / above 2/3.
   put rich / cheap: next-expiry (1-3 sessions) 16-delta SPY put IV / about-7-day 16-delta put IV, percentile above 2/3 / below 1/3.
   breach: SPY closed below the 10-delta next-expiry strike seen at the prior close.
   IV over realised: next-expiry IV above 20-day realised volatility.
   Uses: no new puts / 0.30-delta puts / 0.12-delta puts / no calls / calls also on these days / roll only on these days / sell assigned shares.
Worth adding only if CAGR and Sharpe both beat the plain strategy in BOTH periods, and at most 5% of time-shifted copies do as well in held-back Sharpe. With 42 tries, a pass still needs a caution.
Not testable here: 2026 (no free quotes), the live overlays and BTC sleeves (they use cash and margin too), the 15:50 fills.

## Added after the first run, before running it
Two wheel rules beat the plain wheel in both periods. Extra checks: (1) the same rules on June 2016 to Feb 2020, never used above, with mega-cap report dates from SEC filings; (2) neighbouring cutoffs; (3) how many trades differ; (4) all 42 rules rerun on time-shifted signals, to see how often luck alone gives a pass.
