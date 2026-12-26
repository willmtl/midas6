# New ideas 2026-12-26, SEC-fundamentals ideas 56, 57, 59, 60, 62, 63, 64, 65 (2026-12-26)

Script: `engine/experiments/ideas100b/sec_factors.py` (raw output `ideas100b_sec_factors.txt`). Same method as
`ideas100_sec_factors.md`: top-1000 dollar-volume universe, price >= $5, XBRL frames lagged 45 days (quarters) / 90 days
(fiscal years), long-only equal-weight leg vs equal-weight universe, next month, 10 bp per side; IS < 2024, OOS 2024+.
Biases: survivorship (current SEC ticker list), restated frame values, thin universe before 2016.
Inside the main strategy (unlevered idle-capital-to-stack mix): see `ideas100b_sec_mix.md` - every lead got 0 weight.

| Idea | Verdict | Excess vs EW universe (all / IS / OOS, %/mo) | Robustness | Long-only CAGR / Sharpe / DD vs EW universe |
|---|---|---|---|---|
| 56 Operating leverage (top quintile, gated by rising aggregate revenue growth) | REFUTED | plain -0.02 / -0.04 / +0.03; gated +0.07 / +0.13 / -0.07 | ex best 10 months -0.17 / -0.19 | 11.4 / 0.69 / -35.2 vs 12.1 / 0.79 |
| 57 Effective tax rate drop (avoid) | REFUTED | flagged +0.03 / -0.01 / +0.18 (flagged names do not lag) | removal gain -0.02 | EW ex-flagged 11.1 / 0.74 vs 11.3 / 0.74 |
| 59 Interest coverage < 3 in rising-10-year months (avoid) | REFUTED | flagged +0.13 / +0.23 / -0.31 | removal gain -0.07 (OOS +0.19), ex best 10 -0.29 | EW ex-flagged 10.6 / 0.71 vs 11.2 / 0.70 |
| 60 Days-sales-outstanding jump (avoid) | REFUTED as avoid; long leg NEAR-MISS | flagged names OUTPERFORM: +0.38 (t 2.4) / +0.31 / +0.69 | dropping them costs -0.06 (t -2.0); as a long portfolio ex best 10 days 5.4% vs EW 0.9% | flagged 17.7 / 0.92 / -26.4 vs 13.1 / 0.81 |
| 62 Gross-margin stability | REFUTED | -0.00 / +0.05 / -0.24 | ex best 10 months -0.21 | 13.6 / 0.86 / -26.4 vs 13.3 / 0.79 (OOS 8.2 vs 10.9) |
| 63 R&D jump (long) | NEAR-MISS | +0.42 (t 2.7) / +0.32 (t 1.9) / +0.83 (t 2.2) | half of it is a Nasdaq-vs-equal-weight tilt: beta 0.52, alpha +0.32%/mo t 1.1; ex best 10 days 3.2% vs EW 0.9% | 18.2 / 0.87 / -43.1 vs 13.2 / 0.77 |
| 64 Net operating assets (low leg) | NEAR-MISS (weak) | +0.17 (t 1.6) / +0.17 / +0.16 | ex best 10 months +0.03; alpha after tilt +0.22 t 1.7 | 14.0 / 0.80 / -30.7 vs 11.9 / 0.75 |
| 65 Cash-based operating profitability | REFUTED | +0.01 / +0.02 / -0.06 | ex best 10 months -0.18 | 12.2 / 0.78 / -31.0 vs 12.0 / 0.75 |

Variants: 56 two (plain, gated); 57 one; 59 two (rising-10-year gate, all months control: flagged +0.18, also outperform);
60 one (then read reversed as the long leg); 62 one; 63 one; 64 one; 65 one plus operating-income/assets control (-0.02).

Leads (63 R&D jump, 64 low net operating assets, 60 receivables-jump long leg) are standalone stock-picking tilts with t 1.6-2.7
and 30-48% drawdowns; none survives as an addition to the main strategy (0 weight in the refit), and R&D jump is half
explained by large-growth beta. Not worth live work.

```
== 56 (12-26) operating leverage: %chg EBIT / %chg revenue over 8 quarters (EBIT > 0 both ends, revenue up > 5%), top quintile only while aggregate revenue growth is rising
  aggregate revenue growth rising on 50% of months
operating leverage top quintile, every month  [2012-03..2026-10, 64 names, top 20%]
   excess vs EW universe: all -0.02%/mo med -0.01 t -0.3 hit 49% | IS<2024 -0.04%/mo med -0.01 t -0.4 hit 49% | OOS 2024+ +0.03%/mo med +0.02 t +0.1 hit 50% | ex best 10 months -0.17%/mo
   long-only CAGR/Sharpe/DD: all   11.4  0.69  -35.2 | IS   11.7  0.68  -35.2 | OOS   10.4  0.75  -13.7   (EW universe: all   12.1  0.79 | IS   12.6  0.78 | OOS   10.2  0.84)
  gated: top quintile only in months with aggregate revenue growth rising  [2012-04..2026-10, 64 names, top 20%]
   excess vs EW universe: all +0.07%/mo med +0.13 t +0.5 hit 53% | IS<2024 +0.13%/mo med +0.20 t +0.8 hit 56% | OOS 2024+ -0.07%/mo med -0.21 t -0.3 hit 47% | ex best 10 months -0.19%/mo
   long-only CAGR/Sharpe/DD: all    8.2  0.58  -22.6 | IS    7.3  0.51  -22.6 | OOS    9.8  0.73  -13.7   (EW universe: all    7.6  0.60 | IS    6.0  0.47 | OOS   10.9  0.91)

== 57 (12-26) effective tax rate drop: single-quarter tax / pretax (net income + tax) down 5+ points vs the prior 4-quarter mean
effective tax rate down >= 5 points  [avoid filter; 108 of 522 names flagged on average]
   flagged names vs EW universe: all +0.03%/mo med +0.06 t +0.4 | IS -0.01%/mo med +0.03 t -0.1 | OOS +0.18%/mo med +0.12 t +0.8 | ex worst 10 months +0.16%/mo
   universe minus flagged vs universe: all -0.02%/mo med -0.02 t -0.8 | IS -0.01%/mo med -0.01 t -0.6 | OOS -0.02%/mo med -0.03 t -0.6 | ex best 10 months -0.044%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 11.5 0.72 -32.2 | IS 11.1 0.68 | OOS 13.1 0.99
   EW ex-flagged CAGR/Sharpe/DD all 11.1 0.74 -30.9 | IS 11.3 0.72 | OOS 10.5 0.84   vs EW universe all 11.3 0.74 -31.1 | IS 11.4 0.72 | OOS 10.8 0.86

== 59 (12-26) interest coverage: EBIT / interest expense < 3 as an avoid filter while the 10-year yield is up over 6 months
  10-year up over 6 months on 52% of months
coverage < 3, rising-10-year months only  [avoid filter; 129 of 383 names flagged on average]
   flagged names vs EW universe: all +0.13%/mo med -0.07 t +0.6 | IS +0.23%/mo med -0.01 t +1.0 | OOS -0.31%/mo med -0.41 t -1.2 | ex worst 10 months +0.51%/mo
   universe minus flagged vs universe: all -0.07%/mo med +0.03 t -0.6 | IS -0.13%/mo med -0.00 t -0.9 | OOS +0.19%/mo med +0.23 t +1.2 | ex best 10 months -0.287%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 12.2 0.66 -38.9 | IS 13.4 0.68 | OOS 7.1 0.58
   EW ex-flagged CAGR/Sharpe/DD all 10.6 0.71 -26.3 | IS 9.8 0.64 | OOS 13.9 1.14   vs EW universe all 11.2 0.70 -27.9 | IS 11.2 0.67 | OOS 11.3 0.93
  control: coverage < 3, all months  [avoid filter; 124 of 378 names flagged on average]
   flagged names vs EW universe: all +0.18%/mo med +0.04 t +1.4 | IS +0.18%/mo med +0.01 t +1.2 | OOS +0.20%/mo med +0.33 t +0.9 | ex worst 10 months +0.39%/mo
   universe minus flagged vs universe: all -0.08%/mo med -0.02 t -1.2 | IS -0.08%/mo med -0.01 t -1.0 | OOS -0.09%/mo med -0.20 t -0.7 | ex best 10 months -0.203%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 13.9 0.76 -33.4 | IS 14.1 0.74 | OOS 13.3 0.91
   EW ex-flagged CAGR/Sharpe/DD all 11.2 0.75 -28.8 | IS 11.5 0.74 | OOS 9.8 0.79   vs EW universe all 12.1 0.76 -29.4 | IS 12.4 0.75 | OOS 10.8 0.84

== 60 (12-26) days-sales-outstanding jump: receivables growth minus revenue growth (year over year) > 20 points, avoid
receivables growth - revenue growth > 20 points  [avoid filter; 63 of 428 names flagged on average]
   flagged names vs EW universe: all +0.38%/mo med +0.21 t +2.4 | IS +0.31%/mo med +0.11 t +2.0 | OOS +0.69%/mo med +0.71 t +1.2 | ex worst 10 months +0.62%/mo
   universe minus flagged vs universe: all -0.06%/mo med -0.04 t -2.0 | IS -0.05%/mo med -0.01 t -1.8 | OOS -0.09%/mo med -0.09 t -1.0 | ex best 10 months -0.107%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 17.7 0.92 -26.4 | IS 17.0 0.88 | OOS 20.7 1.03
   EW ex-flagged CAGR/Sharpe/DD all 12.3 0.78 -27.6 | IS 12.6 0.77 | OOS 11.3 0.88   vs EW universe all 13.1 0.81 -27.3 | IS 13.2 0.80 | OOS 12.4 0.93

== 62 (12-26) gross-margin stability: lowest standard deviation of quarterly gross margin over 12 quarters (8+ present)
gross-margin stability: lowest 12-quarter std quintile  [2012-01..2026-10, 61 names, top 20%]
   excess vs EW universe: all -0.00%/mo med -0.08 t -0.0 hit 47% | IS<2024 +0.05%/mo med -0.07 t +0.4 hit 47% | OOS 2024+ -0.24%/mo med -0.35 t -0.5 hit 47% | ex best 10 months -0.21%/mo
   long-only CAGR/Sharpe/DD: all   13.6  0.86  -26.4 | IS   14.9  0.90  -26.4 | OOS    8.2  0.67  -10.7   (EW universe: all   13.3  0.79 | IS   13.9  0.80 | OOS   10.9  0.73)

== 63 (12-26) R&D jump (Eberhart, Maxwell, Siddique 2004): TTM R&D up > 5% year over year and R&D / assets > 5%; long the flagged names
R&D jump names, as a long leg (flagged line)  [avoid filter; 95 of 281 names flagged on average]
   flagged names vs EW universe: all +0.42%/mo med +0.34 t +2.7 | IS +0.32%/mo med +0.27 t +1.9 | OOS +0.83%/mo med +0.62 t +2.2 | ex worst 10 months +0.66%/mo
   universe minus flagged vs universe: all -0.17%/mo med -0.16 t -2.1 | IS -0.13%/mo med -0.14 t -1.4 | OOS -0.34%/mo med -0.31 t -1.8 | ex best 10 months -0.302%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 18.2 0.87 -43.1 | IS 17.1 0.82 | OOS 22.7 1.12
   EW ex-flagged CAGR/Sharpe/DD all 11.2 0.70 -27.8 | IS 12.1 0.73 | OOS 7.6 0.56   vs EW universe all 13.2 0.77 -33.8 | IS 13.5 0.77 | OOS 11.9 0.79

== 64 (12-26) net operating assets (Hirshleifer et al. 2004): ((assets - cash) - (assets - debt - equity)) / lagged assets; low leg
net operating assets lowest quintile  [2012-01..2026-10, 147 names, bottom 20%]
   excess vs EW universe: all +0.17%/mo med +0.38 t +1.6 hit 58% | IS<2024 +0.17%/mo med +0.32 t +1.5 hit 58% | OOS 2024+ +0.16%/mo med +0.47 t +0.6 hit 62% | ex best 10 months +0.03%/mo
   long-only CAGR/Sharpe/DD: all   14.0  0.80  -30.7 | IS   14.2  0.79  -30.7 | OOS   12.9  0.89  -13.5   (EW universe: all   11.9  0.75 | IS   12.1  0.73 | OOS   11.0  0.83)

== 65 (12-26) cash-based operating profitability (Ball et al. 2016 proxy): (operating income + R&D - change in receivables - change in inventory) / assets; top quintile
cash-based operating profitability top quintile  [2012-01..2026-10, 126 names, top 20%]
   excess vs EW universe: all +0.01%/mo med -0.03 t +0.1 hit 47% | IS<2024 +0.02%/mo med -0.00 t +0.2 hit 49% | OOS 2024+ -0.06%/mo med -0.22 t -0.2 hit 38% | ex best 10 months -0.18%/mo
   long-only CAGR/Sharpe/DD: all   12.2  0.78  -31.0 | IS   12.7  0.78  -31.0 | OOS   10.0  0.78  -10.6   (EW universe: all   12.0  0.75 | IS   12.3  0.74 | OOS   10.7  0.80)
  control: operating income / assets top quintile  [2012-01..2026-10, 126 names, top 20%]
   excess vs EW universe: all -0.02%/mo med +0.05 t -0.2 hit 51% | IS<2024 -0.02%/mo med +0.17 t -0.1 hit 53% | OOS 2024+ -0.05%/mo med -0.16 t -0.3 hit 38% | ex best 10 months -0.21%/mo
   long-only CAGR/Sharpe/DD: all   11.8  0.76  -29.1 | IS   12.2  0.76  -29.1 | OOS   10.1  0.79  -11.7   (EW universe: all   12.0  0.75 | IS   12.3  0.74 | OOS   10.7  0.80)
```
