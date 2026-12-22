# Covered calls on the 4% day pullback10 swing trades (2026-12-21)

Script: `engine/experiments/swing_wheel/swing_calls.py`; full output: `engine/reports/swing_calls.txt`.
Trades: pullback10 4% day signals 2020-03+ (+20% / 21 sessions / no stop), 162 trades; 97 have cached EOD call chains
(ThetaData down, rest not fetched; uncovered trades keep their path). Calls sold at the EOD bid, bought back at the ask at
trade exit, cash-settled at expiry, marked at mid. No commissions. Stack = "A+3D take 4x, wait" (stack_equity.csv).
"1h/4h momentum slowing" proxied by a daily red close while up >= 3% (no intraday bars cached).

## Per trade, covered trades (IS 2020-23 72 / OOS 2024+ 25): mean, median, share >= +15%
| policy | IS | OOS |
|---|---|---|
| no calls | 10.82 / 14.45 / 49% | 13.30 / 17.86 / 60% |
| call at +20% of entry to exit | 9.86 / 12.77 / 39% | 12.89 / 15.66 / 56% |
| weekly +3% OTM always | 5.39 / 7.10 / 15% | 9.62 / 10.66 / 28% |
| weekly +8% OTM always | 7.73 / 9.74 / 26% | 11.26 / 13.55 / 40% |
| weekly +5% OTM on red day, up >= 3% | 10.62 / 14.20 / 44% | 12.73 / 17.60 / 52% |
| 2-day +1% OTM when up >= 3% (the MSFT 465 call) | 8.68 / 9.79 / 21% | 12.50 / 13.84 / 48% |
| 2-day +1% OTM on red day, up >= 3% | 10.49 / 12.91 / 44% | 12.76 / 15.47 / 52% |

Worst trade and q05 barely move (-28.07 -> -27.16 at best): calls do not protect the left tail, they cut the right one.

## In the stack (CAGR / Sharpe / DD full | IS | OOS)
| | |
|---|---|
| stack alone | 44.90 / 2.36 / -10.98 \| 46.77 / 2.53 / -7.27 \| 42.52 / 2.17 / -9.19 |
| + sleeve w30% S5 no calls | 47.99 / 2.45 / -10.98 \| 50.99 / 2.59 / -6.98 \| 44.20 / 2.27 / -9.19 |
| + sleeve w30% S5, any call policy | 2.45-2.46 Sharpe, CAGR -0.1 to -1.4 pts, DD -10.98 |
| ceiling: every losing trade flattened to 0 (hindsight), w30% | 50.38 / 2.62 / -10.98 \| 54.56 / 2.83 / -6.04 \| 45.12 / 2.36 / -9.19 |
| ceiling w50% | 54.05 / 2.74 / -10.98 \| 59.86 / 2.94 / -7.90 \| 46.83 / 2.47 / -9.19 |
| ceiling w100% | 63.29 / 2.82 / -12.55 \| 73.43 / 2.95 / -12.55 \| 51.03 / 2.64 / -9.19 |

## Verdict
Refuted. No call policy beats no calls: every one lowers CAGR, Sharpe stays 2.42-2.46, full DD stays -10.98
(that DD is the wheel's; the sleeve is not open then). Even a hindsight-perfect hedge of the sleeve tops out at 2.82:
3.0 Sharpe is not reachable through anything done on the swing trades. The 2-day near-the-money call (the live MSFT
question) is the worst kind: IS big-win share 49% -> 21%.

Unchecked: 15:50 quotes (EOD used; stock options close 16:00).

## Real 1h / 4h momentum (Polygon 5m bars, signal at the last bar, call sold at the close; full rows in swing_calls_intraday.txt)
Signals while up >= 3%: 1h MACD histogram falling 2 bars (above 0), 4h MACD histogram falling, 1h RSI back under 65 after > 70.
Strikes weekly +5%, weekly +3%, 2-day +1%. Stack + sleeve w30% S5: all 9 rules 2.44-2.46 Sharpe, CAGR 47.59-47.91 vs 47.99
no calls, DD -10.98 unchanged. Best: weekly +5% on 1h MACD fading 47.91 / 2.46 / -10.98 (IS mean 11.00 vs 10.82, OOS 12.59
vs 13.30, OOS big wins 60% -> 48%). Refuted: intraday timing does not rescue the overlay.

The 65 trades without chains cannot change the verdict: the hindsight ceiling above already uses all 162 trades.

## Long calls / call spreads instead of shares (`swing_longcalls.py`, rows in swing_longcalls.txt)
97 trades, bought at the d_in close ask, sold at the d_out close bid, 30-50 DTE (cached chains stop at 60 DTE).
Per trade IS mean / q05: shares 10.82 / -11.45; call 10% ITM 31.50 / -85.05; call ATM 43.14 / -99.39; spread ATM/+20% 28.59 / -99.62.
Stack + sleeve (same 97 trades): shares w30% 47.12 / 2.41 / -10.98; call 10% ITM w5% 49.47 / 2.33 / -10.98, w10% 53.90 / 2.22 / -14.06;
call ATM w5% 52.90 / 2.28 / -12.11; spreads w5% 40.64 / 2.19 / -11.73 (spread paths are a straight line to the exit value: marks hit 0 on missing quotes).
Long calls are leverage: CAGR up, Sharpe down, DD deeper. Refuted.

## Where the DD is
Stack max DD -10.98 runs 2023-12-26 -> 2024-01-04 (recovered 2024-02-22); no swing slot is open in that window. OOS DD -9.19 is
unchanged by every sleeve variant. No overlay on the swing trades can touch either; IS DD moved -6.98 -> -6.66 at best (weekly +3% always) at -1.7 IS CAGR.
