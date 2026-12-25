# polymm sweep: speed, pull rule, spread, early stop (2026-12-25)

Same 18.5 h holiday snapshot as polymm_backtest_1.md (1544 windows, 16 markets). One flag changed from the defaults per
row unless noted. Pick on the first half, judge on the second; never on the total ([[no-average-verdicts]]).
Full reports: rerun `python3 backtest.py data/2026-12-2[45].jsonl.gz <flags>` (16 min each).

| config | flags | windows | total | median | w/o best 5% | 1st half total / median | 2nd half total / median | 30 s markout | fills |
|---|---|---|---|---|---|---|---|---|---|
| base | `` | 1544 | -24525.19 | -13.63 | -39848.26 | -14406.86 / -13.86 | -10118.32 / -13.16 | -0.0150 | 157247 |
| lat20 | `--lat_ms 20` | 1544 | -7626.02 | -4.02 | -26262.60 | -5638.11 / -4.80 | -1987.91 / -3.72 | -0.0080 | 123487 |
| lat300 | `--lat_ms 300` | 1544 | -32020.82 | -17.45 | -45708.62 | -18493.18 / -18.71 | -13527.64 / -15.63 | -0.0185 | 170475 |
| lead100 | `--bn_lead_ms 100` | 1544 | -12137.71 | -8.11 | -29583.83 | -7813.03 / -7.14 | -4324.68 / -9.44 | -0.0100 | 128843 |
| lead300 | `--bn_lead_ms 300` | 1544 | -4951.99 | -2.50 | -22984.12 | -4482.03 / -2.46 | -469.96 / -2.77 | -0.0080 | 117661 |
| lead500 | `--bn_lead_ms 500` | 1544 | -1680.95 | -0.90 | -20315.86 | -2906.38 / -3.94 | +1225.43 / +1.11 | -0.0075 | 115017 |
| pull3 | `--pull_bps 3` | 1544 | -23775.69 | -14.07 | -38732.15 | -14313.69 / -15.63 | -9462.00 / -12.59 | -0.0150 | 147643 |
| pull5 | `--pull_bps 5` | 1544 | -24428.32 | -14.53 | -39656.46 | -14318.50 / -16.39 | -10109.82 / -13.52 | -0.0150 | 153162 |
| pull10 | `--pull_bps 10` | 1544 | -24596.46 | -13.74 | -39852.71 | -14641.05 / -14.58 | -9955.42 / -12.62 | -0.0150 | 155558 |
| hs04 | `--half_spread 0.04` | 1544 | -14876.46 | -5.96 | -29882.90 | -9645.51 / -5.76 | -5230.95 / -6.51 | -0.0100 | 99756 |
| stop120 | `--stop_before_end_s 120` | 1544 | -14513.92 | -6.81 | -29690.72 | -11581.18 / -9.04 | -2932.73 / -5.10 | -0.0100 | 108225 |
| xrp | `--assets xrp` | 386 | -2074.96 | +0.00 | -4765.81 | -1460.60 / -0.83 | -614.36 / +1.50 | -0.0050 | 14031 |
| fast_all | `--lat_ms 20 --bn_lead_ms 300 --pull_bps 5` | 1544 | -1710.47 | -2.51 | -20804.97 | -2993.00 / -3.89 | +1282.53 / -0.49 | -0.0075 | 112789 |
| combo | `--lat_ms 20 --bn_lead_ms 300 --pull_bps 5 --half_spread 0.03 --stop_before_end_s 60` | 1544 | +651.79 | -1.21 | -17269.03 | -1375.97 / -3.21 | +2027.76 / +0.01 | -0.0055 | 76482 |

## Findings
- Speed is the biggest lever, but it is not enough. Order latency 300 / 150 / 20 ms: total -$32.0k / -$24.5k / -$7.6k.
  Binance head start 0 / 100 / 300 / 500 ms: -$24.5k / -$12.1k / -$5.0k / -$1.7k.
- Pull-on-jump driven by Binance spot does nothing (pull3/5/10 about equal to base). Quotes already requote on every
  spot move, so a spot trigger is redundant. The perpetual futures trigger (recorded from now on) is the real test.
- Quoting wider (4c) or stopping 120 s before the end each cut losses by about 40%. Both halves still lose.
- Best case `combo` (20 ms orders, a 300 ms head start, which is better than private fibre, the pull rule, 3c, stop 60 s):
  total +$652 but median window -$1.21 and -$17.3k without the best 5%. Second-half median +$0.01. The profit is all
  tail windows: no edge. xrp alone: median $0, -$4.8k without the best 5%.
- Verdict on this snapshot: even a professional-grade setup only gets to about breakeven, so infrastructure spending
  (servers, fibre, Chainlink) is not justified now. Caveats: one holiday day, 14 configs (selection bias), the
  perpetual futures signal untested.

## Next
Record about a week with the perpetual futures feed (needs the push to land and a recorder recreate), then test the
perp-driven pull, plus a wider spread and an early stop together, on January data.
