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
