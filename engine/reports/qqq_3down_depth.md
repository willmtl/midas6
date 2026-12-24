# 3 down days by drop size on QQQ (2026-12-24): refuted, every variant lowers the stack

Script: `engine/experiments/iwm_3down_depth.py QQQ`, raw output `qqq_3down_depth.txt`. Same rule and costs as
`iwm_3down_depth.md`: QQQ 2000-01..2026-12, three down closes, buy at the close, 2 bp a side, stack "A+3D take 4x, wait".

| rule (close > SMA200), hold 5 | trades | Sharpe 2000-19 | Sharpe 2020+ | without best 10 days | stack + 1x (all / IS / OOS) |
|---|---|---|---|---|---|
| any drop | 191 | 0.40 | 0.67 | 0.29 | 2.19 -> 2.01 / 2.42 -> 2.35 / 1.91 -> 1.67 |
| drop >= 1.5% | 172 | 0.57 | 0.79 | 0.46 | 2.08 / 2.49 / 1.66 |
| drop >= 5% | 18 | 0.24 | 0.36 | -0.11 | 2.01 / 2.39 / 1.60 |

Best of all cells (min drop 0-7% x hold 3/5/7) 2.08; no-filter best 1.71. On its own the stream is fine (Sharpe up to
0.64, 1.5%+ drops positive in every period), but the stack is a QQQ put-selling book that already loads up on QQQ after
dips, so a QQQ dip-buy doubles the same risk instead of diversifying it. Drops under 1.5% lose in 2020-23 (median -3.49%).

Verdict: refuted as an add to the stack. Drop-size summary: IWM and IWC lead (3% minimum drop, stack 2.36), XBI, SPY,
QQQ refuted.
