# List 12 #45: munis after a relative-yield shock (MUB vs Treasuries)

Script: `engine/experiments/rates_credit_l12.py muni_shock`; output `muni_shock.txt`.

## Test
- Shock: MUB 5-session return minus rolling 1-year beta × IEF 5-session return, in the bottom tenth of the past 2 years (munis cheapen vs Treasuries). Non-overlapping, ≥ 10 sessions apart. 108 events from 2008.
- Outcome: rates-hedged MUB (MUB − beta × IEF) and raw MUB over 10 and 21 sessions. IS 2008-2016, OOS 2017+.

## Result (%)
| group | half | n | median | win | sum without top 10% |
|---|---|---|---|---|---|
| shock, MUB-hedged 10d | IS | 42 | −0.08 | 48% | −8.1 |
| shock, MUB-hedged 10d | OOS | 65 | −0.08 | 46% | −15.2 |
| shock, MUB-hedged 21d | IS | 42 | −0.12 | 43% | −18.8 |
| shock, MUB-hedged 21d | OOS | 65 | −0.06 | 46% | −16.8 |
| shock, MUB 21d | IS / OOS | 42 / 65 | −0.19 / −0.06 | 43% / 43% | |
| all sessions, MUB-hedged 21d | IS / OOS | 201 / 249 | +0.18 / +0.02 | 58% / 52% | |

## Verdict
**Refuted.** After a relative cheapening munis keep underperforming slightly (hedged median below the all-sessions base in both halves); there is no snap-back to sell puts or buy calls into. Options not priced.

## Would unblock
Nothing needed; MMD muni-Treasury ratio would be a cleaner signal than the ETF spread but is paid data.
