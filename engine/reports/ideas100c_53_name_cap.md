# Idea 53: combined 12% per-name cap across buyback and shares (2026-12-26). Refuted.

Script: `engine/experiments/ideas100c/n53_cap.py`. Baseline: rerun main 60.3 / 2.66 / -12.4 (IS 70.5 / 2.93, OOS 48.1 / 2.29).

## Setup

- **Shares leg:** 72% weight, 3.6% per open pullback trade.
- **Buyback leg:** 22% weight. 373 buyback days, median 1 name per day.
- **Concentration:** the per-name buyback slice is above 12% on 267 days.

## Results

- **Overlap:** no open shares trade is ever in a buyback name on the same day. The combined cap is therefore identical to
  the buyback-only cap (the earlier goal_dd lead).
- **Performance:** 59.2 / 2.66 / -11.7 (IS 70.0 / 2.95, OOS 46.4 / 2.26).
- **Goal vs baseline:** IS -0.5 CAGR / +0.02 Sharpe, OOS -1.8 / -0.03, ex-top-10 -1.2 / -0.00. Fails.
- **Capital use:** the cap keeps 67% of the buyback slice on average.

**Verdict:** refuted. The cap buys 0.7 points of drawdown for about 1.1 CAGR. Idea 58 shows the drawdowns are mostly the stack's.
