# Iron condor GEX-filter test: rules fixed before the first run (2026-12-28)

- Data: SPY end-of-day chains with bid/ask, 2012 to Dec 2025 (GitHub anahatsingh-ui/options-dataset-hist, MIT mirror of P. Dubach's set).
  SqueezeMetrics daily S&P 500 GEX. VIX closes.
- Trade: at each close, sell the SPY condor expiring the NEXT trading day, if listed. One per day, held to expiry.
- Shorts: put and call nearest 16 delta (allowed 8 to 25). Longs: strike nearest 1% of spot further out.
- Costs: sell at the bid, buy at the ask, $0.65 per contract per leg. Legs in the money at expiry pay another $0.65 and $0.02/share.
- Settlement: intrinsic value at SPY's close. Result unit: profit / maximum risk.
- Signal: GEX / price^2, percentile within the trailing 252 days, from the day BEFORE the trade (no look-ahead).
- Primary comparison: skip when the percentile is below 1/3, versus trading every day.
- Success: kept days beat skipped days (circular-shift p < 0.05), AND the filtered strategy is profitable after costs,
  AND it beats a filter that skips an equal share of days on high VIX percentile.
- Sensitivities (reported, not used to choose): same-day signal; cutoffs 20% and 50%; negative GEX; 10 and 25 delta; mid prices; periods.
- Limitation: this is a one-day condor held overnight, not the post's same-day SPX trade, which needs intraday prices.
