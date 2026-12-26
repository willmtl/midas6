# New idea 2026-12-26 #67: late 10-Q vs own history - REFUTED (2026-12-26)

Script: `engine/experiments/ideas100b/sec_late10q.py` (raw output `ideas100b_sec_late10q.txt`).
Data: SEC submissions API for the 2,076 CIKs ever in the top-1000 universe since 2012 (fetched by
`sec_fetch_extra.py subs` into `engine/.cache/sec_xbrl/raw_subs/` and `filings.parquet`; this fetch is point-in-time:
filing dates are real). Filing lag = filing date - period end of each original 10-Q; change = lag minus the lag of the same
fiscal quarter a year earlier (matched within 20 days). 70,070 matched 10-Qs from 2012 on, 1,896 companies;
late (>= 5 days) 10.6%, early (<= -5 days) 9.3%. Survivorship: current SEC ticker list only.

Event test: enter at the close of the first session after the filing date, excess vs the equal-weight top-1000 universe.
| group | 20 sessions: all / IS / OOS (mean, median) | 60 sessions: all / IS / OOS (mean, median) | 60 sessions, drop best 10 |
|---|---|---|---|
| late >= 5 days (avoid; want < 0) | -0.05 (med -0.68) / +0.05 / -0.30 | -0.35 (med -0.98) t -1.0 / -0.07 / -1.07 | -0.90 |
| early <= -5 days (long) | +0.16 (med -0.44) / +0.11 / +0.34 | +0.33 (med -1.21) / -0.10 / +2.16 | -0.32 |
| within +-4 days (control) | -0.13 / -0.11 / -0.23 | -0.10 / +0.04 / -0.63 | -0.26 |
| late >= 15 days (n 79-80) | +0.56 / -0.48 / +7.88 | -0.43 / +0.22 / -5.48 | -5.21 |

Monthly avoid filter (late 10-Q in the last 3 months, 60 of 833 names flagged): flagged names +0.01%/mo vs universe
(IS +0.04, OOS -0.11, t 0.0); removing them adds +0.00%/mo; EW ex-flagged 11.6% / 0.73 / -30.4% = EW universe 11.6% / 0.73 / -30.2%.
Early-filer long leg (48 names): +0.11%/mo (t 0.6, median -0.02), 12.4% / 0.69 / -34.2%.

Verdict REFUTED: late filers are only 0.25 points (60 sessions) below on-time filers overall, nothing in IS, and the
OOS-only gap (-1.07 vs -0.63) is within noise; early filers' mean comes from a few winners (medians negative).
Variants: 4 event groups x 2 holds + 2 monthly filters.

```
10-Qs with a year-ago match: 70070, 1896 companies; filing-lag change: late >= 5 days 10.6%, early <= -5 days 9.3%

-- hold 20 sessions, excess vs EW top-1000
   late >= 5 days (avoid leg; want < 0)   all n 3684 mean -0.05% med -0.68% t -0.3 hit 46% | IS n 2612 mean +0.05% med -0.49% t +0.3 hit 47% | OOS n 1072 mean -0.30% med -1.09% t -0.9 hit 44% | drop best 10: -0.28%
   early <= -5 days (long leg)            all n 2875 mean +0.16% med -0.44% t +0.8 hit 48% | IS n 2271 mean +0.11% med -0.27% t +0.5 hit 48% | OOS n 604 mean +0.34% med -1.16% t +0.7 hit 45% | drop best 10: -0.10%
   within +-4 days (control)              all n 28495 mean -0.13% med -0.45% t -2.6 hit 47% | IS n 21859 mean -0.11% med -0.38% t -1.8 hit 47% | OOS n 6636 mean -0.23% med -0.72% t -1.9 hit 46% | drop best 10: -0.18%
   late >= 15 days                        all n 80 mean +0.56% med -0.53% t +0.3 hit 48% | IS n 70 mean -0.48% med -0.25% t -0.4 hit 49% | OOS n 10 mean +7.88% med -2.49% t +0.7 hit 40% | drop best 10: -3.39%

-- hold 60 sessions, excess vs EW top-1000
   late >= 5 days (avoid leg; want < 0)   all n 3603 mean -0.35% med -0.98% t -1.0 hit 47% | IS n 2612 mean -0.07% med -0.53% t -0.2 hit 48% | OOS n 991 mean -1.07% med -2.15% t -1.7 hit 45% | drop best 10: -0.90%
   early <= -5 days (long leg)            all n 2811 mean +0.33% med -1.21% t +0.8 hit 46% | IS n 2271 mean -0.10% med -1.17% t -0.3 hit 47% | OOS n 540 mean +2.16% med -1.46% t +1.6 hit 45% | drop best 10: -0.32%
   within +-4 days (control)              all n 27807 mean -0.10% med -0.86% t -0.8 hit 47% | IS n 21859 mean +0.04% med -0.62% t +0.3 hit 48% | OOS n 5948 mean -0.63% med -1.93% t -2.7 hit 44% | drop best 10: -0.26%
   late >= 15 days                        all n 79 mean -0.43% med +0.71% t -0.2 hit 52% | IS n 70 mean +0.22% med +1.04% t +0.1 hit 54% | OOS n 9 mean -5.48% med -15.02% t -0.8 hit 33% | drop best 10: -5.21%

late 10-Q in the last 3 months (monthly avoid filter)  [avoid filter; 60 of 833 names flagged on average]
   flagged names vs EW universe: all +0.01%/mo med -0.07 t +0.0 | IS +0.04%/mo med -0.07 t +0.2 | OOS -0.11%/mo med -0.04 t -0.4 | ex worst 10 months +0.24%/mo
   universe minus flagged vs universe: all +0.00%/mo med +0.00 t +0.0 | IS -0.00%/mo med +0.00 t -0.3 | OOS +0.01%/mo med +0.00 t +0.3 | ex best 10 months -0.015%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 11.5 0.72 -30.0 | IS 11.9 0.73 | OOS 9.5 0.67
   EW ex-flagged CAGR/Sharpe/DD all 11.6 0.73 -30.4 | IS 11.6 0.71 | OOS 11.4 0.86   vs EW universe all 11.6 0.73 -30.2 | IS 11.7 0.71 | OOS 11.3 0.86
early 10-Q in the last 3 months (read the flagged line as the long leg)  [avoid filter; 48 of 833 names flagged on average]
   flagged names vs EW universe: all +0.11%/mo med -0.02 t +0.6 | IS +0.08%/mo med +0.02 t +0.5 | OOS +0.23%/mo med -0.64 t +0.3 | ex worst 10 months +0.36%/mo
   universe minus flagged vs universe: all -0.01%/mo med +0.00 t -0.7 | IS -0.00%/mo med +0.00 t -0.2 | OOS -0.02%/mo med +0.02 t -0.9 | ex best 10 months -0.017%/mo
   flagged-names EW portfolio CAGR/Sharpe/DD all 12.4 0.69 -34.2 | IS 12.3 0.69 | OOS 12.9 0.66
   EW ex-flagged CAGR/Sharpe/DD all 11.5 0.73 -30.3 | IS 11.6 0.71 | OOS 11.0 0.84   vs EW universe all 11.6 0.73 -30.2 | IS 11.7 0.71 | OOS 11.3 0.86
```
