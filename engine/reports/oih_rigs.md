# List 12 #52: OIH when the rig count rises faster than oil predicts

Script: `engine/experiments/oih_rigs.py`; output `oih_rigs.txt`.

## Test
- Weekly Baker Hughes files and the EIA API returned 403. The only rig history available is the EIA monthly series from Baker Hughes (`E_ERTRRO_XR0_NUS_C.xls`, oil rigs, total, not land-only), saved to `engine/.cache/ext`.
- Excess rigs = the oil rig count's 3-month change minus the change predicted from lagged WTI changes (expanding OLS, past only).
- Monthly signal, past-only terciles. Long OIH when rigs run ahead of oil, short when they lag; hold 21 sessions.
- Controls: the raw 3-month rig change, and the 3-month oil change alone.
- Window 2012-01..2026-11, 180 months. OIH options were not priced: OIH is not in chain_eod.

## Result (sum and median are % points per trade)
| rule | period | trades | sum | median | win | sum without top 10% of |trades| |
|---|---|---|---|---|---|---|
| excess rigs | IS 2020-23 | 33 | +63.9 | +0.93 | | **-4.7** |
| excess rigs | OOS 2024+ | 18 | +8.1 | -0.38 | | **-12.6** |
| rig change alone | IS 2020-23 | | +115.7 | | | +77.8 |
| rig change alone | OOS 2024+ | 10 | -35.0 | | 20% | |
| oil change alone | IS 2020-23 | | +47.9 | | | +57.6 |
| oil change alone | OOS 2024+ | | +21.8 | | | -11.9 |

- Rank correlation (excess rigs, forward return) over the whole window: -0.04.

## Verdict
**Refuted.** The excess-rig rule's IS gain comes from its top 10% of trades, and it loses OOS. Neither control holds OOS without its top trades.

## Would unblock a better test
- Weekly Baker Hughes land rig counts (the site blocks scripted downloads).
- OIH option chains for the call-spread version.
