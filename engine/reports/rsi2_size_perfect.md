# RSI(2) dip-buy sleeve size (1x to 3x), real fills: keep 1x (2026-12-24)

Script: `engine/experiments/swing_wheel/sleeves_perfect.py rsi2`. Raw output: `sleeves_perfect_rsi2.txt`.
Lead being perfected: "RSI(2) at 2x on the stack, out-of-sample Sharpe 2.44 vs 2.31" (`.cache/rsi2_puts_mid.txt`, mid fills, excess Sharpe only).

Mix = live stack + 4%-day pullback swing sleeve + RSI(2) dip-buy sleeve, funded from the stack (as `stack_mix_new.py`).
Numbers are CAGR / Sharpe / maxDD: all | in-sample 2020-03..2023 | out-of-sample 2024+.

## Grid: 72 variants (size 0.5-3x, entry RSI(2) < 5/10/15, exit close > SMA5 or RSI > 70, 200-day trend filter on/off), picked on in-sample
- Best in-sample mix Sharpe is the live rule at 1x: 2.52 | 2.68 | 2.30. 1.5x at RSI < 5 ties (2.67 IS, 2.35 OOS); not a plateau winner.
- Plateau (mean over entry x exit x trend): mix in-sample Sharpe 2.48 at 0.5x, 2.28 at 1x, 2.08 at 1.5x, 1.92 at 2x, 1.66 at 3x. Sharpe falls with size.
- Without the trend filter every size is far worse (3x: maxDD -56% to -64%).

## Live rule by size, close fills at 5 bp a side
| size | mix all | mix IS | mix OOS | days stack < 50% | max gross |
|---|---|---|---|---|---|
| 1x | 47.67 / 2.52 / -9.97 | 52.57 / 2.68 / -6.57 | 41.54 / 2.30 / -8.85 | 7.8% | 0.93 |
| 1.5x | 47.33 / 2.47 / -10.13 | 53.20 / 2.65 / -7.78 | 40.05 / 2.24 / -10.13 | 12.0% | 1.40 |
| 2x | 48.45 / 2.44 / -10.49 | 54.97 / 2.60 / -9.36 | 40.40 / 2.22 / -10.49 | 19.3% | 1.87 |
| 3x | 52.12 / 2.34 / -12.86 | 58.75 / 2.45 / -12.46 | 43.92 / 2.19 / -12.86 | 26.8% | 2.80 |

- Next-open fills or 10 bp cost lower every row by 0.03-0.10 Sharpe; the ranking holds (2x open 10 bp: OOS 1.97).
- 2x minus 1x, monthly differences: all n 82 sum +4.5, without top 5 -7.8, without top 10% -11.6; out-of-sample sum -2.3.
- 1x trade tails: n 971, sum +302 pt, without top 5 +279, without top 10% +20 (in-sample +35, out-of-sample +79); worst 5 -44. Pre-2020: n 151, +22.8, without top 10% +7.6.

## Verdict: refuted. Keep 1x.
The mid-fill 2x gain was an artifact: with real fills 2x lowers the mix Sharpe in every period (2.44 vs 2.52; OOS 2.22 vs 2.30), deepens maxDD and has the stack under half the account on 19% of days. Extra CAGR comes only with extra drawdown.
