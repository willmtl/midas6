# 3 down days hold 5 on XBI, split by the size of the 3-day drop (2026-12-24): refuted, every variant lowers the stack

Script: `engine/experiments/iwm_3down_depth.py XBI`, raw output `xbi_3down_depth.txt`. Same rule and costs as
`iwm_3down_depth.md`: XBI 2006-02..2026-12, three down closes, buy at the close, 2 bp a side, stack "A+3D take 4x, wait".

| rule (close > SMA200) | trades | Sharpe 2006-19 | Sharpe 2020+ | without best 10 days | stack + 1x (all / IS / OOS) |
|---|---|---|---|---|---|
| any drop | 144 | 0.29 | 0.44 | 0.11 | 2.19 -> 1.93 / 2.42 -> 2.19 / 1.91 -> 1.64 |
| drop >= 3% | 102 | 0.16 | 0.62 | 0.06 | 2.07 / 2.42 / 1.67 |
| drop >= 5% | 31 | -0.34 | 0.50 | -0.47 | 2.06 / 2.41 / 1.63 |

Best of all 30 cells (min drop 0-7% x hold 3/5/7): 2.15 (drop >= 3.5%, hold 5), still below the stack's 2.19. Without the
SMA200 filter: 1.38-1.45. Without the best 10 days nearly every cell is at or below zero: XBI's bounces are a few big
days, and 2020-23 dips kept falling (3-5% bucket median -1.34%, 17 trades). 2024+ is positive in every bucket (n 4-28),
too short to rest on.

Verdict: refuted. The drop-size filter that helps on IWM does not carry to biotech; XBI is too volatile and trend-driven
for a 5-day bounce at 1x size.
