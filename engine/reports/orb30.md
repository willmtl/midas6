# 30-minute opening-range breakout, hold to close (video 8wJQrfn_otM, Algo Vibes)

The video tested 1,000 settings across 10 futures markets, 2020-26, with settings chosen on 2020-23 and judged on 2024-26.
- Claimed sole survivor: the 30m ORB on NQ, held to the close. 89% of its profit came from longs.
- "v2" = long only and skip Mondays; it cut the OOS drawdown in half.

Script: `engine/experiments/orb30.py`. Raw output: `engine/reports/orb30.txt`.

## Rules
- Box = 09:30-10:00 high/low, built from 5m bars.
- Entry: after 10:00, the first 5m close outside the box; enter at the next bar's open.
- Exit: stop at the other side of the box (gap-through fills at the open), else exit at the 15:55 close.
- One trade a day, 1x notional, 1 bp a side.
- Data: QQQ/SPY/IWM, 2017-2026.

## Results (mean bp per trade, t)
| | 2017-19 | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| QQQ both sides | -2.1 (-0.89) | -3.4 (-1.14) | +0.7 (+0.24) |
| QQQ long only | +0.1 | -2.3 | +1.4 (+0.36) |
| QQQ v2 (long, no Monday) | +0.7 | -0.5 | +2.2 (+0.49), PF 1.09 |
| SPY v2 | -3.9 | -4.1 | -2.2 |
| IWM v2 | -0.8 | -7.4 | +1.3 |

- The QQQ long side is positive only in 2019, 2022-23 and 2025-26; 2020 was -18 bp a trade.
- At 3 bp a side every cell is negative.
- Monday longs lose in every period on all three ETFs (QQQ -2/-9/-2 bp). The direction matches the video, but no cell reaches |t| > 1.6.
- Shorts lose, which matches the video.

## Verdict
REFUTED for ETFs. The video's NQ edge, 2 bp a trade at best on QQQ OOS, falls inside the cost. This matches our earlier 5-minute ORB result (`orb.py`): a gross edge on QQQ only, which costs eat. Not tested in the mix.
