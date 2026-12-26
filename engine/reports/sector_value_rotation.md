# Sector rotation on each GICS sector's own valuation metrics (2026-12-26)

Scripts: `backend/sector_pe_bottom_scan.py` (now also writes EV/EBIT, price/free cash flow, price/operating cash flow per sector),
`backend/sector_value_rotation.py`. 11 SPDR sectors, signal month-ends 2010-04 to 2026-10 (199 months), point-in-time
fundamentals, point-in-time N-PORT rosters plus delisted names, chain-linked cap-weighted multiples, total-return ETF prices, 10bp one way.

Score per sector = mean z (log multiple vs that sector's own past) of the metrics it is usually valued on:
Communication Services EV/EBIT + P/E; Consumer Discretionary P/E + EV/EBIT; Consumer Staples P/E + EV/EBIT + P/FCF;
Energy EV/EBIT + P/OCF + P/FCF; Financials P/B + P/E; Health Care P/E + EV/EBIT; Industrials EV/EBIT + P/E + P/FCF;
Technology P/S + P/E; Materials EV/EBIT + P/B; Real Estate P/OCF; Utilities P/E + EV/EBIT.
Proxies: EV/EBIT stands in for EV/EBITDA and P/OCF for P/FFO (no depreciation field). Not available: dividend yield, NAV,
reserves, pipeline, ARR, rate base. Control: same rule on the uniform score (P/E, implied forward P/E, P/B).

## Verdict: no edge. Sector-specific metrics rank slightly better than uniform ones, but neither is significant

| Book (hold next month) | CAGR | Sharpe | Max DD | Excess/yr vs equal-weight | t | 1st / 2nd half | Excess without 5 best months |
|---|---|---|---|---|---|---|---|
| Sector-specific, cheapest 1 | 11.3% | 0.59 | -54% | +0.7% | 0.20 | +2.9 / -1.5 | -4.1% |
| Sector-specific, cheapest 2 | 13.2% | 0.81 | -33% | +1.4% | 0.68 | +3.4 / -0.6 | -0.8% |
| Sector-specific, cheapest 3 | 14.1% | 0.90 | -32% | +2.0% | 1.25 | +2.0 / +2.0 | +0.2% |
| Sector-specific, cheapest 4 | 14.5% | 0.94 | -31% | +2.3% | 1.70 | +2.0 / +2.6 | +0.9% |
| Uniform, cheapest 3 | 13.8% | 0.91 | -27% | +1.7% | 1.17 | +3.1 / +0.3 | +0.2% |
| Uniform, cheapest 4 | 13.9% | 0.94 | -26% | +1.6% | 1.28 | +1.7 / +1.6 | +0.3% |
| Sector-specific, drop dearest 2 | 13.4% | 0.96 | -23% | +1.1% | 2.20 | +2.3 / -0.1 | +0.6% |
| Equal-weight 11 | 12.2% | 0.91 | -23% | - | - | - | - |
| SPY | 13.6% | 0.96 | -24% | - | - | - | - |

- Rank IC (cheap score vs next-month sector return): sector-specific +0.027 (t 1.06), uniform +0.010 (t 0.42).
- The cheapest-4 excess is mostly a few big months: without the 5 best it drops from +2.3% to +0.9%/yr. Drawdown is worse
  than equal weight (-31% vs -23%), and Sharpe never beats SPY.
- Dropping the 2 dearest sectors is the only t > 2 row, but it is +1.1%/yr, all in the first half (second half -0.1%), one of 12 rows tested: noise.
- Agrees with the 2026-12-12 scan result (GICS sectors ~0 on the uniform score).

## Today (2026-12-31 partial month), cheapest vs own history
Energy -0.48, Utilities -0.42, Communication Services -0.12, Health Care -0.06, Industrials -0.05; dearest Materials and
Consumer Staples +1.24, Technology +0.73, Consumer Discretionary +0.63. Info only.

Not tested: dividend yield (DividendHistory, not loaded), true EBITDA/FFO, 3-12 month holds, mix with the main strategy.
