# Break and retest of previous day / week / month high-low (video lYaJCZodLjE)

Source: YouTube lYaJCZodLjE. The video ran the test on NQ futures, 2008-2026, with costs. Its claims:
- Daily level: PF < 1, worse than a fake line.
- Weekly level: positive at every exit and beats the controls in 25 of 25 shuffles.
- Monthly level: best at 3R.

Script: `engine/experiments/bnr.py`. Raw output: `engine/reports/bnr.txt`.

## Rules (as the video states them)
- Data: QQQ/SPY/IWM, 5m candles resampled from 1m RTH bars, 2020-2026. ATR = 14 candles.
- Break: a 5m close beyond the level. A wick does not count.
- Retest:
  - within 60 candles of the break, price comes within 0.1 ATR of the level (or through it), and a candle closes back on the break side;
  - a close back through the level first cancels the setup.
- Entry and exits:
  - entry at that close; stop = level -/+ 1 ATR;
  - target 1R/2R/3R; otherwise exit at the end of the period (day / week / month);
  - 1 bp a side.
- Control: a "fake line", meaning the level's distance from the open borrowed from another period of the same year, 20 shuffles. "beats" = the share of shuffles the real level's R beats.

## Results (R per trade, t-stat, real-vs-fake)
| tk | level | 3R all | 20-23 | 24+ | beats fake |
|---|---|---|---|---|---|
| QQQ | day | -0.112 (t -2.4) | -0.116 | -0.105 | 10% |
| QQQ | week | +0.084 (t 0.7) | +0.015 | +0.179 | 75% |
| QQQ | month | +0.156 (t 0.7) | -0.138 | +0.592 | 55% |
| SPY | day | -0.156 (t -3.3) | -0.165 | -0.142 | 15% |
| SPY | week | -0.123 (t -1.0) | -0.148 | -0.085 | 30% |
| SPY | month | +0.504 (t 1.9) | +0.074 | +1.099 | 100% |
| IWM | day | -0.124 (t -2.6) | -0.115 | -0.136 | 25% |
| IWM | week | -0.198 (t -1.8) | +0.027 | -0.496 | 15% |
| IWM | month | -0.423 (t -2.0) | -0.555 | -0.209 | 10% |

At 1R and 2R the daily level is also negative on every ticker, with t from -1.7 to -4.5.

## Findings
- **Daily level replicates as a loser**: negative on all 3 tickers, in both periods and at every exit. The QQQ 1R real level never beats the fake line (0/20). This confirms the video.
- **Weekly level does NOT generalize**:
  - QQQ (the NQ proxy) is mildly positive at 2R/3R but t < 1 and beats the fake line only 75%. 2020-23 is flat; all the gain is in 24+.
  - Shorts: QQQ about 0, SPY and IWM negative.
  - SPY and IWM weekly are negative.
- **Monthly level**:
  - SPY 3R is the only strong cell: +0.50R, t 1.9, beats fake 20/20. But n = 62, and 2020-23 gives only +0.07R; 24+ gives +1.10R on 26 trades.
  - QQQ monthly barely beats its fake line (55%). IWM monthly is clearly negative.
- Tails: SPY monthly by year is +1.23/-0.47/-0.28/+0.44/+1.40/+0.87/+1.23. The edge rests on about 10 trades a year, and 2021-22 lost.
- Multiple testing: 27 cells (3 tickers x 3 levels x 3 exits). One cell at t 1.9 is about what chance produces.

## Verdict
REFUTED as a tradable edge on ETFs, 2020-26.
- The daily loss replicates.
- The weekly/monthly edge the video found on NQ 2008-26 does not carry over consistently: it is positive on QQQ but not significant, and on SPY only at the monthly level, with small n concentrated in 24+.
- Not mix-tested: about 10 trades a year at t < 2.
- Worth watching only: SPY previous-month level with a 3R target. Recheck once 2027 adds about 10 trades.
