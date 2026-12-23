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
