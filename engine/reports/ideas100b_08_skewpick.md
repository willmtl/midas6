# New idea 8: call-skew-picked bull call deltas (2026-12-26)

**Verdict: REFUTED.** Picking the bull call deltas by call skew does not beat simply keeping 0.50/0.25.
- Skew pick 4.94% CAGR / 0.36 Sharpe / -33.7% DD (IS 0.71, OOS 0.03, -top5 0.02) vs fixed 0.50/0.25 5.40% / 0.39 /
  -34.5% (IS 0.76, OOS -0.00, -top5 0.06). Lower CAGR and Sharpe in the full sample and in-sample; OOS +0.03 is noise
  (both near zero).
- The rule chose 0.50/0.25 on 77% of 64 entries, so it is mostly the fixed spread; the 0.40/0.15 switches cost money.
  Fixed 0.40/0.15 3.50% / 0.27; the reverse rule (control) 4.29% / 0.30. No ordering that would point to a skew edge.
- Gap-up weeks (QQQ +3%, n 65): same as fixed (median 1.87%); down >3% weeks slightly smaller median loss (-1.81% vs
  -2.81%) but the sum is about equal.
- Only ~65 positions in 7 years: any difference this small is inside the noise.

Method: `engine/experiments/ideas100b/n08_skewpick.py` (+ `_bc.py`); Fridays with QQQ above its 50-day mean (prior
close), QQQ chain_1550 15:50 calls, expiry nearest 30 DTE, strikes by Black-Scholes delta, buy at the ask / sell at the
bid, 5% of equity debit, held to expiry (intrinsic on the 16:00 close), marked at the mid; skew median expanding (past
entries only).

```
Fridays with a skew reading: 349; skew (25d call IV - 50d call IV) median -2.12 vol pts, p10 -4.02 p90 -0.91
fixed 0.50/0.25                                CAGR   5.40 Shrp  0.39 DD  -34.53 | IS  0.76 OOS -0.00 | -top5wk  0.06 | worst wk -10.62 | yrs 2020:0.9 2021:0.6 2022:-1.0 2023:1.8 2024:0.7 2025:0.9 2026:-1.7
fixed 0.40/0.15                                CAGR   3.50 Shrp  0.27 DD  -34.53 | IS  0.31 OOS  0.22 | -top5wk -0.05 | worst wk -14.59 | yrs 2020:0.0 2021:0.3 2022:-0.9 2023:1.3 2024:0.6 2025:1.2 2026:-1.4
skew pick (sell the richer wing)               CAGR   4.94 Shrp  0.36 DD  -33.71 | IS  0.71 OOS  0.03 | -top5wk  0.02 | worst wk -10.58 | yrs 2020:1.0 2021:0.5 2022:-0.9 2023:1.7 2024:0.6 2025:0.9 2026:-1.5
reverse pick (control)                         CAGR   4.29 Shrp  0.30 DD  -35.35 | IS  0.41 OOS  0.20 | -top5wk -0.03 | worst wk -14.59 | yrs 2020:0.1 2021:0.4 2022:-1.0 2023:1.4 2024:0.6 2025:1.3 2026:-1.5
  skew pick chose 0.50/0.25 on 77% of entries (n 64)
  fixed 0.50/0.25                          QQQ up >3% weeks n 65: median  1.87% sum  142.6% | QQQ down >3% weeks n 51: median -2.81% sum -122.5%
  skew pick (sell the richer wing)         QQQ up >3% weeks n 65: median  1.87% sum  144.7% | QQQ down >3% weeks n 51: median -1.81% sum -118.9%
```
