# Ideas 339-347: confirmation data for the shares leg (2026-12-27)

Source: `engine/reports/new_ideas_2026-12-27.md` (section "confirmation data"). Frame: the main strategy (unlevered
idle-capital-to-stack mix, overlays x0.5 after VIX/VIX3M > 1.05), baseline 60.3 / 2.66 / -12.4 (IS 2020-23 70.5 / 2.93, OOS 2024+
48.1 / 2.29, without the top 10 days 49.9 / 2.39). No margin, no shorting. Same harness as 326-338
(`engine/experiments/ideas100d/sh.py`, rebuilt base 60.0 / 2.64; each rule shown vs the baseline and vs the rebuilt base),
random controls of the same count (20 seeds).

Script `engine/experiments/ideas100d/n339_347.py`, raw output `engine/reports/ideas100d_out/n339_347_raw.txt`.
Live shares-leg trades 2020+: 162, mean +11.65%, median +15.16%.

## Results (deltas IS / OOS / without top 10 days, CAGR / Sharpe, vs baseline; vs rebuilt base in brackets)

| idea | rule | trades changed | result | verdict |
|---|---|---|---|---|
| 339 | insider open-market purchase (Form 4 P, edgar/f345s) in 90 days before the signal -> 1.5x | 47 | -0.3/-0.10, +0.1/+0.01, -0.9/-0.06 (+0.3/-0.04, +0.1/-0.00, -0.3/-0.03); peak use 105% | killed: insider-bought trades are weaker in IS (+10.4% vs +12.2%); >= $100k and 30-day variants the same; random control 0/20 |
| 340 | buyback authorization >= 5% (and >= 2%) of market cap in 90 days -> 1.5x | 0 | no change | killed / no sample: the press-release sample (`buyback_authsize_rows.csv`, 1,325 rows) hits none of the 162 live trades in a 90-day window (megacaps like AAPL, META, GOOGL are absent from the parse) |
| 341 | FINRA short-volume ratio on the pullback days < name's 60-day median: keep only those | 91 removed | -1.6/-0.05, -1.4/-0.05, -1.7/-0.06 | killed: removed trades still +11.4%; 1.25x variant +0.3 OOS but Sharpe -0.07 IS; control 0/20 |
| 342 | call open interest +20% signal -> next day, 0.25-0.50 delta 30-60 DTE calls -> 1.25x | 10 | -0.6/-0.06, +0.1/+0.01, -0.6/-0.03 (+0.1/-0.01, +0.1/+0.00, -0.0/-0.00) | blocked in effect: open_interest covers 38 tickers, OI known for 30 of 162 trades; the 10 flagged are strong (+18%) but 10 trades, no measurable effect |
| 343 | 0.50-delta 30-day IV > 90-day IV on the arm day -> skip | 67 | -0.3/+0.01, -1.4/-0.05, -0.8/-0.02 | killed: inverted cohort is better OOS (+15.6%); 5-point variant +0.9 IS but -0.7 OOS |
| 344 | GDELT GKG coverage / tone of the company name on the signal day | 60 / 47 (info) | skip uncovered -1.8/-0.07, +0.3/-0.01, -1.3/-0.05; skip negative tone -1.4/-0.09, +0.6/+0.03, -0.8/-0.05 | blocked by its own sample rule: name match only 2-32 trades a year (needs >= 30); info variants fail |
| 345 | 8-K filed within 1 session of the signal; IS-chosen cohort ("with 8-K") 1.25x | 39 | -0.5/-0.08, -0.0/+0.01, -0.9/-0.05 | killed: IS gap tiny (+12.3% vs +12.0%), OOS 8-K cohort 6 trades at +5.0%; control 0/20 |
| 346 | sector ETF (SIC map to SMH / XLK / XLY / ...) rose >= 75% as much as the name on the signal day -> skip | 53 | +0.2/-0.04, -0.8/-0.02, -0.7/-0.04 | killed: sector-beta days are the better trades (+13.7% vs +10.7%); 0.5x and ETF >= 3% variants worse |
| 347 | total option volume on the signal day >= 3x (2x) 20-day average -> 1.25x | 4 (8) | -0.6/-0.05, +0.0/+0.01, -0.5/-0.03 | killed: 4-8 trades, flagged cohort weaker (+5.6%) |

## Notes
- Gating further: the only sub-cohorts that looked better per trade (call OI +20%, 10 trades; insider >= $100k OOS, 6 trades) are
  too small to size on. Inverse gates (343 keep only inverted, 346 keep only sector-beta days) remove more trades and lose CAGR because
  freed slots refill with average trades and the removed trades are still strongly positive.
- No positives in this block. Nothing added to `docs/ideas100_positive.md`.
