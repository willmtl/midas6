# New ideas 2026-12-25, SEC-fundamentals factors 59-64 (2026-12-26)

Script: `engine/experiments/ideas100b/sec_factors.py` (raw output `engine/reports/ideas100b_sec_factors.txt`; helpers `sec_lib.py`).
Method: monthly cross-section, universe = top 1000 by 60-day median dollar volume, price >= $5, market cap known (thin before
2016: 180-430 names 2009-2014). Signals from SEC XBRL frames, used 45 days after quarter end / 90 days after fiscal year end.
Long-only top (or bottom) quintile, equal weight, next-month return vs equal-weight universe; 10 bp per side. IS < 2024, OOS 2024+.
Market cap = cover-page shares x close, rows with market cap / 60-day median dollar volume >= 3000 dropped (ADR / multi-class errors).
Biases: survivorship (current SEC ticker list only), restated values in frames, ticker reuse.

| Idea | Verdict | Excess vs EW universe (all / IS / OOS, %/mo) | Ex best 10 months | Long-only CAGR / Sharpe / DD vs EW universe |
|---|---|---|---|---|
| 59 Beneish M-score > -1.78 (avoid) | REFUTED | flagged +0.11 / +0.13 / +0.04 (flagged names do not lag) | removal gain -0.058 | EW ex-flagged 13.0 / 0.83 vs 13.0 / 0.81 |
| 60 R&D-capitalised value (top quintile) | REFUTED | +0.05 / +0.12 / -0.29 | -0.25 | 13.0 / 0.67 / -35.1 vs 13.2 / 0.77 |
| 61 Quality minus junk (top quintile, top 500) | REFUTED | -0.01 / +0.08 / -0.42 | -0.22 | 12.2 / 0.85 / -24.2 vs 12.1 / 0.80 (OOS 6.9 vs 12.2) |
| 62 Asset growth (lowest quintile) | REFUTED | +0.09 (t 0.8) / +0.07 / +0.18 | -0.12 | 12.6 / 0.74 / -31.0 vs 11.7 / 0.74 |
| 63 Net-net (NCAV) stocks | REFUTED | +1.35 mean but median -0.05 (IS +1.66, OOS +0.42) | (mean is tail-driven) | 16.5 / 0.54 / -72.7 vs 10.7 / 0.65 |
| 64 Acquirer's multiple (cheapest quintile, top 500) | REFUTED | -0.13 / -0.23 / +0.32 | -0.42 | 9.4 / 0.56 / -44.0 vs 12.1 / 0.82 |

## Detail and variants (2 per idea at most)
- 62 asset growth: lowest decile variant +0.18%/mo (t 1.2; IS +0.15, OOS +0.35), ex best 10 months -0.13; 13.5% / 0.72 / -32.4%.
  The small edge is all in a few months. 2 variants.
- 64 acquirer's multiple: top-1000 variant -0.08%/mo, ex best 10 -0.37. 2 variants.
- 60 R&D-capitalised value: plain book/market control +0.02%/mo; R&D spenders only +0.05 (OOS -0.46). Capitalising R&D
  does not rescue value. 2 variants + control.
- 61 quality minus junk: profitability block only -0.02%/mo (OOS -0.38). 2 variants.
- 63 net-net: 11 names a month on average (max 52), top 3000 by dollar volume, market cap >= $50M. Mean is driven by a few
  biotech cash shells (TUSK, XBIT, AVIR, PMVP...); median month -0.05%, 72.7% drawdown, OOS +0.42%/mo t 0.4. 1 variant.
- 59 Beneish M-score: 373 names/month with full inputs, 30 flagged; flagged names +0.11%/mo vs universe (no underperformance),
  dropping them changes nothing (EW 13.0% / 0.83 vs 13.0% / 0.81). 1 variant.
- None tested inside the main strategy: no positive standalone excess. (The leads from the 12-26 list were, see `ideas100b_sec_mix.md`.)

```
universe (top 1000 by $ volume, price >= 5, market cap known): names per year-end {2009: 182, 2010: 280, 2011: 339, 2012: 345, 2013: 359, 2014: 430, 2015: 679, 2016: 852, 2017: 1000, 2018: 1000, 2019: 1000, 2020: 1000, 2021: 1000, 2022: 1000, 2023: 1000, 2024: 1000, 2025: 1000, 2026: 1000}

== 62 (12-25) asset growth, low leg (Cooper, Gulen and Schill 2008): total assets / 4 quarters ago - 1, lowest quintile
asset growth lowest quintile, top 1000  [2012-01..2026-10, 157 names, bottom 20%]
   excess vs EW universe: all +0.09%/mo med +0.18 t +0.8 hit 52% | IS<2024 +0.07%/mo med +0.16 t +0.6 hit 52% | OOS 2024+ +0.18%/mo med +0.27 t +0.9 hit 53% | ex best 10 months -0.12%/mo
   long-only CAGR/Sharpe/DD: all   12.6  0.74  -31.0 | IS   12.6  0.71  -31.0 | OOS   13.0  0.88  -16.7   (EW universe: all   11.7  0.74 | IS   11.9  0.72 | OOS   10.8  0.83)
  variant: lowest decile  [2012-01..2026-10, 78 names, bottom 10%]
   excess vs EW universe: all +0.18%/mo med +0.17 t +1.2 hit 55% | IS<2024 +0.15%/mo med +0.08 t +0.8 hit 53% | OOS 2024+ +0.35%/mo med +0.38 t +1.4 hit 62% | ex best 10 months -0.13%/mo
   long-only CAGR/Sharpe/DD: all   13.5  0.72  -32.4 | IS   13.2  0.69  -32.4 | OOS   15.1  0.95  -16.3   (EW universe: all   11.7  0.74 | IS   11.9  0.72 | OOS   10.8  0.83)

== 64 (12-25) acquirer's multiple: EV / EBIT (operating income TTM > 0), cheapest quintile, top 500, monthly
acquirer's multiple cheapest quintile, top 500  [2012-01..2026-10, 60 names, top 20%]
   excess vs EW universe: all -0.13%/mo med -0.28 t -0.7 hit 44% | IS<2024 -0.23%/mo med -0.25 t -1.2 hit 44% | OOS 2024+ +0.32%/mo med -0.29 t +0.7 hit 41% | ex best 10 months -0.42%/mo
   long-only CAGR/Sharpe/DD: all    9.4  0.56  -44.0 | IS    7.9  0.47  -44.0 | OOS   16.2  1.09  -11.7   (EW universe: all   12.1  0.82 | IS   12.0  0.79 | OOS   12.3  0.99)
  variant: top 1000  [2012-01..2026-10, 97 names, top 20%]
   excess vs EW universe: all -0.08%/mo med -0.12 t -0.4 hit 46% | IS<2024 -0.11%/mo med -0.07 t -0.6 hit 49% | OOS 2024+ +0.06%/mo med -0.34 t +0.1 hit 35% | ex best 10 months -0.37%/mo
   long-only CAGR/Sharpe/DD: all    9.6  0.55  -46.1 | IS    9.5  0.52  -46.1 | OOS   10.2  0.69  -18.3   (EW universe: all   11.7  0.77 | IS   12.1  0.76 | OOS    9.9  0.80)

== 60 (12-25) R&D-capitalised value: (book + 5-year straight-line capitalised R&D) / market cap vs plain book / market
book+capitalised R&D / market cap, top quintile  [2012-01..2026-10, 65 names, top 20%]
   excess vs EW universe: all +0.05%/mo med -0.05 t +0.3 hit 49% | IS<2024 +0.12%/mo med +0.18 t +0.6 hit 53% | OOS 2024+ -0.29%/mo med -0.41 t -0.8 hit 35% | ex best 10 months -0.25%/mo
   long-only CAGR/Sharpe/DD: all   13.0  0.67  -35.1 | IS   13.7  0.67  -35.1 | OOS    9.8  0.64  -23.9   (EW universe: all   13.2  0.77 | IS   13.0  0.74 | OOS   14.0  0.91)
  control: plain book / market, top quintile  [2012-01..2026-10, 142 names, top 20%]
   excess vs EW universe: all +0.02%/mo med +0.00 t +0.1 hit 50% | IS<2024 +0.03%/mo med +0.06 t +0.2 hit 50% | OOS 2024+ -0.06%/mo med -0.07 t -0.2 hit 50% | ex best 10 months -0.29%/mo
   long-only CAGR/Sharpe/DD: all   10.9  0.59  -48.9 | IS   11.1  0.58  -48.9 | OOS   10.3  0.71  -18.1   (EW universe: all   11.8  0.74 | IS   11.9  0.72 | OOS   11.3  0.84)
  variant: R&D spenders only (capitalised R&D > 0)  [2012-01..2026-10, 53 names, top 20%]
   excess vs EW universe: all +0.05%/mo med -0.06 t +0.3 hit 47% | IS<2024 +0.17%/mo med +0.05 t +0.8 hit 51% | OOS 2024+ -0.46%/mo med -0.53 t -1.2 hit 29% | ex best 10 months -0.24%/mo
   long-only CAGR/Sharpe/DD: all   13.4  0.68  -31.7 | IS   15.2  0.73  -30.8 | OOS    6.2  0.44  -25.7   (EW universe: all   13.5  0.78 | IS   13.8  0.78 | OOS   12.3  0.80)

== 61 (12-25) quality minus junk (Asness, Frazzini, Pedersen): profitability + growth + safety + payout, top 500
quality minus junk top quintile, top 500  [2012-01..2026-10, 87 names, top 20%]
   excess vs EW universe: all -0.01%/mo med +0.01 t -0.1 hit 51% | IS<2024 +0.08%/mo med +0.13 t +0.7 hit 53% | OOS 2024+ -0.42%/mo med -0.67 t -1.1 hit 38% | ex best 10 months -0.22%/mo
   long-only CAGR/Sharpe/DD: all   12.2  0.85  -24.2 | IS   13.4  0.90  -24.2 | OOS    6.9  0.60   -7.2   (EW universe: all   12.1  0.80 | IS   12.1  0.77 | OOS   12.2  0.95)
  variant: profitability block only  [2012-01..2026-10, 89 names, top 20%]
   excess vs EW universe: all -0.02%/mo med +0.04 t -0.2 hit 52% | IS<2024 +0.06%/mo med +0.06 t +0.5 hit 54% | OOS 2024+ -0.38%/mo med -0.40 t -1.2 hit 41% | ex best 10 months -0.24%/mo
   long-only CAGR/Sharpe/DD: all   11.9  0.81  -26.9 | IS   13.0  0.85  -26.9 | OOS    7.6  0.64   -8.2   (EW universe: all   12.0  0.79 | IS   11.9  0.76 | OOS   12.5  0.95)

== 63 (12-25) net-net: market cap < current assets - total liabilities, market cap >= $50M, price >= $1, top 3000 by $ volume
  net-net names per month: mean 11.2, max 52
net-net names (read the flagged line as the long leg)  [avoid filter; 11 of 1431 names flagged on average]
   flagged names vs EW universe: all +1.35%/mo med -0.05 t +1.4 | IS +1.66%/mo med -0.19 t +1.4 | OOS +0.42%/mo med +0.24 t +0.4 | ex worst 10 months +2.59%/mo
   universe minus flagged vs universe: all -0.01%/mo med +0.00 t -1.3 | IS -0.01%/mo med +0.00 t -1.3 | OOS -0.00%/mo med -0.00 t -0.3 | ex best 10 months -0.017%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 16.5 0.54 -72.7 | IS 18.2 0.56 | OOS 11.6 0.50
   EW ex-flagged CAGR/Sharpe/DD all 10.6 0.64 -33.8 | IS 10.7 0.63 | OOS 10.1 0.70   vs EW universe all 10.7 0.65 -33.8 | IS 10.8 0.64 | OOS 10.1 0.70
  per name (top 25 by months held):
        months    first     last  avg_next_month

== 59 (12-25) Beneish M-score > -1.78 as an avoid filter (TTM flows, instants vs 4 quarters earlier)
  M-score coverage in universe: 373 names/month
Beneish M-score > -1.78  [avoid filter; 30 of 373 names flagged on average]
   flagged names vs EW universe: all +0.11%/mo med +0.16 t +0.3 | IS +0.13%/mo med +0.12 t +0.4 | OOS +0.04%/mo med +0.40 t +0.0 | ex worst 10 months +0.69%/mo
   universe minus flagged vs universe: all -0.01%/mo med -0.01 t -0.3 | IS -0.01%/mo med -0.01 t -0.4 | OOS +0.01%/mo med -0.03 t +0.2 | ex best 10 months -0.058%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 12.3 0.57 -47.9 | IS 13.0 0.60 | OOS 9.4 0.45
   EW ex-flagged CAGR/Sharpe/DD all 13.0 0.83 -26.9 | IS 13.1 0.81 | OOS 12.3 0.94   vs EW universe all 13.0 0.81 -26.9 | IS 13.2 0.79 | OOS 12.1 0.90

```
