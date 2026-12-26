# Ideas 20, 17, 40: BTC leg ideas on the rerun main strategy (2026-12-26)

Script: `engine/experiments/ideas100c/n_crypto.py` (harness `bh.py`).
Baseline: rerun main at main weights, 60.3 / 2.66 / -12.4 (IS 70.5 / 2.93, OOS 48.1 / 2.29, ex best 10 days 49.9 / 2.39);
see `ideas100c_00_baseline_rechecks.md`. All option prices are IBIT 15:50 quotes; strikes are picked by Black-Scholes delta.

## 20. Covered call on the BTC capitulation sleeve (0.20-delta, 14 DTE). Untestable.

- **Exposure:** the capitulation leg was held 613 sessions in total, but only 12 since IBIT options listed (2024-11).
- **Calls:** one call was possible (2026-12-11, +133 bp; at 7 DTE +84 bp).
- **Effect:** the portfolio is unchanged to one decimal.
- **Verdict:** too few events to judge. Re-run when the leg has traded through 10 or more Fridays with IBIT options.

## 17. Covered-call delta set by the prior day's Deribit DVOL. Refuted.

**Rule:** 0.10 delta when DVOL is below 45, 0.20 at 45-60, 0.30 above 60. Of 103 Fridays, 56 got 0.10, 37 got 0.20 and 10 got 0.30.

| variant | median per call | hit rate | sum per $1 | main weights | vs fixed 0.20 (OOS) |
| --- | --- | --- | --- | --- | --- |
| fixed 0.20 delta | +48 bp | 95% | +8.5% | 60.9 / 2.68 | (comparator) |
| DVOL delta (0.10 / 0.20 / 0.30) | +23 bp | 95% | +7.2% | 60.8 / 2.68, OOS 49.0 / 2.33 | -0.3 CAGR / -0.01 Sharpe |
| gentler gate (0.15 / 0.20 / 0.25) | | | | 60.8 / 2.68 | -0.1 / -0.01 |

- **Verdict:** both versions still beat the baseline OOS, but neither beats the fixed 0.20 call.
- **Why:** low DVOL mostly moves the strike further out and gives up premium.

## 40. Where a BTC leg's capital goes on its idle days. Refuted: the stack is the best home.

- **Idle share of each leg:** 64-72% of sessions.
- **Method:** each alternative replaces the stack only on that idle slice, so gross use is unchanged at 98%.

| idle slice goes to | full CAGR / Sharpe / DD | IS CAGR vs baseline | OOS CAGR vs baseline |
| --- | --- | --- | --- |
| stack (main strategy today) | 60.3 / 2.66 / -12.4 | | |
| T-bills | 34.7 / 2.15 / -8.7 | -29.0 | -21.8 |
| GLD | 43.0 / 1.91 / -18.9 | -25.9 | -7.1 |
| GLD, refit | 42.4 / 2.65 / -8.8 | -24.8 | -11.8 |
| spot BTC + weekly IBIT call | 45.3 / 1.01 / -54.1 | -9.0 | -21.3 |

**Verdict:** routing idle capital to the stack is worth about 25 points of CAGR, so keep it.
