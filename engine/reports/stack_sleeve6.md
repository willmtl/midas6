# Using the 6%+ up-day finding (2026-12-24)

Question (user): "how do we use this information especially the 6%+ to improve our whole result".
Scripts: `engine/experiments/swing_wheel/stack_sleeve6.py`, `stack_thrust.py`. Trades: `backend/swing_dump500.py` (pullback10 entry =
close of the first day within 10 sessions that is 3% below the up-day close; exit +20% / 21 sessions / no stop).
Sleeves are funded from the stack, rebalanced daily (shortcut, as in stack_sleeve500.md). CAGR / Sharpe / maxDD.

## Why the 6%+ average misleads (no-average rule)

The +10-13% per-trade mean comes from crash-rebound days when 10+ top-500 names enter on the same close
(2020-03-12 .. 2020-04-06, 2025-04-11). Split by that:

| set | days | IS 2017-23 (n, mean, median, ≤-10%) | OOS 2024+ |
|---|---|---|---|
| 6%+ top 100, cluster days (10+ names) | 10 | 56, +16.50, +20.00, 2% | 24, +16.74, +19.50, 0% |
| 6%+ top 100, other days | 40 | 34, +4.72, +6.26, 18% | 10, +8.11, +4.59, 0% |
| 6%+ ranks 101-500, cluster days | 12 | 205, +13.52, +20.00, 4% | 60, +18.27, +20.00, 0% |
| 6%+ ranks 101-500, other days | 87 | 101, +2.32, +4.94, 20% | 26, +2.05, +0.88, 23% |
| 6%+ ranks 101-500 filtered, other days | 28 | 35, +3.51, +5.13, 20% | 11, +0.92, +0.59, 18% |
| 4-6% top 100, other days | 41 | 33, +3.17, +2.60, 9% | 10, +4.02, +3.21, 10% |

A 5-slot sleeve takes only 29 of the 236 filtered ranks 101-500 trades (taken mean +0.41%, skipped +15.03%): the
cluster days fill the slots with the first names, the rest is the weak other-day set. That is why every add-on lowered the result.

## Live stack (3 double calendars, held-shares put spread 1x, protective put spread 1x)

| variant | IS 2020-23 | OOS 2024+ |
|---|---|---|
| alone | 48.53/2.48/-8.24 | 43.32/2.18/-10.91 |
| + current 4%-day top-100 sleeve | 52.73/2.57/-8.24 | 44.90/2.28/-11.06 |
| + current + 6%+ ranks 101-500 filtered, own 5 slots, 10% | 51.43/2.50/-8.24 | 44.34/2.26/-11.06 |
| + current + 6%+ ranks 101-500 filtered, own 5 slots, 30% | 48.76/2.32/-11.15 | 43.20/2.19/-11.06 |
| replace with 6%+ top 100 | 52.90/2.61/-8.24 | 45.45/2.26/-11.06 |
| replace with 6%+ top 500 filtered | 46.20/2.30/-8.25 | 42.86/2.17/-10.91 |
| + current + crash-rebound basket (20+ names), 10 slots, 20% | 52.40/2.52/-8.24 | 45.40/2.30/-11.06 |
| + current + crash-rebound basket (10+ names), 10 slots, 50% | 50.55/2.36/-12.04 | 46.36/2.33/-11.06 |
| + current + QQQ 21 sessions on 20+ name days, 20% | 52.53/2.56/-8.24 | 45.02/2.28/-11.06 |

No-calendar stack (held-shares put spread 1.5x, protective put spread 2x) gives the same order:
current sleeve IS 52.42/2.57/-7.12, OOS 38.31/2.07/-10.22; best basket (10+ names, 50%) OOS 40.16/2.12 but IS 50.85/2.36/-11.84.

## Verdict

- No change. The current 4%-day top-100 sleeve stays.
- The 6%+ edge in smaller caps is a crash-rebound effect, two episodes (2020-03, 2025-04). The stack already holds
  assigned QQQ shares and the protective put spread through those, so moving 20-50% into a basket barely adds:
  OOS +0.5 to +1.5 CAGR from one event (2025-04-11), IS Sharpe lower. Not a rule to trade on two events.
- "Replace with 6%+ top 100" ties the current sleeve (IS Sharpe 2.61 vs 2.57, OOS 2.26 vs 2.28): no reason to switch.
- Outside crash rebounds, 6%+ days in ranks 101-500 have 20% of trades at ≤-10%: no edge.

## Follow-up: "replace with 6%+ top 100" and every cap band (`stack_sleeve6_top100.py`, `stack_sleeve_caps.py`)

Live stack, sleeve replaced (CAGR / Sharpe / maxDD):

| sleeve | IS 2020-23 | OOS 2024+ | trades |
|---|---|---|---|
| current 4%-day top 100 | 52.73/2.57/-8.24 | 44.90/2.28/-11.06 | 162 |
| 6%+ ranks 1-100 | 52.90/2.61/-8.24 | 45.45/2.26/-11.06 | 118 |
| current, no crash days | 52.87/2.66/-8.24 | 44.68/2.28/-11.06 | 79 |
| 6%+ ranks 1-100, no crash days | 52.46/2.63/-8.24 | 44.92/2.25/-11.06 | 42 |
| 6%+ ranks 101-200 | 48.91/2.44/-8.24 | 42.81/2.18/-10.91 | 95 |
| 6%+ ranks 201-300 | 45.81/2.30/-9.11 | 42.90/2.16/-10.91 | 83 |
| 6%+ ranks 301-500 | 45.59/2.26/-9.94 | 43.58/2.20/-10.91 | 189 |
| 6%+ ranks 1-200 | 52.58/2.55/-8.24 | 43.90/2.22/-11.06 | 213 |
| 6%+ ranks 1-300 | 50.70/2.48/-8.24 | 42.51/2.16/-11.06 | 296 |

Years, current vs 6%+ top 100: 2020 +81.2 / +82.8, 2021 +17.7 / +17.9, 2022 +69.5 / +73.1, 2023 +40.0 / +36.2, 2024 +4.3 / +5.4,
2025 +62.2 / +63.6, 2026 +77.0 / +75.5. No-calendar stack ranks the same (6%+ top 100 IS 52.51/2.58, OOS 38.90/2.07 vs current
52.42/2.57, 38.31/2.07).

Per trade, other days only (crash days removed), IS 2017-23 | OOS: 6%+ ranks 1-100 +6.00% (38) | +8.11% (10); 101-200 +7.76% (19)
| +1.36% (6); 201-300 +4.16% (25) | -6.29% (4); 301-500 +0.44% (60, 27% ≤-10%) | +4.40% (16). Crash days are +11-19% in every band.

Verdict: 6%+ top 100 is a tie with the current sleeve (IS Sharpe +0.04, OOS -0.02, 64% of its trades on crash days, 42 other-day
trades in 6.8 years). Every band below the top 100 lowers the stack. Keep the current sleeve.
