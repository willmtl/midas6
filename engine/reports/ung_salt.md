# List 12 #53: salt-cavern gas withdrawals vs headline storage for UNG

Script: `engine/experiments/ung_salt.py`; output `ung_salt.txt`.

## Test
- EIA weekly storage history by region (`ngshistory.xls`, sheet `html_report_history`; Salt, NonSalt, Total), saved to `engine/.cache/ext`.
- Salt residual = -(salt change - rolling 104-week beta x total change): salt draws that are larger than the total change implies, which suggests peak-demand stress.
- Headline surprise = -(total change - mean of the same ISO week over the previous 5 years). This is a proxy for weather and expectations, because no consensus survey is on disk.
- Release = week end + 6 days (Thursday). Return = UNG from the release-day close over the next 5 sessions. The partial rank correlation controls for the headline and the release-day reaction.
- 780 weeks, 2012-01..2026-12. Past-only terciles: long UNG when the residual is bullish, short when it is bearish.

## Result (sum and median are % points per trade)
| rule | period | trades | sum | median | win | sum without top 10% of |trades| |
|---|---|---|---|---|---|---|
| salt residual | IS 2020-23 | 139 | +134.7 | +1.30 | | +107.1 |
| salt residual | OOS 2024+ | 112 | **-70.1** | -0.44 | | **-39.7** |
| headline | IS 2020-23 | | +112.9 | | | +64.9 |
| headline | OOS 2024+ | | -53.2 | | | -32.3 |
| both agree | IS 2020-23 | | +117.8 | | | +84.3 |
| both agree | OOS 2024+ | | -25.6 | | | -34.2 |

- Partial rank correlation of the salt residual with the 5-session drift: pre-2020 +0.09, IS +0.12, OOS -0.02.

## Verdict
**Refuted OOS.** IS looked broad-based (it holds without the top 10% of trades), but the salt residual and the headline both flip sign OOS 2024+.

## Would unblock a better test
- Daily HDD/CDD weather and the Thursday consensus survey, so the surprise is measured against expectations.
- UNG option chains are on disk; an option version is not worth testing without a share-level edge.
