# List 12 #54: COMEX vs LME copper gap through FCX / CPER

Script: `engine/experiments/copper_comex_lme.py`; output `copper_comex_lme.txt`.

## Test
- COMEX: front HG future daily close (Yahoo chart API HG=F, $/lb, 20 years, `engine/.cache/ext/yahoo_HGF.json`).
- LME: daily LME prices are licensed and not on disk. The only LME side is the IMF monthly average of LME cash (FRED PCOPPUSDM, $/t), so the gap is monthly.
- Gap = COMEX monthly average x 2204.62 / LME monthly average - 1. Both legs are in $, so there is no FX conversion. Shortcut: front-contract average, no delivery-month matching.
- The IMF figure is used from the 10th of the next month. Past-only gap terciles: short CPER or FCX when COMEX is rich, long when it is cheap; hold 21 sessions.
- 240 months, 2006-12..2026-11.

## Result
The gap mean-reverts: the correlation of the gap with the next month's gap change is -0.47 to -0.57 in every window. It closes with both legs moving together, not through COMEX falling. OOS, the correlation with the next COMEX change is -0.40 vs -0.11 for LME; but in the top-quintile gap months the next COMEX change is +3.52% and the next LME change +2.93%, both up (2025 tariff squeeze, gap max +22.5% in 2025-07).

| rule | period | trades | sum | median | win | sum without top 10% of |trades| |
|---|---|---|---|---|---|---|
| CPER | IS 2020-23 | 32 | -31.2 | -0.26 | 44% | +15.0 |
| CPER | OOS 2024+ | 34 | **-64.8** | -2.36 | 32% | **-59.3** |
| FCX | IS 2020-23 | 32 | +19.7 | +3.16 | 59% | +47.2 |
| FCX | OOS 2024+ | 34 | **-112.4** | -1.67 | 44% | **-35.3** |

## Verdict
**Refuted.** The gap closes but not in a direction a COMEX-linked position captures; shorting rich COMEX lost OOS on both instruments.

## Blocked part
Daily LME cash and 3-month prices (licensed) would allow a daily gap and a test of the closing speed. FCX/CPER options are not in chain_eod.
