# New ideas 2026-12-26, SEC-fundamentals ideas 53, 54, 55, 58, 61, 66 (extra XBRL frames) (2026-12-26)

Script: `engine/experiments/ideas100b/sec_fetched.py` (raw output `ideas100b_sec_fetched.txt`); extra frames fetched by
`sec_fetch_extra.py` into `engine/.cache/sec_xbrl/frames/` (deferred revenue, contract liabilities, RPO, share-based
compensation, D&A, goodwill impairment, diluted/basic weighted shares...). Method as `ideas100_sec_factors.md`.

| Idea | Verdict | Excess vs EW universe (all / IS / OOS, %/mo) | Robustness | Long-only CAGR / Sharpe / DD vs EW universe |
|---|---|---|---|---|
| 53 Billings growth minus revenue growth (top quintile) | REFUTED | +0.14 (t 0.6) / +0.06 / +0.38 | ex best 10 months -0.30 | 14.9 / 0.69 / -42.9 vs 14.1 / 0.76 |
| 54 Remaining performance obligation acceleration | REFUTED | +0.10 / +0.04 / +0.20 (2019-08+) | ex best 10 months -0.44 | 13.4 / 0.67 / -28.1 vs 12.6 / 0.71 |
| 55 Stock-compensation-adjusted free-cash-flow yield | REFUTED | -0.02 / +0.01 / -0.15 | ex best 10 months -0.33 | 11.1 / 0.65 / -34.6 vs 11.8 / 0.76 |
| 58 Goodwill impairment kitchen sink (event) | REFUTED | n 109, mean +4.21% median -0.22% (t 1.0); IS n 88 +5.30% med -0.37%; OOS n 21 -0.37% | drop 10 best events: -3.48% | 2020 rebound carries it (n 19, +29.8%) |
| 61 Capex-to-depreciation harvest (long) | REFUTED | -0.03 (median -0.43) / -0.18 / +0.61 | removal gain +0.01 | 10.8 / 0.56 / -41.4 vs 12.5 / 0.76 |
| 66 Diluted-vs-basic share gap (avoid) | REFUTED as avoid; largest-gap long leg NEAR-MISS | gap > 3% flagged names OUTPERFORM +0.28 (t 1.8); largest-gap quintile +0.26 (t 2.6) / +0.27 (t 2.7) / +0.21 (t 0.7) | long leg ex best 10 months +0.10; alpha after Nasdaq tilt +0.24 t 1.8; ex best 10 days 3.9% vs EW 0.9% | long leg 16.0 / 0.91 / -30.8 vs 12.6 / 0.78 |

Variants: 53 two (billings growth level: -0.10); 54 two (RPO growth level: +0.21, IS -0.02, ex best 10 -0.54); 55 two (plain FCF
yield control +0.03); 58 one; 61 two (lowest capex/D&A quintile -0.15); 66 two (avoid, reversed as largest-gap quintile long).
The diluted-vs-basic long leg is the cleanest of the batch (62% hit months, positive without its best 10 months), but OOS t 0.7
and it gets 0 weight inside the main strategy (`ideas100b_sec_mix.md`).

```

== 53 billings growth minus revenue growth: billings = TTM revenue + (deferred revenue now - 4 quarters ago); deferred revenue = ContractWithCustomerLiabilityCurrent, else DeferredRevenueCurrent; names with deferred revenue >= 5% of revenue
  coverage in universe: 113 names/month
billings growth - revenue growth, top quintile (deferred-revenue names)  [2015-03..2026-10, 27 names, top 20%]
   excess vs EW universe: all +0.14%/mo med +0.15 t +0.6 hit 54% | IS<2024 +0.06%/mo med +0.04 t +0.2 hit 50% | OOS 2024+ +0.38%/mo med +0.49 t +0.8 hit 65% | ex best 10 months -0.30%/mo
   long-only CAGR/Sharpe/DD: all   14.9  0.69  -42.9 | IS   15.1  0.68  -42.9 | OOS   14.3  0.74  -19.7   (EW universe: all   14.1  0.76 | IS   15.4  0.78 | OOS   10.2  0.69)
  variant: billings growth itself, top quintile  [2015-03..2026-10, 27 names, top 20%]
   excess vs EW universe: all -0.10%/mo med -0.18 t -0.3 hit 46% | IS<2024 -0.12%/mo med -0.30 t -0.4 hit 46% | OOS 2024+ -0.01%/mo med -0.14 t -0.0 hit 44% | ex best 10 months -0.65%/mo
   long-only CAGR/Sharpe/DD: all   10.5  0.49  -47.6 | IS   11.4  0.51  -47.6 | OOS    7.8  0.41  -28.2   (EW universe: all   14.1  0.76 | IS   15.4  0.78 | OOS   10.2  0.69)

== 54 remaining performance obligation acceleration: year-over-year RPO growth now minus one quarter earlier, top quintile
  coverage in universe: 158 names/month (2018+)
RPO growth acceleration top quintile  [2019-08..2026-10, 38 names, top 20%]
   excess vs EW universe: all +0.10%/mo med +0.02 t +0.5 hit 51% | IS<2024 +0.04%/mo med +0.04 t +0.2 hit 55% | OOS 2024+ +0.20%/mo med -0.13 t +0.4 hit 44% | ex best 10 months -0.44%/mo
   long-only CAGR/Sharpe/DD: all   13.4  0.67  -28.1 | IS   13.1  0.63  -28.1 | OOS   13.7  0.74  -17.8   (EW universe: all   12.6  0.71 | IS   13.0  0.66 | OOS   12.1  0.87)
  variant: RPO growth level top quintile  [2019-08..2026-10, 38 names, top 20%]
   excess vs EW universe: all +0.21%/mo med +0.17 t +0.6 hit 52% | IS<2024 -0.02%/mo med +0.17 t -0.1 hit 53% | OOS 2024+ +0.55%/mo med +0.07 t +0.8 hit 50% | ex best 10 months -0.54%/mo
   long-only CAGR/Sharpe/DD: all   14.0  0.64  -33.8 | IS   11.7  0.55  -33.8 | OOS   17.6  0.78  -16.8   (EW universe: all   12.6  0.71 | IS   13.0  0.66 | OOS   12.1  0.87)

== 55 stock-compensation-adjusted free-cash-flow yield: (operating cash flow - capex - stock comp) TTM / market cap, top quintile
(FCF - stock comp) / market cap top quintile  [2012-01..2026-10, 101 names, top 20%]
   excess vs EW universe: all -0.02%/mo med -0.00 t -0.1 hit 50% | IS<2024 +0.01%/mo med +0.07 t +0.1 hit 51% | OOS 2024+ -0.15%/mo med -0.49 t -0.4 hit 44% | ex best 10 months -0.33%/mo
   long-only CAGR/Sharpe/DD: all   11.1  0.65  -34.6 | IS   11.8  0.66  -34.6 | OOS    8.0  0.62  -16.1   (EW universe: all   11.8  0.76 | IS   12.2  0.76 | OOS   10.1  0.77)
  control: plain FCF / market cap top quintile  [2012-01..2026-10, 101 names, top 20%]
   excess vs EW universe: all +0.03%/mo med -0.12 t +0.2 hit 48% | IS<2024 +0.07%/mo med -0.06 t +0.4 hit 49% | OOS 2024+ -0.17%/mo med -0.44 t -0.4 hit 44% | ex best 10 months -0.29%/mo
   long-only CAGR/Sharpe/DD: all   11.6  0.66  -34.5 | IS   12.5  0.68  -34.5 | OOS    7.8  0.59  -17.2   (EW universe: all   11.8  0.76 | IS   12.2  0.76 | OOS   10.1  0.77)

== 61 capex-to-depreciation harvest: TTM capex / D&A < 1.0 now after a peak > 1.5 in the prior 4-12 quarters; long flagged names
capex harvest names, as a long leg (flagged line)  [avoid filter; 26 of 329 names flagged on average]
   flagged names vs EW universe: all -0.03%/mo med -0.43 t -0.1 | IS -0.18%/mo med -0.58 t -0.7 | OOS +0.61%/mo med +1.36 t +0.9 | ex worst 10 months +0.37%/mo
   universe minus flagged vs universe: all +0.01%/mo med +0.03 t +0.4 | IS +0.02%/mo med +0.04 t +1.0 | OOS -0.03%/mo med -0.12 t -0.5 | ex best 10 months -0.025%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 10.8 0.56 -41.4 | IS 9.6 0.51 | OOS 16.2 0.76
   EW ex-flagged CAGR/Sharpe/DD all 12.6 0.77 -28.7 | IS 13.4 0.79 | OOS 9.4 0.71   vs EW universe all 12.5 0.76 -29.3 | IS 13.1 0.77 | OOS 9.8 0.71
  variant: lowest capex/D&A quintile (no cycle condition)  [2012-01..2026-10, 66 names, bottom 20%]
   excess vs EW universe: all -0.15%/mo med -0.21 t -1.1 hit 44% | IS<2024 -0.11%/mo med -0.21 t -0.8 hit 44% | OOS 2024+ -0.33%/mo med -0.24 t -0.8 hit 44% | ex best 10 months -0.42%/mo
   long-only CAGR/Sharpe/DD: all   10.1  0.60  -35.1 | IS   11.3  0.64  -35.1 | OOS    5.3  0.39  -22.3   (EW universe: all   12.5  0.76 | IS   13.1  0.77 | OOS    9.9  0.72)

== 66 diluted-vs-basic share gap: latest-quarter weighted diluted / basic shares - 1 > 3%, avoid filter
diluted/basic - 1 > 3%  [avoid filter; 72 of 688 names flagged on average]
   flagged names vs EW universe: all +0.28%/mo med +0.29 t +1.8 | IS +0.29%/mo med +0.39 t +1.9 | OOS +0.27%/mo med -0.46 t +0.5 | ex worst 10 months +0.56%/mo
   universe minus flagged vs universe: all -0.04%/mo med -0.03 t -2.1 | IS -0.04%/mo med -0.05 t -2.3 | OOS -0.02%/mo med +0.04 t -0.4 | ex best 10 months -0.065%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 15.9 0.83 -34.4 | IS 15.7 0.83 | OOS 16.8 0.85
   EW ex-flagged CAGR/Sharpe/DD all 12.2 0.76 -31.4 | IS 11.8 0.71 | OOS 14.0 0.98   vs EW universe all 12.6 0.78 -31.1 | IS 12.3 0.74 | OOS 14.2 0.98
  variant: largest gap quintile as a long leg  [2012-01..2026-10, 137 names, top 20%]
   excess vs EW universe: all +0.26%/mo med +0.32 t +2.6 hit 62% | IS<2024 +0.27%/mo med +0.31 t +2.7 hit 64% | OOS 2024+ +0.21%/mo med +0.35 t +0.7 hit 56% | ex best 10 months +0.10%/mo
   long-only CAGR/Sharpe/DD: all   16.0  0.91  -30.8 | IS   15.8  0.89  -30.8 | OOS   16.7  0.99  -14.2   (EW universe: all   12.6  0.78 | IS   12.3  0.74 | OOS   14.2  0.98)

== 58 goodwill impairment kitchen sink: impairment > 10% of equity, first in 3 years; enter 20 sessions after the availability date (45/90-day lag), hold to session 60; excess vs top-1000 equal-weight daily
  events in the top-1000 universe: n 109 mean +4.21% med -0.22% t +1.0 hit 49%
  IS <2024: n 88 mean +5.30% med -0.37% t +1.1 hit 48% | OOS 2024+: n 21 mean -0.37% med +2.83% t -0.1 hit 52%
  drop the 10 best events: mean -3.48%
  by year: {2012: {'size': 5, 'mean': -0.036, 'median': -0.064}, 2013: {'size': 2, 'mean': -0.036, 'median': -0.036}, 2014: {'size': 1, 'mean': 0.016, 'median': 0.016}, 2015: {'size': 7, 'mean': 0.071, 'median': 0.127}, 2016: {'size': 7, 'mean': -0.104, 'median': -0.151}, 2017: {'size': 8, 'mean': -0.007, 'median': 0.026}, 2018: {'size': 6, 'mean': 0.104, 'median': 0.088}, 2019: {'size': 11, 'mean': -0.084, 'median': -0.048}, 2020: {'size': 19, 'mean': 0.298, 'median': 0.038}, 2021: {'size': 1, 'mean': -0.037, 'median': -0.037}, 2022: {'size': 12, 'mean': -0.013, 'median': -0.019}, 2023: {'size': 9, 'mean': 0.002, 'median': -0.016}, 2024: {'size': 8, 'mean': 0.103, 'median': 0.066}, 2025: {'size': 11, 'mean': -0.084, 'median': -0.073}, 2026: {'size': 2, 'mean': 0.01, 'median': 0.01}}
```
