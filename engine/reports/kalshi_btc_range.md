# Kalshi BTC range buckets vs a lognormal vol model: backtest (2026-12-24)

Script: `experiments/kalshi_btc_range.py`. Question (follow-up to `btc_range_vs_options_iv.md`): if a lognormal
model priced off implied vol says a Kalshi BTC range bucket is cheap after fees, does buying it make money?

## Setup
- Proxy: Kalshi daily BTC range events (KXBTC, 17:00 ET close), 868 days 2024-06-07 to 2026-12-23. The year-end
  KXBTCY series has no settled history.
- Buckets only (no open-ended tails), centred within 6% of spot at the event open. 168,290 bucket-hour rows.
- Entry at 24, 12, 6, 3 or 1 h before the close, at the hourly candle's closing quote: YES at the ask, NO at 1 − bid
  (taker fill, no mid). Taker fee 0.07·P·(1−P). Settled on Kalshi's result.
- Model: N(d2(lo)) − N(d2(hi)), spot = EODHD BTC 1h close. Vol is Deribit DVOL (30-day implied) or trailing
  7-day realized from 1h bars.
- Trade when model edge after fee > 0, 2, 5 or 10 cents. In-sample (IS) = before 2026, out-of-sample (OOS) = 2026.
  PnL is in dollars per 1 contract.

## Results (median / hit / sum / PnL per dollar staked / share of days up)
| vol | edge > | IS n | IS median | IS sum | IS per $ | OOS n | OOS median | OOS sum | OOS per $ | OOS days up |
|---|---|---|---|---|---|---|---|---|---|---|
| implied (DVOL) | 0.00 | 7024 | +0.009 | −164.5 | −3.8% | 7493 | −0.011 | −203.5 | −5.7% | 34% |
| implied (DVOL) | 0.02 | 3247 | −0.021 | −124.2 | −7.3% | 3085 | −0.032 | −138.8 | −10.3% | 34% |
| implied (DVOL) | 0.05 | 1738 | −0.053 | −92.3 | −10.9% | 1468 | −0.032 | −88.0 | −13.8% | 32% |
| implied (DVOL) | 0.10 | 765 | −0.064 | −46.5 | −13.4% | 651 | −0.053 | −50.7 | −19.1% | 36% |
| realized 7d | 0.00 | 7786 | +0.019 | −193.1 | −4.0% | 9908 | −0.011 | −314.2 | −7.0% | 26% |
| realized 7d | 0.02 | 3890 | +0.056 | −140.5 | −6.5% | 4143 | −0.011 | −195.5 | −9.9% | 28% |
| realized 7d | 0.05 | 1958 | −0.011 | −106.8 | −10.1% | 1881 | −0.021 | −123.6 | −13.2% | 29% |
| realized 7d | 0.10 | 839 | −0.053 | −55.1 | −13.0% | 746 | −0.032 | −62.0 | −16.8% | 39% |

- **Negative in every config, both halves.** A bigger model edge loses *more* per dollar: the bigger the gap
  between model and market, the more likely the market knows something the model doesn't (adverse selection).
- Tails: top 1% of trades is +133 at implied vol, edge 0; without them it's −501. No hidden big-win tail.
- Sides (implied vol, edge 0): buying YES loses 32–40% per dollar (hit 4–8%); buying NO hits 85% but still
  loses 2–3% per dollar. The model is right that low-odds buckets are overpriced, but the spread plus fee
  takes more than the gap.
- Horizon (edge 0.05): 24 h is the least bad (IS −0.8%, OOS −2.2% per dollar, OOS hit 83%); 1–3 h before the
  close is worst (−9% to −17%).
- Distance: only buckets more than 2 sd from spot are positive IS (+3.4% implied, +3.2% realized), and both go
  negative OOS (−5.5%, −4.0%). Not a signal.

## Calibration (implied vol; model p bucket: mean model / market mid / actual win rate)
| model p | model | mid | won | n |
|---|---|---|---|---|
| 0–2% | 0.004 | 0.045 | 0.004 | 39,706 |
| 2–5% | 0.034 | 0.063 | 0.028 | 11,959 |
| 5–10% | 0.071 | 0.086 | 0.066 | 14,124 |
| 10–20% | 0.138 | 0.145 | 0.136 | 8,507 |
| 20–30% | 0.240 | 0.246 | 0.260 | 2,267 |
| 30–50% | 0.366 | 0.365 | 0.396 | 1,015 |

The model is well calibrated. Market mids overprice far-away buckets (4.5¢ mid for a 0.4% event), but that's
the spread floor: you can't sell at the mid. Near the money (20–50%) the market is fair and the model has no edge.
Realized 7-day vol gives the same picture.

## Verdict
Dead as a taker strategy on daily BTC buckets. The vol model is accurate, but Kalshi's spread plus fee is wider
than any mispricing it finds, and its biggest "edges" are adverse selection. The year-end 50–55k YES snapshot
(+4.3¢, `btc_range_vs_options_iv.md`) stays an untested one-off. The daily evidence says a model edge of that
size doesn't survive. Not tested: maker (resting limit) fills, which would collect the spread instead of paying it.
That needs order-book fill data Kalshi doesn't give historically.
