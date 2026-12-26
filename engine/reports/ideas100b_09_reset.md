# New idea 9: bull call delta reset (2026-12-26)

**Verdict: REFUTED.** Resetting the bull call when the long leg reaches 0.80 delta turns a small winner into a loser:
gated 5% debit, hold 5.40% CAGR / 0.39 Sharpe / -34.5% DD (IS 0.76, OOS -0.00) vs reset -0.24% / 0.07 / -33.6%
(IS -0.18, OOS 0.36); without the top 5 weeks -0.30 vs 0.06.
- 41 resets; reset minus hold over the 102 weeks where they differ sums to -38.5%. Each reset pays two more spread
  crossings and re-buys at-the-money premium in the same short expiry, while the held spread was already near max value
  with little left to lose; the rally continuation it buys (up >3% weeks median 2.03% vs 1.87%) is too small.
- The OOS Sharpe is higher (0.36 vs -0.00) but IS is far worse and full-sample CAGR and Sharpe are lower; it does not hold in both halves.
- 0.90 trigger: 0.34% / 0.11. Ungated: hold 6.41% / 0.42 vs reset 0.80 -4.13% / -0.12, reset 0.90 -0.06% / 0.10.

Method: `engine/experiments/ideas100b/n09_reset.py` (+ `_bc.py`); daily loop over QQQ chain_1550 15:50 calls, deltas by
Black-Scholes from the mid, buy at the ask / sell at the bid, expiry at intrinsic on the 16:00 close, marked at the mid,
Friday-to-Friday weekly returns; trend gate on the prior close.

```
QQQ 15:50 call chain days: 1750 (2020-01-02 .. 2026-12-17)
base: hold bull call 0.50/0.25 (gated)         CAGR   5.40 Shrp  0.39 DD  -34.53 | IS  0.76 OOS -0.00 | -top5wk  0.06 | worst wk -10.62 | yrs 2020:0.9 2021:0.6 2022:-1.0 2023:1.8 2024:0.7 2025:0.9 2026:-1.7
reset at long delta 0.80 (gated)               CAGR  -0.24 Shrp  0.07 DD  -33.60 | IS -0.18 OOS  0.36 | -top5wk -0.30 | worst wk  -8.69 | yrs 2020:0.3 2021:0.1 2022:-1.4 2023:-0.3 2024:1.1 2025:0.8 2026:-1.3 | resets 41
  base hold                                QQQ up >3% weeks n 65: median  1.87% sum  142.6% | QQQ down >3% weeks n 51: median -2.81% sum -122.5%
  reset 0.80                               QQQ up >3% weeks n 65: median  2.03% sum  144.8% | QQQ down >3% weeks n 51: median -1.71% sum -102.7%
  reset minus hold, weekly: weeks differing 102, sum -38.5%, best 7.82% worst -8.87%
reset at long delta 0.90 (gated)               CAGR   0.34 Shrp  0.11 DD  -29.77 | IS  0.13 OOS  0.08 | -top5wk -0.27 | worst wk  -9.91 | yrs 2020:-0.0 2021:0.2 2022:-1.4 2023:1.0 2024:1.2 2025:0.2 2026:-1.5 | resets 21
base: hold bull call 0.50/0.25 (ungated)       CAGR   6.41 Shrp  0.42 DD  -35.01 | IS  0.42 OOS  0.42 | -top5wk  0.16 | worst wk -10.62 | yrs 2020:1.5 2021:0.8 2022:-3.0 2023:1.4 2024:1.4 2025:0.2 2026:-0.5
reset at long delta 0.80 (ungated)             CAGR  -4.13 Shrp -0.12 DD  -47.36 | IS -0.03 OOS -0.23 | -top5wk -0.48 | worst wk  -7.17 | yrs 2020:0.6 2021:0.6 2022:-2.6 2023:0.5 2024:0.1 2025:-0.7 2026:-0.2 | resets 54
reset at long delta 0.90 (ungated)             CAGR  -0.06 Shrp  0.10 DD  -34.24 | IS  0.28 OOS -0.12 | -top5wk -0.23 | worst wk  -8.59 | yrs 2020:0.8 2021:0.6 2022:-2.2 2023:1.4 2024:0.8 2025:-0.8 2026:-0.6 | resets 34
```
