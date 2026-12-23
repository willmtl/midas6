# Recovery after a short-seller report (List 10 #9)

Script: `engine/experiments/short_report_recovery.py`; output `short_report_recovery.txt` and `_rows.csv`. Prior headline study: RESEARCH_LOG ~line 8526.

## Setup
- Events: Polygon news titles matching the news_spike `KW2['short seller']` pattern, naming at most 2 tickers, 2021-06..2026-11.
- Day 0 = the first session at or after the article. Day-0 close-to-close return must be <= -5%. One event per ticker per 30 sessions.
- Trigger: the first close above the day-0 high within 20 sessions. Hold 5/10/21 sessions in shares.
- Controls: up to 30 stocks with a day-0 return within 2pp on the same day, price >= $5, dollar volume >= $5M, and no short-seller title within ±10 days. Each event is compared with the median control.

## Result
- 358 titles produce 48 events (IS 31, OOS 17). Median day-0 move: -8.5%.
- Trigger rate: 50% for report stocks vs 52% for controls. Reclaiming the high is no more likely after a report.
- Trigger + 21d hold:
  - Raw: IS n13, median +10.6, ex-top +59.7. OOS n11, median -4.1, ex-top -84.9.
  - Minus control: IS median +2.5, win 91%, ex-top +62.7. OOS median +5.7, ex-top -38.7.
- Trigger + 10d hold, minus control: IS ex-top +39.4; OOS ex-top -23.4.
- Trigger + 5d hold: OOS raw median -5.6, sum -81.7.
- Old fixed hold from day 0, 21d: IS ex-top -162.5, OOS ex-top +77.7. This is also inconsistent.
- Top events (21d): MULN 2022-12-02 +67%, GCT 2024-01-11 +44%, AMC 2021-08-10 +24%, EH 2023-11-07 +23%, EBIX 2022-06-16 +18%.

## Verdict
Refuted for the share leg. The IS edge does not survive OOS once the top events are removed, and n is about 11 per period. Call spreads were not priced (gate failed).

Caveat: the keyword matching catches commentary as well as the actual report-release day. A hand-curated list of report dates (Hindenburg, Muddy Waters and others) would be cleaner, but would still leave fewer than about 30 events per period.
