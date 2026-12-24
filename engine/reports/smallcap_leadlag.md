# Volume lead-lag inside small caps (2026-12-24)

Script: `engine/experiments/smallcap_leadlag.py`, raw output `smallcap_leadlag.txt`. Universe = smallcap_signals.py
(point-in-time cap < $2B, delisted kept, same bad-print mask), dollar-volume floor $1M. Terciles by lagged dollar volume,
picked on each week's first session and held buy-and-hold for 5 sessions. 25 bp a side on the weekly change of weights.
Book: hold the low-volume tercile next week only after the high-volume tercile rose (Chordia & Swaminathan).

**First version was a bias:** equal weights rebalanced daily on illiquid names gave "hold low-vol always" Sharpe 2.32
and 250% CAGR on biotech. That is bid-ask bounce (Blume-Stambaugh), not alpha. Weekly buy-and-hold removes it.

| group | slope next-week low-vol on high-vol | lead-lag book Sharpe all/IS/OOS, CAGR, DD | hold low-vol always | stack +0.25x |
|---|---|---|---|---|
| all small | -0.034 | -0.08 / -0.46 / 0.08, -4.2%, -81% | 0.38 | 1.86 (base 2.19) |
| biotech small | -0.060 | 0.04 / -0.70 / 0.29, -4.8%, -90% | 0.47 | 1.73 |
| non-bio small | -0.003 | 0.24 / 0.36 / -0.14, 3.0%, -59% | 0.49 | 2.02 |

Median week of the lead-lag book is negative in all three groups; without the best 10 days, Sharpe is -0.16 to -0.59.

**Verdict: refuted.** No lead from high-volume to low-volume small caps (slope ~0 or negative), every book lowers the stack.
