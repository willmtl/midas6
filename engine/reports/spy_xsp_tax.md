# List 11 #7: SPY vs XSP after-tax break-even

Script: `engine/experiments/spy_xsp_tax.py`. Outputs:
- 16:15 EOD quotes, 2020-26: `spy_xsp_tax.txt` and `_rows.csv`.
- 15:50 quotes: run `... spy_xsp_tax 1550`, giving `spy_xsp_tax_1550.txt` and `_rows.csv` (see the 15:50 section).

## Test
- The same trade in both: every Friday, sell one put about 3% OTM on the 7-day expiry, at the bid, and hold to expiry.
- SPY is physically settled (assignment counted at intrinsic on the expiry close). XSP is cash-settled, PM, on FRED SP500/10.
- Cost $0.65 per contract each. P&L is measured as % of strike notional.
- Tax:
  - SPY is taxed at the short-term rate.
  - XSP is Section 1256: 60% long-term + 40% short-term.
  - Gains and losses are netted within each year.

## Result at 16:15 quotes (322 Fridays, 2020-01..2026-12)
- **Execution**
  - Half-spread, median (p90): SPY 0.13bp (0.44), XSP 1.31bp (23.2).
  - Bid/mid ratio: SPY 0.989, XSP 0.894.
  - Example of a wide XSP 16:15 quote: 2022-12-16, bid 0.89 / ask 3.75.
- **Pre-tax P&L, % of notional (SPY / XSP)**

  | year | SPY | XSP |
  |---|---|---|
  | 2020 | -3.44 | -8.35 |
  | 2021 | +7.68 | -2.52 |
  | 2022 | +5.40 | +0.41 |
  | 2023 | +4.52 | +1.33 |
  | 2024 | +2.45 | +1.88 |
  | 2025 | +2.57 | +2.24 |
  | 2026 | +2.42 | +1.60 |
  | **total** | **+21.61** | **-3.39** |
- **XSP minus SPY**
  - IS 2020-23: -23.28.
  - OOS 2024+: -1.72.
  - Median week: -1.24bp. The top 5% of weeks carry -14.65; the rest -10.34. The shortfall is broad, not driven by a few weeks.
- **After tax, OOS 2024+, bid fills**
  - At 32%/15%: XSP 4.48 vs SPY 5.06. XSP breaks even only at a 11.6% rate, vs a 21.8% blended 1256 rate.
  - At 24%/15%, 37%/20% and 40.8%/23.8%, the break-even XSP rate is 1.2%, 18.1% and 23.1%. SPY still wins at every bracket.
- **Mid fills (upper bound for a patient limit order)**
  - XSP wins after tax, e.g. at 37%/20%: XSP 6.05 vs SPY 4.83. The break-even XSP rate is 41.6%.

## Verdict
**SPY wins at the 16:15 quotes.** XSP's wider spread costs more than the 1256 tax saving (about 10-12 points of rate) whenever orders fill at the bid.
- XSP is better only if it fills near mid, i.e. with patient limit orders. That needs a paper trade to measure real XSP fills.
- Caveat: 16:15 XSP quotes are thin after the cash close, so this is biased against XSP. See the 15:50 section.

## 15:50 quotes (`spy_xsp_tax_1550.txt`): 288 Fridays, 2021-01..2026-12
- **Data**
  - SPY from `chain_1550`.
  - XSP from ThetaData `chain_5m` at 15:50, one fetch per Friday, serial, THREADS=1.
  - 10 Fridays had no XSP data (holiday-week expiries and one corrupt FIT reply) and were skipped.
- **Execution**
  - Half-spread median (p90): SPY 0.15bp (0.62), XSP 0.47bp (2.00).
  - Bid/mid ratio: SPY 0.985, XSP 0.955.
  - XSP is far tighter at 15:50 than at 16:15.
- **Pre-tax P&L, % of notional (SPY / XSP)**

  | year | SPY | XSP |
  |---|---|---|
  | 2021 | +8.24 | +6.77 |
  | 2022 | +6.35 | +3.60 |
  | 2023 | +4.87 | +3.11 |
  | 2024 | +2.75 | +2.59 |
  | 2025 | +2.43 | +1.64 |
  | 2026 | +2.33 | +1.72 |
  | **total** | **+26.97** | **+19.43** |
- **XSP minus SPY**
  - IS: -5.97. OOS: -1.57.
  - Median week: -0.56bp. The top 5% of weeks carry -4.62; the rest -2.92. The shortfall is broad.
- **After tax, bid fills**
  - Full period: SPY wins at every bracket. At 37%/20%: SPY 16.99 vs XSP 14.22. XSP would need a 12.5% rate, vs a 26.8% blended 1256 rate.
  - OOS 2024+, at 37%/20%: XSP 4.35 vs SPY 4.73. Break-even XSP rate 20.4%, vs 26.8% blended. Still SPY.
- **After tax, mid fills**
  - XSP wins from the 24% bracket up for the full period, e.g. at 24%/15%: 22.10 vs 21.24.
  - XSP wins from the 32% bracket up OOS, e.g. at 32%/15%: 5.71 vs 5.40; at 40.8%/23.8%: 5.06 vs 4.70.

## Verdict (15:50)
**Fills decide it, not tax.**
- At the bid, XSP's wider spread (and lower bid/mid) costs about 2-3 points of after-tax P&L more than the 1256 saving returns. SPY wins at every bracket, IS and OOS.
- If XSP limit orders fill near mid, XSP wins after tax for anyone at the 32% bracket or above (2024+).
- Next step: paper-trade XSP limit orders near mid to measure the real fill rate and price.
