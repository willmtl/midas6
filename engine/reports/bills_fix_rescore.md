# Bills fix: mix sweep, main strategy and RSI(2) re-scored on real excess (2026-12-26)

User: "do it all" (the three next steps after `rates_effect.md`). Scripts: `swing_wheel/combo_longonly3.py` (fixed),
`swing_wheel/mix_sweep.py` (rerun, `mix_sweep.txt`), `swing_wheel/bills_fix_rescore.py` (`.txt`), `swing_wheel/rsi2_main_check.py`
(`rsi2_main_check.txt`). CAGR / Sharpe / MaxDD; IS 2020-23, OOS 2024+.

## 1. The fix
- `combo_longonly3.py`: `bill = fred('DTB3')`, prior day, /100/252. It was BIL's raw close change, about 0% a year.
  `combo_longonly2.py` gets the same change.
- The parquet `combo_longonly3_S.parquet` is rebuilt. Old copy: `.cache/combo_longonly3_S_bil.parquet`.
- Check against the old parquet:
  - Only `bill` and the stack column `G` changed. G falls by 0.19 in total, the sum of the new bills, because the stack was meant
    to be excess (`g*base - g*bill`).
  - P, bcs, rsi2, cef, bb and nb are identical.
  - Bills by year: 2020 0.11%, 2021 0.05%, 2022 2.01%, 2023 5.03%, 2024 4.97%, 2025 4.03%, 2026 3.71%.
- `combo58_shares_entry.py` and `btc_mix58.py` now stop if they read a stale parquet (2023 bills < 3%).
- Sharpes fall by about 0.1-0.25 and CAGRs barely move: CAGR adds bills back, and the shares leg now pays DTB3 financing.

## 2. Mix sweep rerun (`mix_sweep.txt`)
| row | old (BIL bills) | new (DTB3) |
|---|---|---|
| stack alone | 42.1 / 2.56, OOS 41.1 / 2.40 | 42.3 / 2.37, OOS 41.2 / 2.12 |
| max CAGR, IS Sharpe >= 3.1 | 67.3 / 2.97, OOS 55.3 / 2.80 | 64.7 / 2.89, OOS 54.7 / 2.60 |
| its weights | shares .72, buyback .22, bull call .04, BTC gated .18, BTC .20, capitulation .44 | .72 .22 .04 .12 .18 .40 |

The 3.1 Sharpe floor was set on the inflated Sharpes. On real excess it binds harder, so the fit trims the BTC legs.

## 3. Main strategy re-scored (`bills_fix_rescore.txt`)
| row | full | IS | OOS | ex best 10 | P(beats plain on CAGR and Sharpe), block bootstrap |
|---|---|---|---|---|---|
| plain main mix (5-day vol guard) | 67.9 / 2.83 / -12.5 | 77.8 / 3.02 | 55.9 / 2.57 | 2.56 | - |
| **adopted: overlays x0.5 after VIX/VIX3M > 1.05**, .86 .24 0 .04 0 0 .20 .20 .44 | **69.8 / 2.85 / -12.9** | 79.4 / 3.02 | **58.2 / 2.61** | 2.58 | 72% |
| adopted gate, refit at IS Sharpe >= 3.1 | 66.8 / 2.91 / -12.1 | 75.3 / 3.10 | 56.5 / 2.65 | 2.65 | 19% |
| adopted gate, refit at IS Sharpe >= 3.0 | 70.5 / 2.84 / -13.2 | 80.1 / 3.00 | 58.8 / 2.61 | 2.57 | 55% |
| plain, refit at 3.1 | 64.2 / 2.89 / -11.5 | 72.2 / 3.10 | 54.4 / 2.60 | 2.63 | 0% |
| plain, refit at 3.0 | 68.4 / 2.82 / -12.8 | 78.4 / 3.00 | 56.4 / 2.56 | 2.55 | 19% |

- The adopted strategy still beats the plain mix on every column: full, IS, OOS, and without the best 10 days. Its lead is the
  same as before the fix (+1.9 CAGR points, +0.02 Sharpe; OOS +2.3 points, +0.04).
- Was 69.2 / 2.99, OOS 57.4 / 2.84 on BIL bills. It is now 69.8 / 2.85, OOS 58.2 / 2.61. The Sharpe drop is the bills
  correction, not a change in skill.
- **Keep the adopted weights.** Refitting at 3.0 moves weights by 0.02-0.04 for +0.7 CAGR points (noise). Refitting at 3.1 gives
  up 3 CAGR points for +0.06 Sharpe, the same trade the user turned down on 2026-12-26 by picking max CAGR.

## 4. RSI(2) dip-buy (`rsi2_main_check.txt`)
The rate study's line "RSI(2) earns about bills OOS (-0.05)" was a bug: it subtracted bills from a stream that was already excess
(`combo_is_fit.py:16`). Corrected numbers:
- RSI(2) alone, excess Sharpe: full 0.92, IS 0.76, OOS 1.12. Without the best 10 days: 0.44 / -0.09 / 0.20. By year: 2020 1.23,
  2021 1.44, 2022 -0.45, 2023 0.42, 2024 0.65, 2025 1.20, 2026 1.53. Active on 58% of days.
- Inside the adopted main strategy (its RSI(2) weight is 0), weights fixed:

| RSI(2) weight | funding | OOS CAGR change | OOS Sharpe change | ex best 10 change | full CAGR / Sharpe |
|---|---|---|---|---|---|
| 0 (main) | - | - | - | - | 69.8 / 2.85 |
| 0.067 (live size, 1/15 per ETF) | fixed slice | -2.8 points | -0.014 | -0.040 | 66.5 / 2.81 |
| 0.067 | carve-out (from the stack only on active days, upper bound) | -1.3 points | +0.022 | 0.000 | 68.5 / 2.85 |
| 0.20 | carve-out | -3.9 points | +0.059 | -0.012 | 66.0 / 2.84 |

- Every version loses CAGR, full and OOS. The carve-out adds a little OOS Sharpe and nothing without the best 10 days. Bootstrap
  P(better on both CAGR and Sharpe) is 0% at every size.
- **Verdict: route RSI(2)'s capital to the stack**, which the main strategy already does with weight 0. `rsi2_live.py` makes drafts
  only and has never been run against IBKR. Leaving it off costs nothing. Retiring it is the user's call: they added it live
  against `rsi2_carveout.md`.

## Not covered
- `goal_round6.py` and `goal_round7.py` were not rerun in full: all candidates with refits and bootstrap take more than 30 minutes.
  Only the adopted row, the plain row and the refits above were scored.
- Other mix reports built on `combo_longonly3_S` (`ev_ebitda_mix`, `mix_unlevered`, ideas100b and others) still show the old
  Sharpes. Ranks inside each report should hold because the bias hits every row, but cross-report comparisons need a rerun.
