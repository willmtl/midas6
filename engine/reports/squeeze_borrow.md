Verdict: REFUTED. Borrow-fee history barely improves detection (OOS AUC 0.804 -> 0.812, OOS top-0.5% precision 7.4% -> 8.8%) and no stock entry works OOS: every family's IS-best config has an OOS median between -8.5% and -19.2%, and none of the top 200 IS configs has an OOS median > 0.

# Short-squeeze detection and entry with IBorrowDesk borrow history

Script: `engine/experiments/squeeze_borrow.py` (run: `deck-stack exec backend -- timeout 2h python -u -W ignore -m engine.experiments.squeeze_borrow`).
Full output: `squeeze_borrow.txt`. Best-config trades of each family: `squeeze_borrow_rows.csv`. Top-200 IS grid: `squeeze_borrow_grid.csv`.
Prior work: log 187 (detection, `short_squeeze_warn`), log 188 (`squeeze_entry`) and log 189 (round 2).

## Setup
- Data: IBorrowDesk US daily history (`engine.data.borrow()`), joined on ticker to the 187 panel (5,324 tickers, 2019-08..2026-12). 4,149 tickers matched. 88% of the IS population name-days have a borrow row, and 96% of the OOS ones.
- Timing: the borrow value used on day d is the previous session's row, forward-filled for at most 5 days. No look-ahead.
- Borrow features:
  - log fee
  - fee change over 5 and 20 sessions
  - log available shares and its 5-session change
  - available shares versus their 60-session max (drawdown)
  - fee spike: fee >= 2x its 20-session median and >= 5%
  - missing-data flag
- Model: the same L2 logistic regression as the 187 model, fit on IS 2020-23 and judged on OOS 2024+.
- Entry: the triggers, exits, costs and IS grid objective of round 1 (`squeeze_entry`).
- Watchlist families, all in one grid:
  - borrow model: top-k, or above the IS score cut
  - borrow trigger, on high-SI names in the last 5 or 10 sessions:
    - `bspike`: fee spike
    - `bsq`: fee +50% and available shares halved within 5 sessions
    - `bhot`: fee >= 20%
  - 187 model, for a same-sample comparison

## 1) Detection (event = +50% run within 10 sessions)

| model | AUC IS | AUC OOS | top 0.5% OOS precision | top 0.5% OOS recall | top 0.1% OOS precision |
|---|---|---|---|---|---|
| 187 (no borrow) | 0.802 | 0.804 | 7.4% (446 alarms) | 11.4% | 8.1% (161) |
| 187 + borrow | 0.817 | 0.812 | 8.8% (388 alarms) | 11.4% | 6.2% (161) |

Borrow-only rules on the population, OOS precision:

| rule | OOS precision | alarms/month |
|---|---|---|
| `bspike` | 3.2% | 12.3 |
| `bsq` | 2.8% | 15.0 |
| `bhot` | 6.3% | 10.1 |

All three are below the models.

- Coefficients: the only borrow feature with weight is low available shares (-0.41 per IS sd). Fee level, fee change and spikes get roughly 0.
- High SI and a low price already carry most of what the fee says.
- Famous events, alarm in the 10 sessions before the event:

| event | fee at start | 187 alarm | borrow alarm |
|---|---|---|---|
| GME 2021-01-05 | 22.6% | no | no |
| AMC 2021-05-13 | 80%, up 1.9 log in 5 days | no | no |
| BBBY 2022-07-27 | 4.8% | yes | yes |

## 2) Entry (stock, net of costs). IS-best config of each family

| family | config | IS n | IS median | IS win | IS ex-top-5% mean | OOS n (per month) | OOS median | OOS win | OOS ex-top-5% mean | OOS worst |
|---|---|---|---|---|---|---|---|---|---|---|
| borrow trigger (also the best overall) | `bspike` n10, day >= +15%, volume >= 3x, close top 25%, entry at the trigger close, stop -20%, exit at 20 sessions | 43 | -1.2% | 49% | +15.1% | 45 (1.4) | -19.2% | 36% | -7.6% | -67.7% |
| borrow model | top5 n10, day >= +5%, volume >= 5x, gap up, entry at the close, stop -8%, exit at 5 sessions | 41 | -8.5% | 39% | +11.9% | 28 (0.9) | -8.5% | 18% | -3.9% | -12.9% |
| 187 model | top10 n10, day >= +15%, volume >= 5x, entry at the close, stop -8%, target +50%, exit at 20 sessions | 56 | -8.5% | 36% | +5.1% | 38 (1.3) | -8.5% | 8% | -6.2% | -9.8% |

- Ex-2021, OOS medians: -19.2%, -8.5% and -8.5%.
- Ex GME/AMC/BBBY, IS ex-top-5% mean: +11.0% (borrow trigger), +7.2% (borrow model), +4.2% (187 model). The OOS results are unchanged, because those names have no OOS trades.
- GME/AMC/BBBY trades:
  - borrow model: GME +349%, AMC +162%, BBBY +58%
  - borrow trigger: GME -21%, AMC +255%, BBBY +5%
  - 187 model: GME +139%, AMC no trade, BBBY +50%
- The IS edge comes from a handful of huge winners in 2020-21: AMC, FTSI, GME, RYTM.
- Best config by year: median >= 0 only in 2020 and 2022. 2024 is -19.9%, 2025 -15.8%, 2026 -3.7%.
- Grid robustness:
  - top 200 IS configs (182 of them borrow trigger): OOS ex-top-5% mean > 0 in 0%, OOS median > 0 in 0%, median OOS median -12.7%
  - of all 136,080 configs, IS median > 0 in only 1%

Baselines with the same trigger and exits, OOS:

| baseline | OOS median | OOS ex-top-5% mean | n |
|---|---|---|---|
| every high-SI name | -3.0% | -2.9% | 814 |
| every name | -3.9% | -3.9% | 1,801 |

Each watchlist does worse than the plain high-SI baseline OOS.

## 3) Live
`squeeze_borrow_entries(date)` returns the triggers at the close of `date` for `BEST`, the `bspike` config refuted above. It is kept only for paper-trading or monitoring. It rebuilds the panels from the caches: refresh short interest, grouped bars and the IBorrowDesk export first.

## Limits
- IBorrowDesk `ticker` is IB's latest symbol. Renamed or delisted names whose old symbol differs do not match the Polygon panel, except for a `ticker+Q` fallback (BBBY -> BBBYQ).
  - When one ticker has several conids on the same date, the highest conid is kept.
- Before 2021-02 the rows are one 09:30 snapshot. After that they are a daily row whose intraday timing is unknown. Lagging by one session avoids look-ahead in both cases, but it costs about a day of freshness.
- No borrow cost is charged to long trades, and none applies. The fee only matters as a signal.
- Prices are daily bars only: no intraday data or halts. A trigger-close entry is a 15:50 proxy.
- OOS trade counts are small: 28-48 per config.
- No options were used (ThetaData was excluded from this task).
