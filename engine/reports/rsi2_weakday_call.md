# The live wheel's call timing on the RSI(2) dip-buy sleeve (2026-12-24)

Script: `engine/experiments/rsi2_weakday_call.py`. Output: `engine/reports/data/rsi2_weakday_call_{1550,eod}.txt`, CSVs alongside.
Idea: on the wheel, a call sold only on weak days (adj close < EMA50, residual DD score < 0, red day) beats holding the shares
([wheel_calls_vs_hold.md](wheel_calls_vs_hold.md)). Same rule on every held day of a sleeve trade, one call at a time, at the bid;
called at expiry = trade ends at the strike; open at the sleeve's exit = bought back at the ask.

## Verdict: refuted. Below holding in-sample and out-of-sample for every variant.

15:50 (SPY QQQ IWM XLK, 208 trades), sum of per-trade % | in-sample (< 2025) | out-of-sample. Hold shares 141.9 | 92.7 | 49.2.

| rule | delta 0.50 3d | delta 0.50 7d | delta 0.30 3d | delta 0.30 7d |
|---|---|---|---|---|
| weak days | 118.2 (76.7 / 41.6) | 125.6 (81.4 / 44.2) | 133.4 (88.3 / 45.1) | 135.2 (89.3 / 45.9) |
| weak days, not the entry day | 113.7 (74.4 / 39.3) | 121.8 (79.8 / 42.0) | 131.1 (88.5 / ...) | see output |
| every held day | ... (50.1 / 28.5) | 99.8 (63.4 / 36.4) | 121.6 (79.7 / 41.9) | 131.9 (87.3 / 44.7) |

End-of-day (14 ETFs, 722 trades): hold 299.2 (158.6 / 140.6); weak 0.30 3d 104.8, weak 0.50 7d -92.6, every 0.30 7d -72.9.

Why it fails here but works on the wheel: the sleeve already exits fast (first close above the 5-day mean, ~3-5 sessions),
so the call adds no exit the sleeve lacks; it only caps the rebound the sleeve is built to catch. On the wheel the shares have
no other exit, so the weak-day call is the exit.
