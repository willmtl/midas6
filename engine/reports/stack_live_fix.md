# Live stack contradictions settled (2026-12-24)

User: "do it all" (fix the live code's open contradictions, paper-trade the calendar, put the best mix live, monthly upkeep).
Script: `engine/experiments/stack_live_fix.py`, recombines the live stack's per-leg daily returns
(`engine/.cache/studies/ttt_stack_legs.parquet`, A+3D take 4x, wait, built by ttt_stack_legs.py), so no rebuild.
A full stack_iter_check rebuild timed out at 40 minutes (it carries the research grids).

```
2020-03-02 to 2026-12-21, calendar cycles on (VIX>13): 95% of sessions
live (held spread, all calendars)     46.26 / 2.34 / -10.95   IS  48.48 / 2.47 /  -8.24   OOS  43.42 / 2.17 / -10.95
no held spread                        37.46 / 2.29 /  -8.50   IS  40.23 / 2.37 /  -7.69   OOS  33.96 / 2.17 /  -8.50
calendars VIX>13                      46.31 / 2.35 / -10.91   IS  48.71 / 2.49 /  -8.24   OOS  43.26 / 2.18 / -10.91
no held spread, calendars VIX>13      37.50 / 2.30 /  -7.69   IS  40.44 / 2.38 /  -7.69   OOS  33.80 / 2.18 /  -7.38
no held spread minus live, monthly IS: sum -23.0% ex top5 -24.5% worst5 -10.0% best5 +1.5% up 11%
no held spread minus live, monthly OOS: sum -21.8% ex top5 -28.1% worst5 -12.4% best5 +6.3% up 14%
calendars VIX>13 minus live, monthly IS: sum +0.6% ex top5 -0.8% worst5 -0.8% best5 +1.4% up 33%
calendars VIX>13 minus live, monthly OOS: sum -0.4% ex top5 -3.0% worst5 -3.0% best5 +2.5% up 47%
no held spread, calendars VIX>13 minus live, monthly IS: sum -22.5% ex top5 -25.1% worst5 -10.7% best5 +2.6% up 13%
no held spread, calendars VIX>13 minus live, monthly OOS: sum -22.2% ex top5 -30.1% worst5 -13.6% best5 +8.0% up 14%
held spread alone, worst months: 2024-04 -4.33%, 2024-01 -1.62%, 2022-06 -0.75%, 2021-11 -0.36%, 2026-07 -0.23% | best: 2025-05 +2.12%, 2023-11 +2.13%, 2026-05 +2.94%, 2022-07 +3.58%, 2026-04 +3.68%
calendar P&L given up by the gate, by year: 2020 +0.00%, 2021 +0.00%, 2022 +0.00%, 2023 -0.56%, 2024 +0.41%, 2025 +0.00%, 2026 +0.00%
```
(CAGR / Sharpe / max DD; IS 2020-23, OOS 2024+.)

## Held-shares bull put spread: keep
The 2026-12-16 drop ("34.86 / 1.84 / -16.10") was measured on a wheel without the take-profit and calendar legs.
On the live stack, removing it costs ~9 CAGR on both halves; OOS Sharpe is tied (2.17 / 2.17) and max DD improves (-8.50 vs -10.95).
The monthly-difference tails above show the gain is not just a few months. Live code keeps it, as do the later stack runs.

## Calendars only when the prior VIX close > 13: added to live code
The gate is off on only 5% of 2020+ sessions, so on this window it is neutral: Sharpe 2.35 vs 2.34, IS 2.49 vs 2.47.
The earlier 46.3 / 2.37 figure came from a longer window where VIX <= 13 was common.
It is cheap insurance (no calendars when weekly premium is thin) and the user adopted it, so it is now in
`engine/live/overlays_live.py` (VIX_MIN = 13, prior close from FRED VIXCLS, the backtest's source; if FRED fails, the gate is off).
shortcut: the gate is applied per weekly cycle on the leg's daily returns (the cycle opens on the last session of each week), not by rerunning the calendar.

## Canonical live-stack figure
Live code is wheel + held spread + 3x weekly calendar (VIX > 13) + monthly 2/8% put spread taken at 4x:
**46.31 / 2.35 / -10.91, OOS 43.4 / 2.17** (this run, legs at 1x, no sleeve).
The best mix on top (4% pullback swing sleeve 30% + RSI(2)) is 46.86 / 2.49 / -9.97 (swing_wheel_mix.md).

## Rest of "do it all"
- Swing sleeve: `backend/swing_sleeve_live.py [equity]` prints today's buys, signals waiting for their 3% pullback, and the rule's held positions. It prints only. First run 2026-12-24: 5 held, 3 waiting.
- overlays_live TARGETS: shells and flagship removed (shell shorts excluded by the user); the swing sleeve 30% and BTC sleeves are listed; the wheel and overlays take the rest.
- Calendar paper trade: no new code. `overlays_live.py --live --reach x` already logs fill vs mid per combo to overlays_fills.csv.
  It needs an IBKR paper session: gateway with IB_USER/IB_PASSWORD and TRADING_MODE=paper, or paper TWS port 7497 allowed in Psychosis AI.
  Only 7496 (live, read-only) and 4001 are allowed now.
- Dry run on TWS 7496 (read-only): connects and reads positions, but quotes fail with Error 10089 (no API market-data subscription on the live account).
  So rsi2_live / overlays_live / wheel_live cannot price there; they hang waiting for quotes. Needs an IBKR market-data API subscription (or the paper account, which shares it).
- Noise-band paper rerun: already measured 2026-12-24 (memory noise-band-lead); next due ~2027-01-24. Polymarket market-making first verdict 2027-01-07.
