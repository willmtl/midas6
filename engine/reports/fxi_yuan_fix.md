# List 11 #10: FXI after an unexpected yuan fixing (CFETS), net of the HK session

Script: `engine/experiments/fxi_yuan_fix.py`; outputs `fxi_yuan_fix.txt`, `fxi_yuan_fix_rows.csv`.

## Data
- CFETS USD/CNY central parity for 2016-01..2026-12 comes from chinamoney.com.cn `CcprHisNew`. It was fetched month by month with GET requests; a year-range POST returned 403. The files are in `engine/.cache/cfets/usdcny_YYYYMM.json`.
- The fix is set at 09:15 Beijing, about 21:15 ET the evening before the US session of the same date.
- Forecast = the previous US day's FRED DEXCHUS, the noon NY spot.
- Surprise = (fix / forecast - 1), minus its mean over the previous 20 fixes (removes the PBoC's steady counter-cyclical gap), divided by the std over the previous 60 fixes. z > 0 means a weaker yuan than expected.
- FXI bars start 2019, so there are 1867 matched days. The "2016-19" bucket is 2019 only.

## Test
- Rule: short FXI after z > 1.5 and long after z < -1.5.
- Returns measured: US open to close of the fix date (the HK session sits in the open gap, so this is the net-of-HK move) and US open to the next close.
- The overnight gap that includes HK is shown for reference only: a US-hours trader cannot enter before the fix.

## Result (rule P&L in % points)
| return | period | n events | sum | median | win | sum without top 10% | rank corr(z, r) |
|---|---|---|---|---|---|---|---|
| open to close | IS 2020-23 | 152 | -9.42 | -0.08 | 44% | -4.43 | +0.029 |
| open to close | OOS 2024+ | 128 | -6.38 | +0.00 | 47% | -1.59 | +0.010 |
| open to next close | IS 2020-23 | 152 | -19.51 | +0.01 | 50% | +8.61 | +0.031 |
| open to next close | OOS 2024+ | 128 | -16.80 | -0.26 | 44% | -2.47 | -0.020 |
| overnight gap (not tradable) | OOS 2024+ | 128 | +33.33 | +0.22 | 56% | +3.19 | -0.063 |

- Medians after the fix are about 0 on both sides; every |rank corr| is below 0.08.
- OOS, a weaker-yuan surprise is followed by FXI **up** (open to next close: median +0.50%, 60% up), the opposite of the hypothesis.
- What reaction there is lands in the overnight gap, before a US trader can act. Even there IS is only +4.8 and OOS +33 shrinks to +3.2 without its top 10% of events.

## Verdict
**Refuted.** Once the US session opens, the fixing surprise has no follow-through in FXI, IS or OOS. Options were not priced.

## Possible follow-up (not done)
- Trade the HK session itself, e.g. 2800.HK or HSCEI futures from 09:30 HKT after the fix. That needs HK intraday bars, which are not on disk.
