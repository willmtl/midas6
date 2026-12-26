# New idea 14: cross-underlying double calendar (QQQ shorts, SPY longs) (2026-12-26)

**Verdict: REFUTED.** Moving the long legs to SPY does not fix the weekly double calendar; both lose money at full
bid/ask fills, and the cross version is worse out of sample and blows up when QQQ outruns SPY.
- Base (QQQ 0.15-delta double calendar, 7/30 DTE, 3% debit): -4.07% CAGR / -1.05 Sharpe / -29.8% DD, IS -1.69, OOS -0.31.
  Cross (SPY longs, same delta as the base's long legs, beta 1.26 scaling): -3.35% / -0.49 / -29.3%, IS -0.03 but
  OOS -1.08 (worse than base), worst week -4.22 vs -2.01.
- The QQQ short legs carry ~30% more IV than the SPY longs, but that is mostly term structure (7 vs 30 DTE), not a
  cross-underlying edge. The basis risk dominates: QQQ-beats-SPY-by-2% cycles (n 14) cross median -49.7% of debit
  (base +4.7%); tech-only selloffs (n 13) cross worst -140.7% of debit (losses beyond the debit) vs base -67.1%.
- Gate (cross only when the IV gap is above its IS median): -3.37% / -0.64, OOS -0.77. Not better.
- Caveat: the base calendar itself loses in this harness because all four legs cross the spread (buy ask / sell bid);
  the live leg works with mid limits. The comparison is like for like, so the verdict on the SPY swap stands.

Method: `engine/experiments/ideas100b/n14_xcal.py`; Friday 15:50 chain_1550 QQQ and SPY quotes, Black-Scholes deltas,
shorts sold at the bid / settled at intrinsic on the 16:00 short-expiry close, longs bought at the ask and sold at the
bid on the short expiry day; 3% of equity debit per cycle, returns booked in the week of the short expiry.

```
Fridays with QQQ and SPY 15:50 chains: 349 (2020-01-03 .. 2026-12-11); beta median 1.26
cycles with both versions: 250
base: QQQ double calendar 0.15d 7/30 DTE       CAGR  -4.07 Shrp -1.05 DD  -29.80 | IS -1.69 OOS -0.31 | -top5wk -1.61 | worst wk  -2.01 | yrs 2020:0.6 2021:-3.6 2022:-2.3 2023:-1.9 2024:-0.5 2025:0.6 2026:-1.3
cross: QQQ shorts, SPY longs beta-scaled       CAGR  -3.35 Shrp -0.49 DD  -29.29 | IS -0.03 OOS -1.08 | -top5wk -0.92 | worst wk  -4.22 | yrs 2020:1.3 2021:-0.5 2022:-0.8 2023:-0.4 2024:-1.1 2025:0.5 2026:-2.5
  base : debit median  194.5 bp of spot | cycle P&L/debit median   -5.6% p10  -27.6% p90   20.2% worst  -67.1% | P&L bp of spot median   -9.6 worst  -207.8
  cross: debit median  177.5 bp of spot | cycle P&L/debit median   -1.9% p10  -50.6% p90   35.4% worst -140.7% | P&L bp of spot median   -3.8 worst  -268.5
  QQQ short IV / SPY long IV - 1 (same delta): median  29.7%
tech-only selloff cycles (QQQ - SPY < -2%): n 13
  base : P&L/debit median  -22.0% worst  -67.1% sum  -264.9%
  cross: P&L/debit median  -11.8% worst -140.7% sum  -296.1%
QQQ beats SPY by >2%: n 14 | base median    4.7% sum    72.9% | cross median  -49.7% sum  -440.1%
|QQQ-SPY| <= 2%: n 223 | base median   -5.2% sum  -752.1% | cross median   -1.1% sum    -3.6%
gate: cross when QQQ/SPY IV gap > IS median 28.5% CAGR  -3.37 Shrp -0.64 DD  -25.20 | IS -0.55 OOS -0.77 | -top5wk -1.14 | worst wk  -3.51 | yrs 2020:0.4 2021:-1.2 2022:-0.7 2023:-0.8 2024:-0.8 2025:0.3 2026:-2.0
```
