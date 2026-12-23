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
[… 40 lines elided …]
- Not DAX (no European-hours data). No volume profile or footprint confirmation, which he uses when at his screen.
- Mechanical zones replace his secret ones, so this refutes the mechanical stand-in, not his discretion.
