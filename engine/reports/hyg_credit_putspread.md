# HYG put spread when credit weakens ahead of equities

**Verdict: refuted.** The signal doesn't predict equity stress, and HYG put spreads lost on all 9 signal trades.
Benchmark: hedged QQQ stack plus the 4%-day pullback sleeve (`gb`, 42.15 CAGR / Sharpe 2.49 / DD -10.98).

Script: `engine/experiments/hedge_tests/hyg_credit_putspread.py` (shared helpers in `hedge_tests/common.py`). Raw output: `hyg_credit_putspread.txt`.

## Setup
- Signal: the 20d change in log(HYG/IEF) is at or below the 10th percentile of its trailing 252d window (lagged), while QQQ is within 3% of its 63d high, i.e. credit cracks while equities hold up. Data from 2020-03 on; 68 signal days, 19 runs (43 IS / 25 OOS).
- Why a proxy: FRED serves HY OAS (BAMLH0A0HYM2) only from 2023-12. On 2024+, the proxy correlates 0.75 with the 20d OAS change. On signal days the median OAS change is +9bp, against -3bp on all days.
- Trades: 0.5% of equity of premium per trade, first expiry at least 30 DTE, held to expiry, one open at a time. Buy at the ask, sell at the bid.
  - HYG legs come from the EOD chain (no 15:50 chain is cached for HYG). The variants are ATM/-4% and 98/94.
  - For comparison, the same premium goes into QQQ spreads (ATM/-10%, 97/87) on the same dates, from the 15:50 chain.
  - A control buys HYG ATM/-4% every month.

## Results
- **No lead.** QQQ 21d forward p10 is -0.91% on signal days vs -6.85% on all days (IS), and -4.46% vs -5.13% (OOS). The signal days are, if anything, *safer*. HYG itself rises after the signal: median +0.26% IS and +0.72% OOS, vs about 0 on all days, so credit dips mean-revert.
- **HYG spreads**: 9 trades, 0 wins in both variants. Return on premium was -3.67 IS / -4.92 OOS and -5.32 / -5.00, an equity cost of -4.3 to -5.2 pt. Beside the base, Sharpe falls to 2.44-2.45 (OOS 2.28-2.32 vs 2.37) and the worst month to -4.3/-4.5.
- **QQQ spread, same dates**: ATM/-10% gives Sharpe 2.51 vs 2.49 and equity P&L +0.01 pt. OOS +3.25 comes from 1-2 trades (best +4.30x premium; median -1.00, 3/9 wins) and IS is -3.22. That is noise, not an edge.
- **Monthly HYG control**: -19.9 pt, Sharpe 2.18, OOS 1.91. Unconditional HY protection is pure drag.
- **Tails**: in the base's 8 worst months, the HYG spreads paid 0 or lost (2024-07: -0.50/-0.73). The QQQ spread paid only +0.39 in 2024-07.

## Why
HY spreads in 2020-26 widened together with equities, not before them (2020-03, 2022). Isolated credit dips with QQQ near its high were noise and mean-reverted. HYG's low vol also makes 30-DTE put spreads expensive relative to the moves that actually happened.

## Caveats
- With n=9 per variant, only a robust signal could have shown through; none did.
- HYG used EOD quotes, not 15:50.
- The true OAS series before 2024 is unavailable on free FRED. The ICE/BofA history would need a paid source, but the proxy's 0.75 correlation makes a different answer unlikely.
