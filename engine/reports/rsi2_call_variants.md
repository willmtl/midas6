# Calls on the RSI(2) dip-buy sleeve other than a plain covered call (2026-12-24)

Script: `engine/experiments/rsi2_call_variants.py`. Full output: `engine/reports/data/rsi2_call_variants_{1550,eod}.txt`.
Goal: find any call structure that beats just holding the shares on the sleeve's trades (entry close, exit at the first close above the 5-day mean).
Plain covered calls by delta and expiration were already refuted in [rsi2_atm_call.md](rsi2_atm_call.md).

## Verdict: refuted. No call structure beats holding the shares, in-sample and out-of-sample.

Sums of per-trade returns (% of entry close), touch fills (buy at ask, sell at bid). In-sample = before 2025, out-of-sample = 2025+.

### 15:50 quotes (SPY QQQ IWM XLK, 208 trades): hold shares 141.9 (in-sample 92.7, out-of-sample 49.2), median 1.05, win 73%

| variant | sum | in-sample | out-of-sample | note |
|---|---|---|---|---|
| stock replacement, call delta 0.9 45d (spare cash in BIL) | -22.0 | -27.6 | 5.6 | |
| stock replacement, delta 0.8 45d | -13.2 | -18.7 | 5.5 | |
| stock replacement, delta 0.7 45d | -12.2 | -14.9 | 2.7 | 7d/14d/30d and delta 0.5 no better |
| covered call only when implied vol / realized vol >= 1.0–1.5 | 137–143 | <= 92.7 | <= 49.2 | quartiles 1.16 / 1.37 / 1.65 |
| covered call only when implied vol < 0.15 / 0.20 / 0.25 | 129–143 | 91–94 | 45.6–49.5 | |
| covered call struck at the 5-day mean (exit level), 5d | 143.9 | 95.7 | 48.2 | noise: other expirations lower |
| at-the-money call sold at the exit, 5d (extension) | +16.2 | 0.3 | 15.9 | just holding 5 more days: +55.3 |
| delta 0.30 call sold at the exit, 5d | +16.5 | -0.7 | 17.2 | |

### End-of-day quotes (14 ETFs, 722 trades): hold shares 299.2 (in-sample 158.6, out-of-sample 140.6)

| variant | sum | in-sample | out-of-sample |
|---|---|---|---|
| stock replacement, delta 0.9 45d | -1806.4 | -1435.9 | -370.5 |
| stock replacement, delta 0.5 7d | | -560.1 | -184.0 |
| covered call delta 0.20 3d only when implied vol < 0.15 | 294.8 | 155.6 | 139.2 |
| covered call delta 0.20 3d only when implied vol / realized vol >= 1.0 | | | 131.1 |
| delta 0.30 call sold at the exit, 5d (extension) | +22.8 | 11.3 | 11.5 | 
| at-the-money call sold at the exit, 5d | -71.0 | -59.9 | -11.1 |

End-of-day spreads are wide (see rsi2_atm_call.md), so these mostly measure friction; the 15:50 rows are the test.

## Why
- Stock replacement: deep in-the-money calls at dip entries still carry ~0.4% extrinsic plus the spread, and implied vol falls as the dip
  rebounds (vol crush), so the long call loses even on winning trades.
- Covered calls: the rebound drift the sleeve harvests is mostly priced into the call; selling it gives the drift up for a premium
  that does not cover it. Filters by implied vol level or implied/realized ratio do not find a subset where it pays.
- Call at the exit: positive only because QQQ-family ETFs drift up (beta); simply holding the shares longer earns more.

## Not done
- 15:50 quotes for the other 11 ETFs: ThetaData terminal returned "UNAUTHENTICATED: Invalid session ID" all session.

## Addendum: stock replacement only when calls are cheap (entry implied vol / realized vol < 0.9 / 1.0 / 1.1), 15:50
Every row below holding (best: delta 0.8 30d at ivrv < 0.9, used on 3% of trades: 139.8 vs 141.9; in-sample 90.8 vs 92.7,
out-of-sample 48.9 vs 49.2). Cheap-looking implied vol at a dip still falls further as the dip rebounds. Refuted.
