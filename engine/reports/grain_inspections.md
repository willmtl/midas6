# List 12 #58: weekly grain export inspections vs the seasonal norm

Script: `engine/experiments/grain_inspections.py`; output `grain_inspections.txt`.

## Test
- USDA FGIS export grain certificates (fgisonline.ams.usda.gov `ExportGrainReport/CY<year>.csv`, 2014-2026, saved to `engine/.cache/ext`), summed to metric tons per grain per inspection week (week ending Thursday).
- Shortcut: the yearly files are the current state (late certificates added to their week), not the number printed on the Monday. Revisions are small.
- The USDA report comes out Monday 11:00 ET, so the release session is the first session on or after week end + 4 days.
- Surprise = log(week's tons / mean of the same ISO week, plus or minus 1 week, over the previous 3 years). Rules: past-only terciles (104 weeks) of the surprise and of its 4-week sum. Long the grain ETF when exports run hot, short when they run cold.
- Returns: the report-day reaction (prior close to report-day close) and the 5-session drift after the report-day close (the tradable part).
- Instruments: CORN, SOYB, WEAT ETFs (2016-02..2026-12, 560 weeks). CME grain options are not on disk; the WASDE export-projection pace control was not built.

## Result: 5-session drift after the report (sum and median are % points per trade)
| grain | rule | period | trades | sum | median | win | sum without top 10% of |trades| |
|---|---|---|---|---|---|---|---|
| corn | surprise | IS 2020-23 | 117 | +91.4 | +0.51 | 56% | +42.6 |
| corn | surprise | OOS 2024+ | 125 | +10.6 | +0.03 | 50% | **-1.5** |
| soybeans | 4-week | IS 2020-23 | 136 | +35.4 | +0.70 | 61% | +23.7 |
| soybeans | 4-week | OOS 2024+ | 72 | +23.1 | +0.36 | 62% | +17.9 |
| wheat | surprise | IS 2020-23 | 140 | +66.9 | +0.42 | 53% | +69.8 |
| wheat | surprise | OOS 2024+ | 106 | +31.7 | +0.00 | 49% | +17.4 |

- Pre-2020 (2016-19) the rules are flat to negative: corn +13.9 bp median, soybeans -16 bp, wheat +16 bp.
- Rank correlation (surprise, 5-session drift), IS / OOS: corn +0.19 / +0.14, soybeans +0.17 / +0.07, wheat +0.16 / +0.16.
- The report-day reaction does not follow the surprise (wheat even reverses: OOS median -43.5 bp). Whatever there is shows up after the report, not on the day.
- OOS trades are long-heavy (corn 104 long vs 21 short), and the long OOS medians are about 0. Most of the OOS sum comes from the short side in falling 2024-25 grain markets.

## Verdict
**Weak lead, not adopted.** The direction agrees in all three grains in both windows (rank correlation +0.07 to +0.19), but OOS medians are 0 to +0.36%. Only soybeans' 4-week rule stays positive OOS without its top 10% of trades (+17.9 pt on 72 trades), and it lost before 2020. The edge is too small for the ETFs' roll and spread costs. Grain options were not priced.

## Would unblock a better test
- CME grain futures and options history (DataMine, paid) for the options version and a cleaner futures return.
- The as-first-published Monday numbers, and the WASDE marketing-year export projection, to measure the pace vs the forecast.
