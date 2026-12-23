# Initial balance breakout (RIP Backtest, NQ/ES futures), 2026-12-23: REFUTED on QQQ/SPY/IWM

**Source:**
- ripbacktest.com, `ibb_spec.md`, frozen 21 Oct 2026.
- NQ 2020-Sep 2026: PF 1.10 (X1) / 1.12 (CLOSE), gross +0.044 R against a 0.007 R cost. Passed 4 of 6 gates ("No proven edge").
- ES: costs exceed the gross; 1 of 6 gates.

**Rules (`engine/experiments/ib_break.py`):**
- IB = 9:30-10:29 high/low on 1m bars.
- From 10:30, stop entries at the IB high (long) and IB low (short); the first one touched is the trade; one a day; no entry after 13:30.
- X1: stop at the other IB side, target 1x IB extension. CLOSE: stop at the other side, no target.
- Exit at the 15:59 close. 1 bp a side.

**Results (`ib_break.txt`; 1m RTH 2020-2026, about 1,500-1,600 trades each):**

| | mean/trade | t | PF | gross R | dev 20-23 | val 24-Q1'25 | hold Apr25+ |
|---|---|---|---|---|---|---|---|
| QQQ X1 | -0.3 bp | -0.15 | 0.99 | +0.031 | -0.4 bp | -0.5 bp | +0.2 bp |
| QQQ CLOSE | -0.0 bp | -0.01 | 1.00 | +0.025 | -0.7 bp | -0.3 bp | +1.8 bp |
| SPY X1 | -2.1 bp | -1.51 | 0.91 | -0.004 | -3.0 | -1.7 | -0.3 |
| IWM X1 | -0.2 bp | -0.08 | 1.00 | +0.029 | -0.5 | -0.7 | +1.0 |

**Findings:**
- QQQ's gross R (+0.031) is close to RIP's NQ (+0.044). In price terms that is only about +1.7 bp a trade, which a 1 bp a side cost erases. At 2 bp: -2.3 bp, t -1.21.
- Long side only: QQQ CLOSE +2.2 bp (t 0.80); shorts -2.6 bp. Same split as RIP's.
- Positive years: only 2022 is clearly positive (QQQ +6.7/+9.7 bp). The rest sit around zero. No tail to isolate: the total is about zero.
- SPY is negative in every period, which matches RIP's ES result.

**Verdict:** Not an edge for ETF execution. Even at NQ futures costs it would be about +1.4 bp a trade with t < 1. Not tested in the mix.
