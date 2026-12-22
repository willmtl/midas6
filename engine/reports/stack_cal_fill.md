# Stack: calendar at real fills, and the stack without calendar / shells (2026-12-22)

User: "isnt the calendar not profitable at fill?" and "so without the calendar and wihtout the shell how much are we at".
Scripts: `engine/experiments/stack_cal_fill.py` (raw `stack_cal_fill_raw.txt`, CSV `engine/.cache/stack_cal_fill.csv`),
`engine/experiments/swing_wheel/stack_nocal_sleeve.py` (`stack_nocal_sleeve.txt`). Expiry-day roll rule, all-in (margin interest).

Fill cost: each calendar cycle pays phi x (entry natural - mid debit + exit mid - exit natural), per side, on 15:50 quotes.
phi 0 = mid (old results), 0.5 = half the spread, 1 = natural (buy ask / sell bid).

## Calendar at fills (CAGR / DD / Sharpe; IS Sharpe; OOS CAGR / Sharpe), calendars only when VIX > 13

| variant | mid | phi 0.25 | phi 0.5 | phi 1 (natural) |
|---|---|---|---|---|
| c0 a1 m1 (no calendar) | 39.3 / -9.3 / 2.15; IS 2.29; OOS 34.8 / 1.95 | same | same | same |
| c3 a1 m1 (live sizes) | 46.2 / -10.9 / 2.35; IS 2.48; OOS 43.3 / 2.18 | 44.3 / -10.9 / 2.27; IS 2.42; OOS 2.08 | 42.4 / -10.9 / 2.18; IS 2.36; OOS 38.2 / 1.97 | 38.6 / -11.0 / 2.02; IS 2.24; OOS 33.2 / 1.74 |
| c6 a1.5 m2 | 57.1 / -13.8 / 2.47; IS 2.60; OOS 54.0 / 2.30 | 53.0 / -14.4 / 2.32; IS 2.50; OOS 2.11 | 49.0 / -15.0 / 2.18; IS 2.40; OOS 43.2 / 1.91 | 41.3 / -16.1 / 1.87; IS 2.18; OOS 33.0 / 1.50 |

- **At natural fills the calendar loses**: c3 at phi 1 (38.6 / 2.02) is below no calendar (39.3 / 2.15), in IS and OOS.
- Break-even about phi 0.8-0.9. At half-spread (phi 0.5) the calendar still adds +3 CAGR, +0.03 Sharpe (OOS +3.4 CAGR, +0.02) - small.
- The calendar is worth its risk only filled near mid (phi <= 0.25: +5 CAGR, +0.12 Sharpe). c6 at real fills is worse than c3: more
  calendars, more fill cost, deeper DD.
- c3 mid here is 46.2 / -10.9 / 2.35 vs 46.3 / -9.2 / 2.37 in stack_vix13_check: margin interest on calendar debit now scales with c.

## Without calendar, without shells (c0 a1 m1 = wheel + held-shares put spread + monthly put spread)

| row | all | IS | OOS |
|---|---|---|---|
| wheel alone | 31.5 / 1.77 / -10.5 | 33.6 / 1.83 | 28.9 / 1.68 |
| wheel + 4% sleeve | 35.0 / 1.87 / -10.5 | 38.0 / 1.93 | 31.1 / 1.80 |
| **c0 a1 m1** | **39.3 / 2.15 / -9.3** | 42.8 / 2.29 | 34.8 / 1.95 |
| **c0 a1 m1 + 4% sleeve** | **42.6 / 2.26 / -9.9** | 47.2 / 2.40 | 36.8 / 2.06 |
| c3 a1 m1 mid + sleeve | 49.3 / 2.45 / -11.1 | 52.7 / 2.57 | 45.1 / 2.29 |
| c3 a1 m1 phi 0.5 + sleeve | 45.7 / 2.30 / -11.1 | 50.1 / 2.47 | 40.1 / 2.08 |

(CAGR / Sharpe / DD.) Without calendar and shells the stack is 39.3 / 2.15, 42.6 / 2.26 with the sleeve. Not checked: by-year tails of c0.
