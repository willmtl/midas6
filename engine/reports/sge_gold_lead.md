# Shanghai gold leads with London flat -> GLD calls (batch 4, idea 5)

Script: `engine/experiments/sge_gold_lead.py`. Output: `engine/reports/sge_gold_lead.txt`.

## Data
The data is obtainable. SGE publishes its Shanghai Gold Benchmark Price (AM and PM, CNY/g) from 2016-04-19 through a free JSON endpoint: POST `en.sge.com.cn/graph/DayilyJzj` with `start`/`end`. It is cached at `engine/.cache/sge/benchmark_2016_2026.json`. CNY/USD is FRED DEXCHUS, taken from the prior day. GLD is Polygon adjusted daily bars. No LBMA prints were needed: GLD's open (09:30 ET, after the London AM fix) stands in for London.

## Test
- `lead` = log(SGE PM fix in USD/oz) - log(GLD previous close), minus its rolling 60-day median. The PM fix is at 14:15 Beijing, i.e. 01:15/02:15 ET, before the NY open. The median is removed because the onshore premium drifts: it reached several % in 2020 and 2024.
- The lead is z-scored on a 250-day window. "London flat" means GLD's open gap is less than 0.25 x the lead.
- Outcomes: GLD open->close (tradeable from the open) and close->+5 days. Split IS 2016-23 / OOS 2024+.

## Result
- How much of the lead is already in GLD's open: regression slope 0.17 IS, 0.75 OOS. Since 2024 the open has mostly priced it.
- Shanghai up / London flat, |z|>1.5, GLD open->close:
  - IS: n 81, median -9.1 bp, win 41%.
  - OOS: n 6, mean -19.9 bp.
  - The 5-day follow-through is negative IS (median -23 bp). The idea predicts the opposite sign.
- Shanghai up, any open gap:
  - IS: -4.8 to -10.2 bp open->close (t -1.4 to -2.8).
  - OOS: |z|>1 gives +18 bp median (n 83, t +1.4), but |z|>2 gives -13 bp mean. The sign is not stable.
- Overall: corr(lead, open->close) +0.03, corr(lead, next 5d) -0.07.

## Verdict
REFUTED at the underlying level. In IS, GLD fades a Shanghai lead after the open instead of following it. In OOS the open already absorbs most of the move, and the "London flat" subset has only 4-10 events. No option test was run, and ThetaData was not fetched.
