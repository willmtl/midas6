# New weekly expirations on an ETF: volume and spread migration (List 12 idea 25)

Script: `engine/experiments/new_weekly_expiry.py`; raw output: `new_weekly_expiry.txt`.

**Question.** When an ETF gets a new expiry weekday, do volume and tight quotes move away from the incumbent expiries?
Does the wheel's 7-DTE choice still land on liquid contracts?

**Method.**
- Additions: the first session on which each expiry weekday is listed for good (QQQ, SPY, IWM; chains from 2020).
- Volume: incumbent-expiry share of volume at DTE ≤ 10 (`chain_eod`), 60 sessions before the addition vs sessions
  20-80 after it.
- Spreads: (ask-bid)/mid of 3% OTM 6-8 DTE puts at 15:50 (`chain_1550`), the wheel's 0.20-delta area.

**Results.**

QQQ additions:

| added weekday | date | incumbent volume share (before → after) | incumbent spread (before → after) |
|---|---|---|---|
| Wednesday | 2020-09-23 | 96% → 91% | n/a (no 2020 15:50 chain) |
| Monday | 2021-09-07 | 84% → 78% | 9.8% → 7.6% |
| Tuesday | 2022-05-24 | 94% → 95% | — |
| Thursday | 2022-11-16 | 100% → 84% | 5.6% → 12.9% |

The Thursday widening is the 2022 bear market: the new expiries quoted at 15.8%, wider still.

SPY and the third ETF:
- SPY Tuesday/Thursday additions (2022): incumbent share 95% → 94%.
- IWM Thursday addition (2024-03-21): incumbent share 99% → 88%; spreads unchanged (5.5% → 5.7%).

Today, by expiry weekday:
- QQQ OOS 2024+: Friday spread 3.3% (p90 6.5) vs Monday-Thursday 3.9-4.0% (p90 7.3-7.6).
- QQQ IS 2022-23: Friday 6.7% vs others 8.6-9.6%.
- QQQ premium per 7 days is about the same on every weekday (0.209-0.229% of spot).
- 2025+ volume share, QQQ: Friday 26%, Monday-Thursday 18-19% each. SPY: Friday 35%; OOS spreads Friday 5.0% vs others
  about 6.1-6.2%.

**Verdict.** No change.
- New expiries take 10-16% of short-dated volume.
- Incumbent spreads do not widen when a new expiry is added, outside the 2022 bear market.
- Friday stays the tightest expiry by about 0.6 pt. That edge is worth about 0.3% of premium per trade, far too small to
  justify bending the 7-DTE rule toward Fridays.
