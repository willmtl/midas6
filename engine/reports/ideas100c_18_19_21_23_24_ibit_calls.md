# Ideas 18, 19, 21, 23, 24: IBIT covered-call variants on the BTC sleeve (2026-12-26)

Script: `engine/experiments/ideas100c/n_ibit.py` (harness `bh.py`; Docker, `deck-stack exec backend`). IBIT 15:50 call chain,
Black-Scholes IV / delta by call-price bisection at the IBIT close, strikes by delta, sold at the bid.

IBIT options start 2024-11, so every variant only changes OOS 2024+; IS 2020-23 is identical to the baseline by construction,
and the strict goal (beat the baseline in IS too) cannot pass. The fair comparator is the covered-call lead (idea 47: a weekly
0.20-delta, ~7 DTE call every Friday a BTC sleeve leg is held, on both legs).

Baseline (rerun main, main weights): 60.3 / 2.66 / -12.4; IS 70.5 / 2.93; OOS 48.1 / 2.29; without the top 10 days 49.9 / 2.39.

| row | full | OOS CAGR / Sharpe | ex-top10 CAGR / Sharpe | vs lead 47 (OOS CAGR / Sharpe) |
| --- | --- | --- | --- | --- |
| 47 lead: weekly 0.20 call, both legs (19 calls a leg, median +48 bp, 95% hit) | 60.9 / 2.68 | 49.3 / 2.34 | 50.4 / 2.42 | - |
| 18 no call near a breakout | 60.4 / 2.66 | 48.1 / 2.29 | 49.9 / 2.39 | -1.1 / -0.05 |
| 19 monthly 0.15-delta (21-30 DTE) | 60.7 / 2.68 | 48.9 / 2.32 | 50.2 / 2.41 | -0.4 / -0.02 |
| 21 gated leg only | 60.6 / 2.67 | 48.6 / 2.31 | 50.1 / 2.40 | -0.7 / -0.03 |
| 21 ungated leg only | 60.7 / 2.68 | 48.8 / 2.32 | 50.2 / 2.41 | -0.5 / -0.02 |
| 23 call only when IV >= DVOL + 3 | 60.4 / 2.67 | 48.3 / 2.30 | 50.0 / 2.40 | -0.9 / -0.04 |

## Per idea

- **18, no call near a breakout** (BTC prior close within 3% of its 20-day high, or a +8% week). Skips 16 of 19 Fridays and leaves 3 calls,
  so it falls back to the baseline. The lead's calls on breakout Fridays were the good ones: 32 calls, median +48 bp, sum +16.3%,
  worst +24 bp. Non-breakout Fridays: 6 calls, median +25 bp, worst -55 bp. Refuted. The rule removes the calls that pay.
- **19, monthly 0.15-delta call:** 11 calls a leg, median +59 bp, 100% winners, sum +5.9% per $1, against +8.5% for weekly. Never capped
  (weekly capped -0.5%). Less total premium: -0.4 OOS CAGR vs the lead. Refuted; keep weekly.
- **21, which slice to overwrite:** either leg alone gives about half the lead's gain. Overwriting both legs (the lead) is best. Refuted.
- **23, sell only when IV is rich to DVOL:** the 0.20 call's IV sits a median 5.2 points under DVOL and is >= DVOL + 3 on only 8% of
  Fridays. That leaves 2 calls (fragile, n = 2): -0.9 OOS CAGR vs the lead. Refuted.
- **24, weekend inside the call's life:** IBIT expiries fall on Friday 109, Wednesday 45, Monday 42, Thursday 17, Tuesday 17. Over 59 weeks with
  both (a 0.20-delta call either way), the Friday-sold ~7 DTE call vs the Monday-sold call to the same Friday:
  - credit median 58 vs 47 bp of spot; P&L median +57 vs +44 bp; sum -1.8% vs -11.1% (every week, not only weeks the sleeve
    is held; worst week -18.5% vs -16.6%).
  - Friday minus Monday: median +11 bp a week; by year 2024 +2.7%, 2025 +8.8%, 2026 -2.2%. Bid-ask 7.6% vs 6.7% of mid.
  - Verdict: the weekend premium is paid. Keep selling on Friday, no change.

**Net:** no variant beats the plain weekly 0.20 call on both legs. The lead stays as it was (OOS only, paper-trade).
