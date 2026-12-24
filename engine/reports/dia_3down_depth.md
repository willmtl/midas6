# 3 down days by drop size on DIA (2026-12-24): refuted, every variant lowers the stack

Script: `engine/experiments/iwm_3down_depth.py DIA`, raw output `dia_3down_depth.txt`. Same rule and costs as
`iwm_3down_depth.md`: DIA 2000-01..2026-12, three down closes, buy at the close, 2 bp a side, stack "A+3D take 4x, wait".

| rule (close > SMA200), hold 5 | trades | Sharpe 2000-19 | Sharpe 2020+ | without best 10 days | stack + 1x (all / IS / OOS) |
|---|---|---|---|---|---|
| any drop | 191 | 0.26 | 0.35 | 0.10 | 2.19 -> 2.10 / 2.42 -> 2.54 / 1.91 -> 1.57 |
| drop >= 1.5% | 113 | 0.33 | 0.36 | 0.11 | 2.09 / 2.49 / 1.61 |
| drop >= 3% | 25 | 0.09 | 0.28 | -0.21 | 2.09 / 2.39 / 1.72 |

Best of all cells 2.16 (drop >= 2.5%, hold 7; OOS 1.76); no-filter best 1.75. The stream is weak on its own (Sharpe
0.15-0.33, near zero without the best 10 days): large caps don't bounce enough after 3 down days.

Verdict: refuted. Drop-size idea across 6 ETFs: IWM and IWC lead (3% minimum drop, stack 2.36); XBI, SPY, QQQ, DIA refuted.
