# Goal: the dollar as an indicator for the main strategy (2026-12-26)

User goal: "find a way to use the dollar as indicator to make our strategy better". Script
`engine/experiments/swing_wheel/goal_dollar.py`, raw output `goal_dollar.txt`.

Setup: baseline = adopted main (goal_round6: overlays x0.5 after VIX / VIX3M > 1.05). Dollar = UUP (ETF on the ICE DXY futures),
change over N days known at the prior close. Each candidate refits the 9 overlay weights (max IS CAGR at IS Sharpe >= 3.1, no margin).
Goal = full and OOS CAGR and Sharpe and Sharpe without the best 10 days all >= main; strict = also IS; bootstrap = paired block
bootstrap P(better CAGR and Sharpe). IS 2020-23, OOS 2024+.

Baseline: full 69.2% / Sharpe 2.99 / DD -13.0% | IS 79.0% / 3.10 | OOS 57.4% / 2.84 | ex best 10 Sharpe 2.73.

## Candidates

| candidate | full CAGR / Sharpe / DD | IS | OOS | ex10 | goal / strict / boot |
|---|---|---|---|---|---|
| BTC legs x0 while UUP 63d > +2% | 69.6% / 3.03 / -10.8% | 78.4 / 3.10 | 58.8 / 2.96 | 2.78 | YES / no / 59% |
| BTC legs x0.5 while UUP 63d > +2% | 71.0% / 3.01 / -12.2% | 81.0 / 3.10 | 58.9 / 2.90 | 2.76 | YES / no / 67% |
| BTC legs x1.5 while UUP 63d < -2% | 70.7% / 3.01 / -12.3% | 78.9 / 3.10 | 60.7 / 2.89 | 2.76 | YES / no / 59% |
| all overlays x0 while UUP 63d > +2% | 55.3% / 3.02 / -8.7% | 57.4 / 3.10 | 52.5 / 2.92 | 2.78 | no |
| stack cut on rising dollar (20d / 63d, x0 / x0.5) | all worse | | | | no |
| UUP hedge sleeve 5-30% | all worse | | | | no |

BTC legs = btc sleeve gated, btc sleeve, btc capitulation.

## Robustness
- Passes only at the 63-day lookback with thresholds 0-2% (63d > 0% x0.5 passes strict, bootstrap 51%). 42-day and 126-day
  lookbacks and 3-4% thresholds all fail: narrow band.
- Fixed main weights (no refit): x0 = 68.2% / 3.07, OOS 58.9% / 2.98, ex10 2.83; x0.5 = 68.8% / 3.07, OOS 58.2% / 2.93, ex10 2.82.
  Mostly a risk reducer: Sharpe +0.08, CAGR flat to -1 pt.
- By year (x0 vs main, fixed weights): 2020 135 vs 160, 2021 31 vs 26, 2022 82 vs 72, 2023 78 vs 93, 2024 36.5 vs 37.9,
  2025 77 vs 74, 2026 66 vs 62.5. Wins 4 of 7 years; costs 2020 and 2023 (BTC rallies while the dollar was up).
- Tails: of main minus x0 daily differences, 10 biggest gains given up +29.8%, 10 biggest losses avoided +18.6%.

## Controls (is it just BTC's or stocks' own trend?)
| cut BTC legs while | x0 | x0.5 |
|---|---|---|
| BTC 63d < 0 | 62.1% / 3.01, no | 66.3% / 3.00, no |
| QQQ 63d < 0 | 57.4% / 2.99, no | 63.6% / 2.99, no |
| QQQ < 200d | 64.6% / 3.01, no | 67.7% / 3.00, no |
| UUP 63d > +2% and BTC 63d >= 0 | 70.8% / 3.02, YES, boot 63% | 71.3% / 3.00, YES, boot 62% |
| UUP 63d > +2% and QQQ 63d >= 0 | 80.3% / 3.00, YES strict, boot 56% | 74.2% / 3.00, YES strict, boot 63% |

The trend controls fail; the dollar rule still passes when BTC or QQQ is in an uptrend, so the dollar adds information beyond them.

## Verdict
Candidate, not adopted: **halve the BTC legs while UUP's 63-day change > +2%** (x0.5; x0 is the more defensive variant).
Passes the goal (Sharpe 2.99 -> 3.01-3.03, DD -13.0% -> -10.8/-12.2%, OOS Sharpe 2.84 -> 2.90-2.96), bootstrap 59-67%, not
explained by BTC or QQQ trend. Caveats: OOS not clean (the BTC lead came from dollar_effect, which looked at both halves); only the
63-day lookback works; mainly lowers risk rather than raising CAGR; bootstrap far from decisive. Leverage, cutting stocks, cutting all
overlays and a UUP hedge sleeve all fail. Paper-follow before adopting; needs the user's decision to go into plan_live.
