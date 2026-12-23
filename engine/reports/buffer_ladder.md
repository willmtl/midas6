# Buffer ETF ladder vs QQQ (List 9 #2): no edge over plain de-risking; cap/buffer-based selection blocked

Script `engine/experiments/list9/buffer_ladder.py`, output `buffer_ladder.txt`.

**Setup.** Innovator Power Buffer ETFs (15% buffer). Nasdaq-100 quarterly series NJAN/NAPR/NJUL/NOCT (2020-07+); S&P
monthly series PJAN..PDEC (2020-05+). Polygon daily closes, total return (cash dividends added on ex-dates; the buffer
ETFs pay none). Ladder = equal weight, rebalanced monthly, which mixes outcome dates the way the idea asks. Compared with
the benchmark and with beta-matched benchmark + T-bills (BIL), at the ladder's measured daily beta (0.44 QQQ, 0.46 SPY).

| | CAGR | vol | maxDD | worst month | IS ..2023 | OOS 2024+ |
|---|---|---|---|---|---|---|
| Nasdaq buffer ladder | +9.2% | 10.8% | -16.6% | -7.3% | +28.4% | +38.0% |
| 0.44 x QQQ + BIL | +9.7% | 10.2% | -16.1% | -6.1% | +32.3% | +37.5% |
| QQQ | +17.3% | 23.2% | -35.1% | -13.6% | +67.2% | +68.9% |
| S&P buffer ladder | +9.7% | 8.1% | -10.3% | -4.6% | +38.0% | +32.9% |
| 0.46 x SPY + BIL | +9.6% | 7.8% | -11.2% | -4.2% | +36.2% | +33.9% |

- Tails: in the five worst QQQ months (2022) the Nasdaq ladder lost 35-55% of QQQ's drop (-7.3% in 2022-04 vs -13.6%),
  about what a 0.44-beta position loses. The buffer only engages near the outcome-date reset, and a ladder averages
  it away. Down capture 0.35, up capture 0.43.
- The ladder matches a beta-matched stock + T-bill mix (Nasdaq -0.5%/yr, S&P +0.1%/yr) and has a worse worst month.
  It buys no convexity we cannot get by holding less QQQ.

**Blocked part.** The idea also chooses which funds to buy by the remaining upside and buffer at the actual purchase
price. That needs each fund's daily remaining cap and buffer history. Innovator publishes only the current values
(and starting caps per outcome period in press releases). We have neither, so the selection rule was not tested.
**Unblocks:** scrape Innovator's daily "remaining cap / remaining buffer" table from now on, or rebuild it from
each series' outcome-start caps (press releases) plus the reference index path.

**Not done:** "QQQ + our own put spread" at the same capital. The live H sleeve already prices our put spread
(stack_orders `H`); a like-for-like requires matching the ladder's 0.44 beta with QQQ + puts. That costs more ThetaData and
is moot, because the ladder does not beat beta-matched stock + T-bills.

**Verdict: refuted as an equity replacement** (no edge over beta-matched QQQ + T-bills, IS or OOS). The cap/buffer
selection part is blocked.
