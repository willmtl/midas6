# Bank stress capital buffer changes: no tradable drift (2026-12-23)

Script `engine/experiments/bank_scb.py`, full output `bank_scb.txt`. SCB per bank from the Fed's large bank capital requirement
tables 2020-2025 (2020 press release and 2021 page as HTML, 2022-2025 PDFs; 2026 kept the 2025 levels, so there is no 2026 change).
20-23 US-listed holding companies per year. Change = this year's SCB minus last year's. Long the third whose SCB fell most,
short the third whose SCB rose most, both against KBE. Event day = first session after the stress test results (released after
the close), and first session after the banks disclose their own preliminary SCB.

**Only 5 releases have a change (2021-2025): 5 cross-sections, one per year. No test on 5 points can be significant.**

| event, window | years long-short > 0 | mean (pt) | t (5 years) | IS 2021-23 | OOS 2024-25 |
|---|---|---|---|---|---|
| results, prior close -> close d0 | 3/5 | +0.65 | +1.89 | +0.71 | +0.56 |
| results, -> d+4 | 3/5 | +0.17 | +0.42 | +0.76 | -0.71 |
| results, -> d+19 | 3/5 | -0.02 | -0.02 | +0.71 | -1.12 |
| bank disclosure, -> d0 | 2/5 | -0.03 | -0.24 | +0.11 | -0.26 |
| bank disclosure, -> d+4 | 3/5 | -0.34 | -0.71 | -0.17 | -0.60 |
| bank disclosure, -> d+19 | 3/5 | -0.55 | -0.92 | -0.62 | -0.44 |

- The only positive cell is the results-day reaction measured from the prior close. The results come out after the close,
  so that move is the overnight gap and cannot be traded. From there on, the long-short is flat or negative and flips sign
  between the halves.
- Rank correlation of the SCB change with the abnormal return has no consistent sign across the 5 years.
- The market prices the SCB change when the results come out. Nothing is left for bullish spreads on the banks that benefit
  or bearish spreads on those that lose. No option test run: the share effect, which must come first, is not there.

Verdict: refuted, with only 5 releases of evidence. Limits: the close-to-close windows include dividends paid in the window
(all banks, both sides). Event dates are the public disclosure dates, not timestamps. XLF not run (KBE is the closer peer).
