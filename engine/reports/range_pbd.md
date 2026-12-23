# Patrick Nill's 15-minute range setups ("P / b / D"), IQCapital video 2hyqdVF0JVk, 2026-12-23

**Verdict: refuted (mechanical version).** 24 variants. Win rate is 16-37%, not the claimed 60-75%. Profit factor is 0.45-1.61, mostly below 1, not ~2. No variant has a full-period Sharpe above +0.24, and none is positive in both IS and OOS with any size. Wherever the total is positive, the top 5% of trades carry all of it.

Script: `engine/experiments/range_pbd.py`. Raw output: `engine/reports/range_pbd.txt`.

## Claim (his words, discretionary, trades DAX and oil)
- **Market model.** Markets range about 70% of the time. A big move, then a range forms: P (move up then range), b (move down then range), D (range). A range is valid only after its third touch, which takes about half a day on 15-minute charts. The 4-hour chart gives the big picture.
- **Range trade.** Limit order at one edge, target the other edge, usually no partials.
- **Breakout.** A close outside the range, then a pullback (a "second lower low"), then a new extreme. Target: copy the length of the initial move, or the next range ("fair value to fair value"). He prefers a small zone after a big move.
- **Failed breakdown, then reclaim.** Price dips under the range and closes back inside: long, stop under the dip, hold past the top, 30% partial at the top. He prefers the long side.
- **Skips.** Setups completing in the evening (overnight risk), entries just before news, strong trends (e.g. oil +20% in 2 weeks).
- **Numbers.** RR of at least 3. Win rate 60-75% a year in the Robbins Cup. Profit factor ~2. Worst streak 15 losses.
- **Not disclosed.** His zone-drawing and zone-resizing rules ("secret"). He also uses volume profile and footprint when at his screen.

## Test
- **Bars.** Regular-session 15-minute bars, 2020-2026: QQQ, SPY, and USO (oil). USO starts 2020-05, after its 1:8 reverse split.
- **Range.** The last N bars (N = 13, half a day; or N = 26, a day) with width W. The prior N-bar impulse must be at least 2W, and both edges need touches (3+ in total).
- **Setups.** Fade, breakout and reclaim as he describes them. Reclaim exits either at the other edge or at 3R.
- **Rules.** No entries in the last hour. Time exit after 5 sessions. Costs 1 bp a side (USO 2 bp). Pessimistic intrabar order.

## Results (n / win / PF / Sharpe; all | IS 2020-23 | OOS 2024+)
    QQQ N13 breakout | all 201 23% 0.88 -0.30 | IS 112 27% 1.10 +0.06 | OOS 89 19% 0.61 -0.78
    QQQ N13 fade | all 583 20% 0.80 -0.90 | IS 321 23% 0.91 -0.41 | OOS 262 17% 0.63 -1.72
    QQQ N13 reclaim | all 491 33% 0.81 -0.63 | IS 276 36% 0.93 -0.07 | OOS 215 30% 0.65 -1.35
    QQQ N13 reclaim3 | all 487 22% 0.86 -0.79 | IS 276 22% 0.79 -0.68 | OOS 211 23% 0.97 -0.93
    QQQ N26 breakout | all 116 16% 0.79 -0.46 | IS 57 19% 1.12 -0.03 | OOS 59 12% 0.45 -1.00
    QQQ N26 fade | all 210 21% 0.79 -0.39 | IS 105 25% 0.89 -0.06 | OOS 105 17% 0.66 -0.78
    QQQ N26 reclaim | all 206 26% 0.91 -0.35 | IS 100 26% 0.91 +0.05 | OOS 106 25% 0.92 -0.87
    QQQ N26 reclaim3 | all 211 27% 1.13 +0.22 | IS 106 30% 1.02 +0.45 | OOS 105 25% 1.26 -0.03
    SPY N13 breakout | all 196 19% 0.51 -0.99 | IS 103 18% 0.50 -0.86 | OOS 93 19% 0.52 -1.15
    SPY N13 fade | all 555 21% 0.87 -0.54 | IS 324 22% 0.96 -0.29 | OOS 231 19% 0.70 -1.03
    SPY N13 reclaim | all 465 31% 0.87 -0.62 | IS 266 30% 0.92 -0.39 | OOS 199 33% 0.77 -1.09
    SPY N13 reclaim3 | all 441 24% 0.98 -0.67 | IS 253 25% 0.99 -0.40 | OOS 188 24% 0.97 -1.08
    SPY N26 breakout | all 116 18% 0.69 -0.26 | IS 55 15% 0.45 -0.49 | OOS 61 21% 1.09 -0.04
    SPY N26 fade | all 211 22% 0.83 -0.32 | IS 105 18% 0.70 -0.73 | OOS 106 26% 1.03 +0.15
    SPY N26 reclaim | all 205 26% 1.36 +0.24 | IS 104 25% 1.35 +0.34 | OOS 101 28% 1.37 +0.05
    SPY N26 reclaim3 | all 204 27% 1.44 +0.14 | IS 106 29% 1.32 +0.22 | OOS 98 26% 1.61 +0.05
    USO N13 breakout | all 207 23% 0.71 -0.19 | IS 108 22% 0.69 -0.13 | OOS 99 23% 0.74 -0.26
    USO N13 fade | all 576 26% 1.03 +0.08 | IS 312 24% 1.00 -0.34 | OOS 264 29% 1.06 +0.62
    USO N13 reclaim | all 458 36% 0.76 -0.47 | IS 250 36% 0.69 -1.21 | OOS 208 37% 0.87 +0.20
    USO N13 reclaim3 | all 459 25% 0.74 -0.47 | IS 251 25% 0.78 -0.98 | OOS 208 25% 0.69 +0.05
    USO N26 breakout | all 133 23% 0.87 -0.05 | IS 74 20% 0.68 -0.07 | OOS 59 27% 1.12 -0.04
    USO N26 fade | all 251 25% 0.95 -0.20 | IS 141 23% 0.98 -0.10 | OOS 110 27% 0.90 -0.31
    USO N26 reclaim | all 239 25% 1.28 +0.22 | IS 132 29% 1.45 +0.40 | OOS 107 21% 1.03 -0.09
    USO N26 reclaim3 | all 247 26% 1.04 -0.34 | IS 134 26% 1.04 -0.37 | OOS 113 26% 1.02 -0.31

Columns per period: n, win %, profit factor, Sharpe.

## Tails (no-average rule)
- Total profit, where positive, sits entirely in the top 5% of trades:
  - SPY N26 reclaim: total +10.7% = top 5% +18.7%, rest -8.0%.
  - QQQ N26 reclaim3: +7.7% = +24.6% / -16.9%.
  - USO N13 fade: +5.9% = +92.7% / -86.8%.
- The median trade is negative in every variant (QQQ N13 fade -0.18%, SPY N26 reclaim -0.11%).
- Win rate is 16-37%: the targets are rarely reached and losses are cut at the stop. That profile is the opposite of his
  60-75% win rate.

## Read
- The only positive cells are the day-long (N26) reclaim variants on SPY, QQQ and USO, his preferred setup:
  - Sharpe +0.14 to +0.24 overall, with OOS at about 0 (-0.09 to +0.05).
  - That is at most a weak, not tradeable edge, far below the stack (Sharpe ~2.4-3.0).
- The fade (his "range trade") and the breakout lose almost everywhere. USO N13 fade (OOS +0.62) is negative IS and
  depends on its top 5% of trades.
- Not DAX (no European-hours data). No volume profile or footprint confirmation, which he uses when at his screen.
- Mechanical zones replace his secret ones, so this refutes the mechanical stand-in, not his discretion.
