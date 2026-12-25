# Short-squeeze fade (log 193 / 195), walk-forward by year with borrow fees: still weak, not deployable

**Verdict: weak, below a usable bar.** Log 193 checked one config picked on 2020-23 against 2024+. Here every one of the 1,080
fade configs (alarm tier, run-up, peak trigger, hold, buy-stop, target) is re-picked each year from all earlier years and traded the
next year. Trades from `squeeze_fade_rows.csv` (short at the next open, IBorrowDesk fee charged per day held, 0.2% slippage,
unborrowable days skipped). Script `engine/experiments/squeeze_fade_wf.py`, output `squeeze_fade_wf.txt`.

| walk-forward 2021-26 | n | median | mean | mean ex-top 5% | without best 3 | worst |
|---|---|---|---|---|---|---|
| pick by median | 50 | +4.0% | -1.5% | -5.0% | -5.0% | -52.1% |
| pick by mean ex-top 5% | 63 | +4.7% | +2.6% | +0.7% | +1.2% | -81.6% |

- About 10 trades a year; the pick changes most years; years swing from -44% to +26% median.
- The log 193 / 195 paper setup (top-0.5% alarm, +40% in 10 days, close 25% under the 5-day high, 20 sessions, stop +50%,
  target -30%): IS +13.1% / OOS +17.1% median, but by year 2020 -11%, 2022 -26% (squeeze-wave years lose), others +10% to +25%.
  Its neighbours in 2020-23 are -25% to -1%: it is the lucky cell.
- A short fade of squeezes, not a way into one. Keep the forward paper test (log 195); no money until it has a year of trades.
