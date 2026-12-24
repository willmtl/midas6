# List 12 #51: VLO/MPC when the crack spread widens vs crude

Script: `engine/experiments/refiner_crack.py`; output `refiner_crack.txt`.

## Test
- NY Harbor 3-2-1 crack from FRED daily spot prices: (2 x DGASNYH + DHOILNYH) x 42 / 3 - WTI (DCOILWTICO), in $/bbl. Series were curl'd and imported into `engine/.cache/fred/*_20261223.parquet`.
- Weekly signal: the crack's 20-session change, past-only terciles. Long VLO+MPC (equal weight, adjusted closes) when the crack is widening (top third), short when it is narrowing (bottom third). The trade starts 5 sessions after the signal and is held 21 sessions.
- Controls: the same rule on WTI alone and on XLE momentum; the refiner leg hedged with XLE (refiners minus XLE) to remove the oil beta.
- Window 2011-06..2026-12 (MPC listed 2011).

## Result (sum and median are % points per trade)
| rule | period | trades | sum | median | win | sum without top 10% of |trades| |
|---|---|---|---|---|---|---|
| crack | IS 2020-23 | 151 | +51.8 | +2.02 | | +226.6 |
| crack | OOS 2024+ | 112 | +18.3 | +0.29 | 48% | +46.5 |
| crack, refiners minus XLE | IS 2020-23 | | -21.8 | | | +20.3 |
| crack, refiners minus XLE | OOS 2024+ | | -22.1 | | | +0.5 |
| WTI control | IS 2020-23 | | -169.6 | | | |
| WTI control | OOS 2024+ | | +115.4 | | | |

- Before 2020 the crack rule loses: mean -185 bp, median -102 bp per trade.
- Rank correlation (crack change, forward return): pre-2020 -0.15, IS +0.07, OOS -0.01.
- Once hedged with XLE, the long and short medians are the same: the crack adds no information about refiner margins beyond the oil-sector move.

## Verdict
**Refuted.** The unhedged IS gain is sector beta, the hedged spread is zero to negative in both windows, and the rule loses before 2020.

## Would unblock a better test
- VLO/MPC option chains (not in chain_eod) to price the spread version.
- Gulf Coast and Chicago crack spreads weighted by each refiner's capacity.
