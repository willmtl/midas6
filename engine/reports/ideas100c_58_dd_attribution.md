# Idea 58: top-10 drawdown attribution of the rerun main strategy (2026-12-26). The stack drives the drawdowns.

Script: `engine/experiments/ideas100c/n58_ddattr.py` (main weights, rerun live stack). Each leg's P&L is measured from
peak to trough, as a percent of the starting equity.

| episode | days | drawdown | biggest loser (share of the loss) |
| --- | --- | --- | --- |
| 2024-03-04 -> 04-19 | 33 | -12.4% | stack 62% (buyback -1.9, BTC sleeves -2.4) |
| 2020-09-01 -> 09-18 | 12 | -11.6% | stack 74% (-8.9) |
| 2020-03-03 -> 03-23 | 14 | -8.9% | bull call 38% (buyback -3.1, shares -2.2) |
| 2025-04-02 -> 04-08 | 4 | -8.5% | stack 78% |
| 2022-01-13 -> 01-27 | 9 | -8.1% | stack 71% |
| 2026-05-05 -> 06-10 | 25 | -7.7% | stack 47% (buyback -3.2) |
| 2022-10-31 -> 11-21 | 15 | -7.6% | buyback 62% (-4.8; BTC capitulation -3.1) |
| 2022-06 | | -7.6% | stack 75% |
| 2021-10-20 -> 12-03 | 31 | -6.3% | stack 44% |
| 2021-03 -> 05 | | -6.4% | stack 45% |

**Who owns the losses:**
- The stack owns more than 40% of the loss in 8 of the 10 episodes.
- The buyback leg does so in 1 of 10.
- The bull call leg does so in none (it is the largest single loser in 2020-03, at 38%).
- The kill test (a leg owns more than 40% in at least 3 episodes) is passed by the stack.

**Share of total P&L by leg:**
- IS: stack +82, BTC sleeve +30, shares +27, BTC capitulation +19, BTC sleeve gated +18, buyback +16, bull call +13.
- OOS: stack +55.

**Conclusion:** drawdown work should target the stack (put-sale sizing, the volatility-curve gate), not the leg caps.
Idea 53 below confirms that a name cap costs CAGR.
