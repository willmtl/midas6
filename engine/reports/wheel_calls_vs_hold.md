# Wheel: covered call vs holding the assigned shares (2026-12-24)

Script: `engine/experiments/wheel_calls_vs_hold.py`. Output: `engine/reports/data/wheel_calls_vs_hold.txt`.
Final QQQ wheel (0.20-delta 7-day puts, earnings skip, roll; as in wheel_call_tiers.py); only the call rule on assigned shares changes.
CAGR / Sharpe / max DD, %. In-sample <= 2023, out-of-sample 2024+. Tails = sum of the 10 worst / best daily returns.

| call rule | all | in-sample | out-of-sample | worst 10 days | best 10 days | CAGR without best 10 days |
|---|---|---|---|---|---|---|
| never sell a call (hold the shares) | 20.92 / 0.94 / -34.68 | 23.11 / 0.98 / -34.68 | 18.14 / 0.88 / -22.39 | -52.5 | 63.7 | 10.44 |
| live: 0.50-delta call on down+intra days, else none | 31.46 / 1.77 / -10.48 | 33.57 / 1.83 / -10.48 | 28.78 / 1.68 / -9.62 | -45.4 | 64.1 | 20.01 |
| 0.50-delta call every day | 13.90 / 1.40 / -10.97 | 12.89 / 1.36 / -6.33 | 15.22 / 1.45 / -10.97 | -35.8 | 40.5 | 7.48 |

## Verdict: confirmed. The live weak-day covered call beats holding the shares.
- +10.5 CAGR points, Sharpe 1.77 vs 0.94, max DD -10.5% vs -34.7%; holds in-sample and out-of-sample.
- Not a few big wins: same best-10-day sum (64.1 vs 63.7), fewer bad days (-45.4 vs -52.5), and without the best 10 days 20.0 vs 10.4.
- Why: the call is sold only when QQQ is below its 50-day EMA, with negative Sortino and a red day. An at-the-money call then
  gets the shares called away near the strike in weak stretches (premium plus exit), and the wheel goes back to selling puts.
  Holding through those stretches is where the -34.7% drawdown comes from.
- Selling the call every day caps the upside (best 10 days 40.5) and loses CAGR: the timing is the edge, not the premium.
- Contrast: on the RSI(2) dip-buy sleeve and the flagship book, every call structure lost to holding
  ([rsi2_atm_call.md](rsi2_atm_call.md), [rsi2_call_variants.md](rsi2_call_variants.md), [flagship_covered_call.md](flagship_covered_call.md)):
  those hold only after a dip or a pick, when the rebound drift is priced into the call.
