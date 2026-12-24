# Low-float runners (2026-12-24)

Source: Finviz EHGO page (nano-cap, 1.1M float, +95% on 64x relative volume, no news, after a 1-for-16 reverse split
and three registered direct offerings). Question: is there anything to trade before, during or after such a run?

Script `engine/experiments/low_float_runners.py` (stages `daily`, `intra`, `extra`, `book`); raw output
`low_float_runners.txt`, `_intra.txt`, `_extra.txt`, `_book.txt`; trades `_book.csv`, `_intra.csv`.
- Universe: every US ticker that traded (Polygon grouped daily, unadjusted, delisted included), 2017-2026, letters-only
  tickers, ticker-days within 10 days of a split dropped.
- Runner day: close at least 1.5x the prior close, volume at least 10x the 20-day median, prior close $0.50+, dollar
  volume $1M+. 5,854 runner days (in-sample 2017-2021: 2,117; out-of-sample 2022+: 3,737).
- Shares outstanding on the date (Polygon ticker details) stands in for float (true float not available); shares 40
  days later measure dilution. News = Polygon news (covers small caps from 2021). Reverse split = Polygon splits in the
  prior 180 days. A ticker that delists is marked at its last close (pessimistic for shorts: real recoveries are ~0).
- "EHGO type": under 5M shares, no news, reverse split in the prior 180 days or 80%+ below the 52-week high.
- Costs: 1% round trip; shorts also pay borrow at 100/300/600% a year.

## Result: runners decay hard; long side dead; short side only works at borrow nobody gets
### Day after (long sign, gross, out-of-sample)
| hold | all | shares < 5M | EHGO type |
|---|---|---|---|
| close -> next open | mean -3.36%, median -4.89%, t -8.4 | median -8.05% | median -8.10% |
| next open -> close +20 days | mean -11.2%, median -23.2% | median -32% | mean -22.9%, median -33.3%, t -10.1, 17% up |

- Next-day open-to-close fade: in-sample -3.75% (t -8.1), out-of-sample -0.22% (median -1.19%). Gone out-of-sample.
- Every condition fades: reverse split in prior 180 days (median -33% over 20 days), second day of a run (-43%),
  market cap under $10M (-31%). Relative volume 10-30x is the only bucket near zero overnight.
- Right tail stays fat: p95 of the 20-day hold is +60% to +98% in every bucket.
- Dilution: shares up 20%+ within 40 days for 37% of under-5M events and 41% of EHGO type. Diluted names (look-ahead)
  fall more: 20-day median -39% vs -23%.
- Long trades lose after costs everywhere (close -> next open -4.36%, close -> next close -4.7% out-of-sample).

### Short at the next open, hold 20 days, net of 1% and 100%/yr borrow
- EHGO type out-of-sample +14.2% per trade (t 6.3); under 5M shares +9.7%. p5 -70% to -84%.
- Median 5-day short positive in every year 2017-2026.
- Squeezes: DRUG 2024-10-14 +1,733% in 5 days; worst 20-day shorts DRUG -1,414%, ZAPP -674%, NCI -485%,
  APVO -359%, QMCO -344%.

### Book: 2% of capital per name, summed by entry month
| set, borrow | per year | monthly Sharpe | max drawdown | positive years |
|---|---|---|---|---|
| EHGO type, 100%/yr | +19.1% | 1.41 | -21% | 8/10 |
| EHGO type, 300%/yr | -1.5% | | | |
| EHGO type, 600%/yr | -32% | | | |
| under 5M shares, 100%/yr | +23.7% | 1.01 | -41% | |

- Buy-stops at +50/+100/+200% on daily highs kill it (about 0%/yr at 100% borrow): squeezes hit the stop, then the stock
  collapses anyway. The edge is holding through the squeeze.
- Break-even borrow is about 200%/yr; real borrow is a median 145%/yr with a long tail of several hundred percent
  (EHGO itself: not shortable, no options; see below). Not tradeable for us as a stock short.

## Intraday and after hours (1-minute bars incl. extended hours, 5,814 events, net 1% round trip)
Raw: `low_float_runners_intra.txt`. After-hours move by 16:30 tells nothing about day 2 (corr +0.00).
| leg | IS mean / median | OOS mean / median (t) |
|---|---|---|
| long 16:05 -> 19:59 after hours | +0.03% / -1.05% | -1.38% / -1.66% (t -4.6) |
| long 16:05 -> next open | -0.27% / -4.63% | -2.63% / -3.80% (t -6.7) |
| short 16:05 -> next open, under 5M shares | | +2.30% / +4.29% (t 2.9), p5 -32% |
| long next close if after hours +10% by 16:30 | -11.2% / -19.1% | -3.2% / -15.6% |
| short next close if after hours <= -5% by 16:30 | +4.83% / +10.76% | +2.57% / +5.35% (t 2.9), p5 -40% |
| short day 2 open -> close | +3.08% / +4.06% (t 6.4) | -0.68% / +0.34% (t -1.3) |
| short 10:00 -> close if below the open | +1.04% | -1.90% (t -4.7) |
| long 10:00 -> close if above the open | -3.07% | -0.34% |
| short first VWAP loss 09:45-11:00 -> close | +4.59% / +1.16% | +3.60% / -0.78% (trimmed +1.22%): tail-driven |
| long day 2 open -> close if premarket gap >= +10% | -9.0% / -14.7% | -5.6% / -9.2% |
| short day 2 open -> close if premarket gap >= +10% | +7.0% / +12.7% | +3.6% / +7.2% (t 2.1), p5 -43% |
| long premarket-high break before 10:30 | -4.5% | -1.9% |
Every long leg loses in both halves. The day-2 intraday fade is an IS effect (2017-2021) that is gone OOS. The short
legs that survive OOS (overnight short, short after an after-hours drop, short a 10%+ day-2 gap) all need a locate on
names that are hard to borrow, with p5 of -30% to -45% in one day.

## Options and borrow (raw `low_float_runners_extra.txt`)
- Listed options on the runner day (2020+): 29% overall, 11% of under-5M-share runners, 49% of 20M+ share runners.
- Short next open -> close+5 net, optionable runners only: IS +4.2% (t 2.6), **OOS -0.5% (median +0.75%, t -0.4)**.
  The decay lives where there are no options, so a put version cannot work; put pricing not fetched for that reason.
- FINRA short-volume ratio terciles on the runner day: no ordering (OOS medians low +3.8%, mid +12.6%, high +10.9%).
- IBKR borrow today, 162 runners of the last 60 days: 84% listed with shares available, fee median 145%/yr, 57% above
  50%/yr; nano caps run several hundred percent (AUUD 861%, MB 538%, SEGG 148%). Median fee sits between the 100%
  (+19%/yr) and 300% (-1.5%/yr) book scenarios (fee vs later decay not
  testable: no borrow history).

## Verdict
Low-float runners are a reliable decay, not a momentum signal: every long entry (overnight, day 2, 20 days) loses,
and the decay pays only a short seller who can borrow at under ~200%/yr and hold through 1,000%+ squeezes without a
stop. No change to the stack.

Not tested (blocked): true float (no data), historical borrow fees and availability (IBKR file is today only),
offering/S-1/424B filings as a dilution signal before it prints, premarket entries before 09:30 on day 0.
