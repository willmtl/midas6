# Market-wide borrow stress as an IWM / QQQ timing signal: LEAD (2026-12-25)

Scripts: `engine/experiments/market_borrow_stress{,2,3}.py`; outputs `market_borrow_stress{,2,3}.txt`, daily series `market_borrow_stress_rows.csv`.

## Signal
- Daily liquid universe (close >= $5, 20-session dollar volume >= $5M, previous session); IBorrowDesk fee (daily max over conids).
- Hard-to-borrow share = fraction of the universe with IBKR fee >= 5%; z-score vs its past 252 sessions (shifted, no look-ahead).
- Cut fixed on IS (<= 2023): z above its IS 80th percentile (1.46).

## Results
- Quintiles, next 20 sessions: top quintile IWM +2.84% IS / +3.64% OOS, QQQ +3.2 / +4.5; other quintiles 0.4-1.5%. Rank corr +0.165 IS / +0.181 OOS. Median fee and availability-change series: weaker, mixed.
- Non-overlapping episodes alone: n 27, IWM median +1.50% vs all days +1.02%. Weak on its own.
- **Dip + borrow stress** (ETF past 20-session return below its IS 33rd percentile AND z above the cut), buy next open, hold 20 sessions, 2 bp a side, no overlap:

| | n | median | win | ex-best | worst | IS | OOS |
|---|---|---|---|---|---|---|---|
| IWM dip + stress | 13 | +4.90 | 69% | +4.14 | -10.5 | +3.39 (11) | +9.52 (2) |
| IWM dip alone | 58 | +0.58 | 59% | +0.56 | -27.4 | +0.20 | +0.90 |
| IWM stress alone | 27 | +1.46 | 59% | +1.26 | -14.2 | +1.46 | +2.17 |
| IWM buy-and-hold blocks | 113 | +0.66 | 56% | +0.48 | -25.1 | +0.52 | +0.85 |
| QQQ dip + stress | 14 | +5.53 | 79% | +4.76 | -11.8 | +4.76 (11) | +8.60 (3) |
| QQQ dip alone | 61 | +1.98 | 67% | +1.46 | -23.7 | +3.23 | +0.97 |
| QQQ stress alone | 27 | +4.42 | 67% | +3.51 | -16.0 | +2.56 | +5.18 |

- IWM trades: 2018-02 +6.7, 2020-03 +1.1, 2020-06 +7.6, 2020-09 +3.4, 2021-03 -2.2, 2022-03 -0.2, 2022-04 -10.5, 2022-05 -4.8, 2022-06 +4.9, 2022-09 +8.0, 2022-12 +7.4, 2025-04 +10.6, 2026-03 +8.4. Ex-2020 median +5.8. Spread over 6 years, not a 2020 artifact.
- Same ordering at 10 and 40 sessions (IWM 40: +7.47 vs dip alone +3.89; worst -13.7 vs -33.8).
- Wheel risk: in the top stress quintile QQQ's worst close over the next 5 sessions is worse (10th pct -4.85% vs -3.55% in the bottom quintile; 23% vs 15% below -3%). Stress = short-term drawdown risk, then a rebound.

## Use
- A market-timing trigger: after a dip, high market-wide borrow stress (shorts crowding in) marks a capitulation low; add IWM / QQQ exposure (or sell 20-40 session puts sized up) for 20 sessions. Avoid adding weekly short puts during the first 5 sessions.
- Caveats: n 13-14 trades in 9 years, OOS only 2-3; signal fires ~1.5 times a year. Paper-trade; recompute monthly from the IBorrowDesk refresh.
