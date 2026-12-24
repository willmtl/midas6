# 3 down days by drop size on SPY (2026-12-24): refuted, the drop filter hurts and nothing adds OOS

Script: `engine/experiments/iwm_3down_depth.py SPY`, raw output `spy_3down_depth.txt`. Same rule and costs as
`iwm_3down_depth.md`: SPY 2000-01..2026-12, three down closes, buy at the close, 2 bp a side, stack "A+3D take 4x, wait".

| rule (close > SMA200), hold 5 | trades | Sharpe 2000-19 | Sharpe 2020+ | without best 10 days | stack + 1x (all / IS / OOS) |
|---|---|---|---|---|---|
| any drop | 194 | 0.55 | 0.95 | 0.51 | 2.19 -> 2.23 / 2.42 -> 2.64 / 1.91 -> 1.77 |
| drop >= 1.5% | 117 | 0.53 | 0.66 | 0.37 | 2.12 / 2.47 / 1.73 |
| drop >= 2% | 85 | 0.45 | 0.40 | 0.21 | 2.04 / 2.45 / 1.56 |
| drop >= 4% | 10 | 0.11 | 0.27 | -0.31 | 2.09 / 2.40 / 1.72 |

Opposite of IWM/IWC: on SPY a bigger minimum drop makes it worse, because 3%+ three-day drops are rare (a few per year
at most) and the stack is already long QQQ through the same dips. The plain rule helps 2020-23 (2.42 -> 2.64) but lowers
OOS 2024+ (1.91 -> 1.77). Best knife-edge cell (drop >= 3%, hold 7) 2.17. No-filter variants: best 1.80.

Verdict: refuted on SPY. The drop-size effect is a small-cap one (IWM, IWC), not a general index one.
