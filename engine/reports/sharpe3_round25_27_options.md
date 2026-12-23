## Sharpe-3 rounds 25-27: option return streams (INTERIM, fetch still running, 2026-12-23 10:15 UTC)
- Data: ThetaData `option_history_greeks_eod` (EOD bid/ask) and `option_history_quote` (10:00 1m quotes). A date range with `strike_range` takes ~100 s per call; a single strike over a range 0.3 s, so the fetch takes the ATM strike from a 1-day call and then that strike over the window. Server throughput is the limit (~3 events/min even with 2 sessions). Scripts: `backend/sharpe3_straddle_fetch.py`, `sharpe3_straddle.py`, `sharpe3_0dte_fetch.py`, `sharpe3_0dte.py`.
- Scope cut to save ThetaData time: pre-earnings = top 40 names by dollar volume (EODHD earnings dates); dispersion = SPY + AAPL AMZN META MSFT NVDA TSLA AMD AVGO GOOGL JPM NFLX V (+ recent listings KDC PIXY SNDK SPCX with little history). Skipped events are 4-byte "STOP" files in `_straddle/`.
- Round 25 pre-earnings straddle (ATM, expiry = first Friday after the report; buy at the ask 10 sessions before the last close before the report, sell at the bid at that close; short = the reverse). 373 of ~1000 events:

| side | n | mean/event | median | win | p5 | p95 | S IS | S OOS |
|---|---|---|---|---|---|---|---|---|
| long | 373 | −1.6% | −12.4% | 36% | −44% | +74% | −0.43 | 0.58 |
| short | 373 | −16.3% | −0.1% | 50% | −112% | +34% | −2.20 | −2.40 |

  Long OOS 0.58 rests on the right tail (median −10% OOS, win 37%); IS negative. Short loses every year. Verdict so far: refuted.
- Round 26 dispersion (month-end, short SPY straddle vs long single-stock straddles, 1 vega each, 21 sessions): only 2024-26 fetched so far. OOS 0.46 (2024 0.53, 2025 −0.56, 2026 1.48); short SPY straddle alone 0.27; long stock straddles 0.19. No IS yet.
- Round 27 SPY 0DTE iron condor (10:00 quotes, short strikes w OTM, wings w+1%, bid/ask + $0.65/contract/leg, held to 16:00, return on max loss). 728 of ~1030 days (2024-26):

| w | S | win | mean/day | worst | S minus 10 best days | by year |
|---|---|---|---|---|---|---|
| 0.5% | 0.78 | 78% | +1.30% | −100% | 0.16 | 2024 0.85, 2025 0.87, 2026 0.60 |
| 0.75% | 0.96 | 74% | +1.10% | −100% | 0.33 | 2024 0.55, 2025 1.52, 2026 0.67 |
| 1.0% | 0.70 | 48% | +0.55% | −100% | 0.00 | 2024 0.05, 2025 1.73, 2026 −0.10 |

  Positive but carried by a few days; far from the 1.74 a zero-correlation blend needs to lift p4 (2.53) to 3. Verdict so far: refuted for Sharpe 3; full history (from 2022-11) pending.
- Bug found: `core_candle` closes are dividend-adjusted, so settling SPY options on them breaches short puts that were really OTM (first run showed 2025 Sharpe −16). Settle options on unadjusted prices (EODHD 1m `_intraday/SPY.parquet` or ThetaData `underlying_price`).
- Best result unchanged: p4 + .5 earnings yield, OOS 2.62.
- Update 2026-12-23 11:15 UTC, 0DTE fetch complete (961 trading days 2023-01..2026-12; IS = 2023, OOS = 2024+), and p4 blend (`backend/sharpe3.py` rounds 25-27 block; k fixed at .5 because these streams have no 2020-22 IS):

| stream | S IS (2023 for 0DTE) | S OOS | minus 10 best days | corr p4 | p4 + .5·z OOS |
|---|---|---|---|---|---|
| condor 0.5% | 0.26 | 0.79 | 0.18 (all) | 0.01 | 2.59 |
| condor 0.75% | 0.68 | 0.96 | 0.41 (all) | 0.06 | 2.61 |
| condor 1.0% | 0.69 | 0.70 | 0.16 (all) | 0.08 | 2.53 |
| pre-earnings long (partial) | −0.35 | 0.53 | | 0.02 | 2.59 |
| pre-earnings short (partial) | −1.81 | −2.20 | | −0.00 | 1.89 |
| dispersion (2024-26 only) | | 0.42 | | 0.08 | 2.44 |
| short SPY straddle | | 0.25 | | 0.29 | 2.22 |
| long stock straddles | | 0.17 | | −0.15 | 2.62 |

  p4 alone OOS 2.53. The best option stream adds +0.08 at most; 0DTE condor refuted for Sharpe 3 (its edge sits in a few days and its loss days hit −100% of risk).
- Final read 2026-12-23 16:25 UTC: fetch stopped at 3405 of 4140 files (600 pre-earnings events, dispersion back to 2022). The rest is ~6 h more ThetaData time and cannot change the verdict:

| stream | S IS | S OOS | corr p4 | IS-picked k: p4 OOS | p4 + .5·z OOS |
|---|---|---|---|---|---|
| pre-earnings long (n 599, median −14.9%, win 33%) | −0.45 | 0.42 | −0.01 | 0: 2.53 | 2.53 |
| pre-earnings short (n 600, mean −14.3%, p5 −113%) | −1.83 | −2.63 | 0.03 | 0: 2.53 | 1.85 |
| dispersion (2022+) | 0.19 | −0.28 | 0.05 | 1: 1.87 | |
| short SPY straddle (2022+) | 0.65 | 0.00 | | | |
| long stock straddles (2022+) | −0.57 | −0.25 | | | |

  Dispersion by year: 2022 0.33, 2023 −0.33, 2024 −1.31, 2025 −0.64, 2026 1.47. Verdict rounds 25-27: all refuted. Best result unchanged: p4 + .5 earnings yield, OOS 2.62.
