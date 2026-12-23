# 7-DTE put credit spreads, VIX buckets, low-cushion skip (videos UG17h1fe3NU / rlHoqOXOHRY)

Source: Option Income Academy, "How I Sell SPX Options Every Week" (UG17h1fe3NU) and its follow-up on skipping
low-cushion weeks (rlHoqOXOHRY). Claim: weekly 7-DTE SPX put credit spreads at about 3-6 delta, with the setup picked
per VIX bucket (<15, 15-20, 20-40, 40+), beat trading every week or only above the 200-day SMA on Sortino. Skipping
weeks whose short strike sits closer to spot than the bucket's median cushion raises returns further.

Test: `engine/experiments/pcs7.py`, raw output in `pcs7.txt`.
- SPY stands in for SPX, using the 15:50 chains 2020-01 to 2026-12.
- Each Friday sell the put nearest 0.05 / 0.10 / 0.20 delta expiring the next Friday. Delta comes from the IV that
  prices the mid.
- Buy the put about 2% of spot lower.
- Fill at the touch (short bid minus long ask) and at mid. Held to expiry and settled at intrinsic.
- Return = P&L / max loss. Account risks max loss = 25% of capital each week; Sharpe does not depend on that level.
- Skipped: the profit-take and stop exits, which need intraday marks.
- Bug fixed during the test: SPY lists daily expiries, so the first run picked Thursday's expiry. That dodged the
  2025-04-04 crash and made 0.05 delta look like Sharpe 4.4 OOS.

Sharpe at the touch (all / 2020-23 / 2024+). SPY buy & hold: 0.54 / 0.36 / 0.88.

| short delta | every week | SPY > SMA200 | VIX < 40 | cushion >= bucket median | best VIX bucket IS, then OOS |
|---|---|---|---|---|---|
| 0.05 | 0.25 / 0.83 / -0.22 | 0.16 / 0.21 / 0.11 | 0.21 / 0.76 / -0.23 | 0.35 / 1.65 / -0.04 | 20-40: 6.47, then -0.31 |
| 0.10 | 0.74 / 0.75 / 0.72 | 0.50 / 0.13 / 1.09 | 0.66 / 0.63 / 0.71 | 0.76 / 0.69 / 0.85 | 20-40: 1.43, then 0.18 |
| 0.20 | 0.40 / ~0.1 / 0.96 | lower | lower | | |

- **0.05 delta (the video's zone):**
  - It wins 98% of weeks but earns only 1.4% of width per week.
  - Every max loss costs about 70 winning weeks.
  - 2025-04-04 and a 2026 loss wiped out 2024-26: sum of return per trade was -0.30 in 2025 and -0.35 in 2026.
- **0.10 delta every week:**
  - The steadiest cell: Sharpe 0.74 at the touch, 0.75 IS, 0.72 OOS.
  - It made money in every year 2020-26 and is about 0.2 Sharpe above SPY.
  - But there are only 7 years with a few crash weeks. Each max loss is a -25% account week at this sizing.
  - It sits far below our wheel (mix Sharpe 3.02). The leftover.py test already found that spreads sized to max loss
    are 10-40x levered and blow up the sleeve.
- **The video's filters:**
  - SMA200 lowers Sharpe in 2020-23 at every delta.
  - VIX < 40 changes little.
  - The cushion skip is a wash at 0.10. At 0.05 it is good IS but negative OOS.
  - The best VIX bucket flips between IS and OOS: 15-20 is the worst bucket in both periods; 20-40 is the best IS and
    weak OOS.
  - "Pick a setup per bucket by best Sortino across 5/10/15 years" is in-sample selection over hundreds of thousands
    of combinations.
- **Tails:** top-5 weeks hold under 15% of the gains in the positive cells. The risk is in the losers, not the
  winners: one -1.00 week per crash.

Verdict: **REFUTED** as a new edge. The VIX-bucket, SMA200 and cushion filters do not hold out of sample. The 3-6 delta
zone loses since 2024 once the Friday expiry is used. A plain 0.10-delta weekly spread is positive but small, and its
tail is short-vol. It does not improve on the wheel, and the leftover sleeve test already rejected it.
