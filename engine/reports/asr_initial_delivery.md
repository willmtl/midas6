# Accelerated share repurchases ranked by initial delivery / shares outstanding (2026-12-23): refuted

Script: `engine/experiments/asr_initial_delivery.py`. Output: `engine/reports/asr_initial_delivery.txt`, rows `asr_initial_delivery_rows.csv`.

## Idea
After a company announces an ASR, a larger initial share delivery (as a share of shares outstanding) should mean
more bank hedge buying and support. Buy call spreads on the largest, compared with equal-delta stock.

## Data
- **Events:** EDGAR full-text search over 8-Ks and their EX-99 exhibits, 2016-10 to 2026-09. Phrases:
  "accelerated share/stock repurchase" with "initial delivery" or "initially receive(d)".
  - 435 documents in 356 filings; 295 have a share count parsed from the text.
  - One event per ticker per 90 days leaves 219 events, all with bars.
  - The data is public at the time: the 8-K filing date is used.
- **Shares outstanding:** XBRL `dei:EntityCommonStockSharesOutstanding`, the last cover value on or before the filing.
- **Ratio:** median 2.46%, p90 7.30%.
- **Terciles:** formed within each year. IS = filed 2016-2023 (151), OOS = 2024+ (68).
- **Caches:** `engine/.cache/edgar/efts_asr/`, `edgar/asr_doc/`, `edgar/dei_shares/`.

## Result
Excess over SPY, from the next open. Medians, with the mean after dropping the top 5% |ret| in brackets.

| window | top tercile IS | top tercile OOS | bottom tercile IS | bottom tercile OOS |
|---|---|---|---|---|
| filing day (`ann`, not tradable) | +1.51% (+2.02%), 84% up | +2.17% (+1.43%) | +0.59% | -0.20% |
| +5 sessions | -0.08% (+0.11%) | +2.28% (+2.65%), t 2.5 | -1.30% | +0.16% |
| +21 sessions | -0.61% (-1.18%) | +1.72% (+3.49%) | -1.51% | -5.42% |
| +63 sessions | -2.24% (-2.34%) | +0.54% (-3.60%) | -0.03% | -5.97% |

- The market prices the size of the ASR on the announcement day: the top tercile is up 84% of the time IS.
- From the next open, the top tercile drifts about 0 or negative in IS at every horizon.
  - The top-minus-bottom spread is positive IS only because the bottom tercile falls.
  - At +63 the spread flips (IS -2.20%).
- OOS top tercile +5/+21 is positive (n 22). It has no IS counterpart, so it is likely noise.

## Verdict
Refuted for long calls on large-initial-delivery ASRs. There is no post-announcement drift IS, which fails the gate, so no
ThetaData was fetched. A top-vs-bottom long-short was not asked for and flips sign at +63.
