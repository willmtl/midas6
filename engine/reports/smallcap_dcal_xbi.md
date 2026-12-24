# Weekly 0.15-delta double calendar on XBI (biotech ETF), 2026-12-24: REFUTED

Question (user: "try everything that worked before but on small cap, especially bio"): does the live weekly double calendar
(0.15-delta ~7d short put + call, same strikes ~30d long, closed at the short expiry, only when VIX closed > 13 the day
before, 1% of equity debit each, 3 of them) work on XBI?

Code: `engine/experiments/smallcap/smallcap_dcal.py XBI` with `ONLY1550=1`, run through `smallcap/_offline.py`.
Data: ThetaData NBBO at 15:50 (chain_1550/XBI, fetched for this test).

Limits of this run:
- The ThetaData key was blocked by another terminal on 2026-12-24 ("Invalid session ID"), so there are no 15:30 chains
  (live trades the calendar at 15:30). These numbers are 15:50 only; the rows the script labels 15:30 are 15:50.
  On QQQ and IWM, 15:30 roughly halves the cost vs 15:50, but that does not close a 12% gap.
- XBI chains for 2024-08-16..2024-12-31 are missing (fetch blocked by the same key problem), so 2024 has only 15 cycles.

## Result (250 cycles with VIX > 13; return on debit per cycle, fees in)

| fill | all mean / median / win | IS 2020-23 mean / median | OOS 2024+ mean / median | best 5 cycles | sum without top 5 |
|---|---|---|---|---|---|
| mid | +3.1% / +0.5% / 51% | +3.8% / -0.5% | +2.1% / +0.8% | +128 +103 +88 +63 +61% | +3.32 |
| 25% toward natural | -4.7% / -5.6% / 40% | -1.9% / -4.1% | -8.9% / -9.2% | +102 +56 +52 +50 +48% | -14.94 |
| half | -11.6% / -11.0% / 28% | -6.8% / -7.6% | -18.3% / -19.0% | | -31.31 |
| natural | -23.0% / -21.4% / 16% | -15.5% / -14.3% | -33.8% / -31.5% | | -59.18 |

- Spread cost vs mid: entering costs a median 12.2% of the debit (mean 19.9%) and exiting 7.7% (mean 13.1%). On QQQ and
  IWM at 15:30 that cost is ~1.3%.
- The median is negative at every fill that can actually be traded; 2025 and 2026 are the worst years (at 25% fill:
  -7.0% and -16.3% median per cycle).
- Beside the QQQ live stack (3 calendars, 3% of stack equity per week, 25% fill): weekly correlation -0.20, but the stack
  goes from 44.90% / 2.36 / -10.98% to 37.38% / 1.96 / -11.12% (CAGR / Sharpe / max drawdown). The OOS Sharpe drops
  2.24 -> 1.61. The negative correlation does not pay for the cost.
- The "XBI calendars alone" column is meaningless (the $ size follows the growing stack equity on a fixed 1M book, so it goes
  below zero); ignore it.

Verdict: refuted. Even at mid the median cycle is about flat, and the XBI bid/ask (7d options 3-6% OTM: 16% of mid,
see smallcap_etf_liquidity.md) eats the whole edge. Not worth a 15:30 rerun.

## Rerun with full 2024 data (2026-12-24, later)
2024 H2 chains fetched (thetadata Python library, `THETA_DIRECT=1`), rerun without `_offline.py`, still 15:50 quotes.
260 cycles. Mid: OOS mean +0.96% / median +0.85% / win 52%, top 5 = 294% of the sum. 25% toward natural: all mean -3.35% /
median -4.70% / win 41%; IS +0.02% / -3.99%; OOS -7.47% / -5.16%; 2026 median -17.1%. Verdict unchanged: refuted.
