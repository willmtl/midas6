# Running the main strategy with a real wheel: when can the stack shrink? (2026-12-26)

Script: engine/experiments/swing_wheel/mix_resize.py, full output mix_resize.txt. User idea: puts sold in high volatility can be
bought back early (in profit, volatility down) to fund stock signals, so the wheel is not locked until expiry.

Cost of buying back early: half bid/ask of a ~0.20 delta 5-9 DTE QQQ put at 15:50 (+ $0.65 a contract), bp of strike: median
0.61, 90th pct 3.42 over 2020-26; worst year 2022 (3.22 / 12.66), since 2024 under 0.7 median. Assigned shares ~1 bp. So the
2 bp per stack change in mix_sweep is realistic; 5 bp is a conservative check.

Main strategy (shares leg 3.6%/trade), full CAGR / Sharpe / DD | OOS 2024+:
| resize rule | 2 bp | 5 bp | stack changes | overlays cut |
|---|---|---|---|---|
| daily (backtest) | 67.3 / 2.97 / -12.5, OOS 55.3 / 2.80 | 66.3 / 2.94, OOS 54.3 | 41% of days, 20x/yr | never |
| band 10% (move only when gap > 10%) | 67.3 / 2.97 / -12.5, OOS 54.8 / 2.79 | 64.6 / 2.91, OOS 53.0 | 33% of days | 10% of days, by 20% |
| early close (shrink any day, grow only on the weekly roll) | 64.7 / 2.92 / -12.3, OOS 52.1 / 2.74 | 63.9 / 2.90, OOS 51.3 | 29% | never |
| weekly only (no early close) | 60.9 / 2.88 / -10.9, OOS 45.2 / 2.51 | 59.2 / 2.84, OOS 44.2 | 12% | 27% of days, by 51% |
| stack alone | 42.1 / 2.56 / -11.0, OOS 41.1 / 2.40 | | | |

Shares leg 2%/trade (weight 40%): daily 65.6 / 2.93 / -12.3, OOS 54.2 / 2.76; band 10% 65.6 / 2.94, OOS 54.0; weekly 59.5 / 2.85,
OOS 44.4. About -1.7 CAGR points vs 3.6%, slightly smaller DD.

Verdict: the early buy-back is required: waiting for the weekly roll loses ~10 OOS CAGR points (overlays starved on 27% of days).
Buying back is cheap (median 0.6 bp), so resize any day; selling a new put mid-week (grow) is also possible, which the "early
close" row conservatively forbids. Rule for live: each morning target = 1 - overlay need; if the gap > 10% of equity, buy back the
most-decayed puts (least premium left per day) to fund the overlays, or sell new puts when the overlays release capital.
Shortcuts: ~0.20 delta picked by 1.5-4% OTM moneyness; the stack is a daily stream scaled pro rata, so which put is closed first
changes only the cost, not modelled; calendars and the monthly put spread assumed to scale the same way.
