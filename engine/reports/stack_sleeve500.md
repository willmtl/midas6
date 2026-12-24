# Pullback swing sleeve: 3%-day trades and the top-500 universe (2026-12-24)

User: "try expanding to top 500 for the 4% and 3% sleeve and maybe we will discover a 5% 6% one in lower cap".

Trades:
- `backend/swing_dump3.py` builds the 3%-4% up-day trades in the top 100 (`swing_entry3.csv` with the filters, `_nofilt.csv` without).
- `backend/swing_dump500.py` builds every 3%+ up-day trade in the point-in-time top 500 by yearly dollar volume (`swing_entry500.csv`).
- All trades use the pullback-10% entry, a +20% target, 21 sessions and no stop.
- Filter = volume ≥ 1.3× its 50-day average, close above the prior high, and QQQ below its 20-day mean.

Sleeve:
- `stack_sleeve3.py` and `stack_sleeve500.py` use the `stack_mix_new.py` sleeve: 6% per slot, up to 30% of equity while open, funded from the stack, rebalanced daily.
- Live stack = wheel + 3 double calendars when VIX > 13 + held-shares put spread 1× + protective put spread 1×.
- No-calendar stack = wheel + held-shares put spread 1.5× + protective put spread 2×.

## Per trade (n, mean %, share ≤ -10%, share ≥ +20%)

| universe | up day | IS 2017-23 | OOS 2024+ |
|---|---|---|---|
| top 100 | 3-4% | 43, +4.35, 9%, 12% | 10, +0.73, 10%, 0% |
| top 100 | 4-5% | 24, +4.78, 4%, 21% | 7, +7.40, 0%, 29% |
| top 100 | 5-6% | 23, +7.70, 9%, 35% | 3, -3.87, 33%, 0% |
| top 100 | 6%+ | 90, +12.05, 8%, 49% | 34, +14.20, 0%, 47% |
| ranks 101-500 | 3-4% | 142, -1.89, 18%, 5% | 28, +0.59, 11%, 14% |
| ranks 101-500 | 4-5% | 133, +0.38, 22%, 11% | 43, +2.32, 12%, 16% |
| ranks 101-500 | 5-6% | 75, +3.79, 15%, 21% | 29, +5.29, 14%, 21% |
| ranks 101-500 | 6%+ | 306, +9.83, 9%, 51% | 86, +13.37, 7%, 49% |
| ranks 101-500 | 6%+ filtered | 176, +11.73, 8%, 58% | 66, +15.78, 3%, 55% |

## Sleeve on the stack (CAGR / Sharpe / maxDD)

Live stack:

| sleeve | IS 2020-23 | OOS 2024+ | trades | slots full |
|---|---|---|---|---|
| none | 48.53/2.48/-8.24 | 43.32/2.18/-10.91 | | |
| 4%+ top 100 (current) | 52.73/2.57/-8.24 | 44.90/2.28/-11.06 | 162 | 5% |
| 4%+ and 3% filtered, top 100 | 52.40/2.56/-8.24 | 45.04/2.30/-11.06 | | 6% |
| 4%+ and all 3%, top 100 | 52.04/2.56/-8.24 | 44.51/2.28/-11.06 | | 6% |
| 3%+ top 100 | 51.99/2.56/-8.24 | 44.18/2.28/-11.06 | 234 | 6% |
| 4%+ top 500 | 41.09/1.97/-14.92 | 42.19/2.26/-11.06 | 853 | 15% |
| 4%+ top 500, 10 slots | 44.11/2.16/-13.42 | 41.71/2.18/-10.91 | 853 | 7% |
| 3%+ top 500 | 41.72/2.02/-14.92 | 39.95/2.18/-11.06 | 1076 | 20% |
| 3%+ top 500 filtered | 41.35/1.99/-14.92 | 43.80/2.20/-10.91 | 468 | 7% |
| 5%+ top 500 | 43.13/2.08/-14.10 | 43.12/2.16/-11.06 | 646 | 11% |
| 6%+ top 500 | 45.40/2.24/-9.24 | 42.85/2.19/-11.06 | 516 | 6% |
| 5%+ ranks 101-500 | 42.81/2.08/-14.10 | 41.36/2.10/-10.91 | 496 | 7% |
| 4%+ top 100 and 5%+ ranks 101-500 | 44.24/2.12/-14.10 | 42.94/2.21/-11.06 | 677 | 12% |

No-calendar stack:

| sleeve | IS 2020-23 | OOS 2024+ |
|---|---|---|
| none | 47.79/2.38/-8.05 | 36.59/1.97/-9.56 |
| 4%+ top 100 (current) | 52.42/2.57/-7.12 | 38.31/2.07/-10.22 |
| 4%+ and 3% filtered, top 100 | 52.19/2.56/-7.12 | 38.44/2.08/-10.22 |
| 3%+ top 100 | 51.58/2.55/-7.12 | 37.60/2.06/-10.22 |
| 4%+ top 500 | 40.20/1.98/-14.06 | 36.29/2.07/-10.37 |
| 3%+ top 500 filtered | 40.48/2.00/-14.06 | 37.18/2.02/-9.56 |
| 5%+ top 500 | 42.34/2.09/-13.21 | 36.97/2.00/-10.37 |
| 6%+ top 500 | 44.91/2.26/-8.33 | 36.28/2.00/-9.66 |

## Verdict

- The current 4%-day top-100 sleeve stays best. In both periods it beats every top-500 sleeve, on both stacks.
- 3%-day trades add nothing:
  - top 100: per-trade OOS +0.73%, and the sleeve is flat to slightly worse;
  - ranks 101-500: IS mean -1.89%.
- Lower cap at 4-5% loses: 22% of trades end ≤ -10% in IS.
- Lower cap at 6%+ is the one real per-trade edge, about as good as the top 100 at 6%+:
  - +9.83% IS, +13.37% OOS;
  - filtered: +11.73% / +15.78%.
- As a sleeve it still loses: it crowds out top-100 trades in the 5 slots, and IS maxDD reaches -9 to -15%.
- Not tested: a top-100 4%+ sleeve with a separate slot budget for ranks 101-500 at 6%+ filtered. It's the only candidate left (backlog).
- The 3% sleeve numbers differ slightly from the earlier note (OOS 44.14/2.27). The live-stack equity file was rebuilt, so today's "none" row is the baseline.

Shortcuts and limits:
- Daily rebalance.
- The scanner's 1.5× std floor stays, so volatile names need bigger days.
- Delisted-name coverage in the top 500 is not checked: survivorship bias, which flatters the lower-cap rows.
