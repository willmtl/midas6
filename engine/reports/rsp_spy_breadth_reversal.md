# RSP/SPY breadth reversal after a narrow rally

Script: `engine/experiments/rsp_spy_breadth_reversal.py`, output `rsp_spy_breadth_reversal.txt`.
Signal: SPY up > 3% over L sessions while log(RSP/SPY) fell >= n (narrow rally), then 10 sessions later RSP/SPY up >= u
over 10 sessions (RSP starts outperforming); 20-session lockout. Underlying check: long RSP / short SPY equal dollars,
held H = 10 or 21 sessions, 8 bp round-trip costs. 2011-2026; IS 2020-23, OOS 2024+, pre = 2011-19.

## Results
- Unconditional pair drifts down: H21 median -22 bp IS, -54 bp OOS (equal weight lagged).
- Grid of 8 (L 21/63, n 2/4%, u 0.5/1%): most cells have IS sums negative or tiny n. E.g. H21 L63 n2% u0.5%: n28,
  median -12 bp, IS sum -1103 bp (n11), OOS +595 (n14), pre -338 (n3).
- Only the tightest cell (L63 n4% u1%) is positive in both halves: H21 n11, median +109 bp, IS n3 med +72, OOS n8 med +148,
  best +556, ex-best sum +668. n3 IS, zero pre-2020 signals, best of 8 cells: selection, not evidence.
- Loose cells pay only OOS (2024-26 equal-weight rebounds), losing IS and pre.

## Verdict
Refuted at ETF level: the reversal does not hold in IS 2020-23 (or 2011-19) except in a 3-signal cell. Per the rule,
RSP call spread + SPY put spread not priced (no ThetaData fetch); RSP options are also thin, which would only widen costs.
