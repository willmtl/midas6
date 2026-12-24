# List 12 #57: nitrogen fertilizer prices vs natural gas, by producer cost exposure

Script: `engine/experiments/nitrogen_gas.py`; output `nitrogen_gas.txt`.

## Test
- No paid urea/ammonia price series (Green Markets) on disk. Proxies: BLS PPI for nitrogenous fertilizer manufacturing (FRED PCU325311325311) and Henry Hub monthly spot (MHHNGSP).
- Margin = log PPI - 0.35 x log gas, as a 3-month change. Shortcut: a fixed gas weight (gas is about 70-85% of cash cost at $3).
- A month's value is used from the first session on or after the 20th of the next month (PPI release lag, fixed day). Past-only terciles (60 months): long the top third, short the bottom third; hold 21 sessions.
- Producers: CF (US gas, pure nitrogen), LXU (US gas, small), NTR (Canadian AECO gas, mostly potash), and MOS (phosphate/potash, no nitrogen) as a placebo. Controls: PPI alone and gas alone.
- Regional cost exposure: AECO and TTF gas histories are not on disk, so the regional split is only US-gas vs Canadian-gas producers.

## Result (sum and median are % points per trade)
| rule | period | trades | sum | median | win | sum without top 10% of |trades| |
|---|---|---|---|---|---|---|
| margin, CF | IS 2020-23 | 39 | +32.9 | -1.27 | 46% | **-8.5** |
| margin, CF | OOS 2024+ | 24 | **-54.5** | -2.99 | 38% | **-53.7** |
| margin, CF+LXU | IS 2020-23 | 39 | +47.3 | -0.02 | 49% | -41.3 |
| margin, CF+LXU | OOS 2024+ | 24 | -56.1 | -3.15 | 42% | -51.9 |
| margin, NTR | IS 2020-23 | 39 | +91.0 | +2.94 | 56% | +8.8 |
| margin, NTR | OOS 2024+ | 24 | +2.1 | -0.86 | 42% | -25.6 |
| PPI only, NTR | IS 2020-23 | 38 | +117.8 | +3.05 | 63% | +63.7 |
| PPI only, NTR | OOS 2024+ | 24 | +43.2 | +1.98 | 62% | +43.3 |
| margin, MOS (placebo) | IS 2020-23 | 39 | +123.8 | +2.47 | 56% | +47.1 |
| margin, MOS (placebo) | OOS 2024+ | 24 | -55.1 | -1.51 | 46% | -50.3 |

- The US-gas producers that the margin story is about (CF, LXU) do worst OOS. The placebo (MOS) does as well as the real producers IS, so the IS gain is the 2021-22 fertilizer cycle, not the margin.
- Rank correlation (margin change, CF return): IS -0.01, OOS -0.21.
- The fertilizer PPI alone on NTR is positive in both windows (OOS +43.3 without its top 10% of trades, 24 trades). That is product-price momentum on one stock, not the gas spread; noted, not adopted.

## Verdict
**Refuted (margin vs gas).**

## Would unblock a better test
- Weekly NOLA urea and Tampa ammonia prices (Green Markets / Argus, paid); AECO and TTF gas history for the regional split.
- CF/NTR option chains (not in chain_eod).
