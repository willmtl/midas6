# 3 down days by drop size on IWC (micro caps) (2026-12-24): same lead as IWM, a 3% minimum drop

Script: `engine/experiments/iwm_3down_depth.py IWC`, raw output `iwc_3down_depth.txt`. Same rule and costs as
`iwm_3down_depth.md`: IWC 2005-08..2026-12, three down closes, buy at the close, 2 bp a side, stack "A+3D take 4x, wait".

| rule (close > SMA200), hold 5 | trades | Sharpe 2005-19 | Sharpe 2020+ | without best 10 days | stack + 1x (all / IS / OOS) |
|---|---|---|---|---|---|
| any drop | 141 | 0.30 | 1.00 | 0.35 | 2.19 -> 2.22 / 2.42 -> 2.36 / 1.91 -> 2.08 |
| drop >= 2% | 103 | 0.25 | 1.02 | 0.32 | 2.21 / 2.36 / 2.07 |
| drop >= 3% | 70 | 0.34 | 1.34 | 0.50 | 2.36 / 2.65 / 2.04 |
| drop >= 4% | 39 | 0.29 | 1.26 | 0.40 | 2.33 / 2.65 / 1.96 |
| drop >= 5% | 22 | 0.25 | 1.20 | 0.28 | 2.29 / 2.61 / 1.93 |

Knife-edge (2.5-3.5% x hold 3/5/7): hold 3 lowers the stack OOS everywhere (1.82-1.83); hold 5-7 at 2.5-3.5% gives
2.30-2.43, OOS 2.00-2.10, without best 10 days 0.43-0.50. Smoother than IWM: 2.5% also works (2.33, OOS 2.10).
Without the SMA200 filter every variant lowers the stack (best 1.78). Small drops (1.5-3%) lost in 2020-23
(median -3.56%, 14 trades).

Verdict: lead, same as IWM, not adopted. Signal days (drop >= 3%, 2005+): IWM 82, IWC 103, 58 shared (71% of IWM's), so this mostly
confirms the IWM rule rather than adding a second stream; the two not tested together. Paper-trade one of them.
