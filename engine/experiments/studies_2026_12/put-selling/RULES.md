# Cash-secured SPY put selling: rules fixed before the first run (2026-12-28)

- Data: SPY end-of-day chains with bid/ask, Jan 2012 to 12 Dec 2025 (third-party mirror, see options-data/download.sh). Prior-day VIX, 3-month T-bill rate, SqueezeMetrics GEX if reachable.
- Choose on 2012-2019. Judge on 2020 to 12 Dec 2025, which is run once for the chosen variants.
- Account: no margin. Fractional contracts = account value / strike, one put at a time. Cash earns the T-bill rate. Puts sold at the close at the BID, marked daily at mid, settled at intrinsic on the expiry close.
- Costs: $0.65 per contract each way; early exits pay the ASK; in-the-money expiry pays another $0.65 plus $0.02/share. Moving in or out of SPY costs 0.01%.
- Quotes dropped if bid is 0 or spread exceeds the larger of $0.10 and 25% of mid.
- Grid (180): expiry 1, about 5 (3-7), about 21 (15-27) trading days; delta 10, 16, 30, 50 (within 40%, 50 within 20%);
  exit at expiry, or take profit at 50% of premium (5 and 21 day only);
  sell always, or only if: VIX>20; SPY above its 200-day average; GEX percentile above 1/3; put IV above 20-day realised volatility;
  when not selling, hold T-bills or hold SPY.
- Signals use the previous day's close, except put IV, which is the quote being sold.
- Picks: highest 2012-2019 Sharpe, highest 2012-2019 CAGR, and the plain 1-day 16-delta version closest to the post. Minimum 100 trades in 2012-2019.
- Success on 2020-2025: Sharpe AND CAGR both above SPY with dividends, after costs. Bootstrap the Sharpe difference.
- Known contamination: other studies already looked at VIX and GEX filters over all years, so those filters are not fully held back.
- Not modelled: early assignment, taxes, intraday stops (one quote per day), so the post's 150% stop is not tested.

## Log after the rules were fixed
- First 2012-2019 run had a bug: daily quotes for open 5- and 21-day puts were not found. Fixed and rerun before any 2020-2025 result was viewed.
- checks.py (worse fills, blends with SPY, crash size) was written after seeing the held-back results, so it is descriptive.
