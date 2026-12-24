# Short-squeeze fade: short the stock after the peak

**Verdict: weak lead, not adopted.** The config picked on 2020-23 alone stays positive on 2024+, but only barely: median +2.8%, n 22, and mean without the top 5% is -1.4%. Fading is the first squeeze trade in logs 187-191 with positive out-of-sample medians across most of the grid: 60% of configs in 2024+ against 25% in 2020-23. The win depends on wide stops, on daily bars without halts, and on a locate actually being available. It needs paper trading with real locates before any money goes in.

Script: `engine/experiments/squeeze_fade.py`. Output: `squeeze_fade.txt`, `squeeze_fade_rows.csv` (every trade of every config), `squeeze_fade_grid.csv`.

## Setup

- **Detector.** Log-187 squeeze score, the same detector and population as logs 187-190. The alarm is a score above the 2020-23 top-0.5% or top-2% cut on any of the 20 sessions up to the trigger. The no-detector baseline is any eligible name with high short interest.
- **Run-up.** The 5-session or 10-session close gain reached +40%, +60% or +100% on some session in the last 6.
- **Peak trigger** (one trade per name per 20 sessions):
  - first down close
  - close below the previous day's low
  - gap-down open below the previous low
  - close at least 15% or 25% under the 5-session high
- **Trade.** Short at the next open. Buy-stop at +25% or +50%, filled at the open when the price gaps through. Optional take-profit at -30%. Time exit at 5, 10 or 20 sessions.
- **Costs.**
  - IBorrowDesk fee: the annual rate from the last snapshot before the entry day, charged for the calendar days held.
  - Slippage: 0.2% round trip.
  - Names with no borrow row or zero available shares are skipped, because they cannot be shorted.
  - Trades with a split anywhere in the window are dropped.
- **Grid.** 1,080 configs, 899 with at least 30 trades in 2020-23. Each config is picked by its 2020-23 median and judged on 2024+.

## Results

| config | period | n | median | win | mean without top 5% | worst |
|---|---|---|---|---|---|---|
| **Picked on 2020-23:** top-2% alarm, +100% in 5 days, first down close, stop +50%, take-profit -30%, 20 sessions | 2020-23 | 30 | +22.2% | 67% | +3.8% | -54% |
| | 2024+ | 22 | **+2.8%** | 55% | -1.4% | -52% |
| Top-0.5% alarm, +40% in 10 days, 25% off the 5-day high, stop +50%, take-profit -30%, 20 sessions | 2020-23 | 56 | +13.1% | 55% | -5.0% | -97% |
| | 2024+ | 46 | +17.1% | 72% | +3.6% | -55% |
| No detector (high short interest only), +100% in 5 days, 15% off the high, stop +50%, take-profit -30%, 20 sessions | 2020-23 | 62 | +11.1% | 61% | -1.6% | -71% |
| | 2024+ | 44 | +8.5% | 61% | +3.4% | -50% |
| Best with the close-below-previous-low trigger | 2024+ | 67 | -0.6% | 48% | -8.7% | -55% |
| Best with the gap-down trigger | 2024+ | 36 | -0.6% | 47% | -7.8% | -87% |

- **Tails.** About one trade in 20 loses 50% or more: the stop plus overnight gaps. Configs with a +25% stop are only 8 of the top 40 on 2020-23; most of the top configs use +50%.
- **Meme names.** Removing GME, AMC and BBBY barely changes the medians (2020-23 +12.4%, 2024+ +2.8% for the picked config), so the result is not carried by them.
- **2021.** Medians excluding 2021 stay positive (+15.3% for 2020-23 on the picked config).
- **Fees.** The median borrow fee was 6-11% a year on detector names and 2-3% on the high short interest baseline.
- **Detector.** The detector adds little. The no-detector baseline is about as good on 2024+ (+8.5%).

## Limits

- Daily bars only: no intraday halts, so stops fill at the open even after a halt. The availability snapshot is from the previous day, so a locate on the day is not guaranteed. Hard-to-borrow recalls are not modeled.
- The samples are small: 22-46 trades on 2024+ for the top configs. Neighboring configs swing from -5% to +17%.
- Costs are optimistic: 0.2% slippage on stocks that are often under $5 with wide spreads. The earlier squeeze studies used 0.5% (at $5 and above) or 1.5% (under $5). That costs about 1 point of median, which does not flip the sign of the leading configs.
- Prices are unadjusted Polygon grouped daily bars.

## Next

Paper-trade the top-0.5% alarm, +40% in 10 days, 25% off the high config and the no-detector baseline, with real locates and fees (IBKR).

## Forward test (log 195)
`python -m engine.experiments.squeeze_fade paper`, Celery `squeeze-fade-paper-daily` weekdays 23:10 UTC: new triggers of the OOS-best,
no-detector and IS-picked configs go to `engine/.cache/paper/squeeze_fade.jsonl` with that day's IBKR borrow fee and shares available.
Score after 20 sessions per signal; judge by median and tails per config, not the mean.
