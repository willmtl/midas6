# Reg SHO threshold list after a breakout (List 6 #6): REFUTED as a call-spread squeeze; bearish lead instead

Script: `engine/experiments/regsho_threshold_breakout.py`, output `regsho_threshold_breakout.txt`, rows `regsho_threshold_breakout_rows.csv`.

## Test
- Treated: a Nasdaq stock joins the Nasdaq Reg SHO threshold list (it was not on the list in the prior 10 sessions) within 5 sessions after a 20-session closing-high breakout. Daily nasdaqtrader.com files 2019-09..2026-11: 1,821 of 1,891 days had a file.
- Entry: the next open after the list publication.
- Control: Nasdaq breakouts that were not on the list in the prior 10 sessions, matched on days-to-cover bucket and calendar month. Days to cover comes from FINRA consolidated short interest, using only already-published settlements.
- Filters: price >= $2 and 20-day dollar volume >= $1M.
- 315 matched treated events across 283 names, against 154,587 control breakouts. The whole-market grouped files include delisted names, so there is no survivorship bias.

## Result (excess = treated return minus the matched-control median, %)
| h | median | mean (t) | win | IS 2020-23 median (n 126) | OOS 2024+ median (n 189) | ex-top-5% mean |
|---|---|---|---|---|---|---|
| 5 | -4.9 | -7.1 (-5.9) | 32% | -2.8 | -6.8 | -6.7 |
| 10 | -8.0 | -8.9 (-5.4) | 34% | -1.2 | -13.6 | -8.6 |
| 20 | -15.6 | -11.9 (-4.6) | 32% | -4.1 | -22.0 | -15.0 |

- The treated stocks do not squeeze. They fall hard while the controls are flat (20-day control median -0.2%).
- The effect sits in low days to cover: <=1 day -16% and 1-3 days -23%, against 3-7 days -2% and >7 days -0%. Joining the list after a breakout marks fails-to-deliver from dilution or offering-driven names, not crowded shorts.
- By year, the 20-day treated median was +3% in 2020 and -7% in 2021, then -15% to -29% from 2022 to 2026. Most of the effect comes from OOS, from 2024 on, when the event count also doubled.
- Price >= $10: 127 events, 20-day median -5.3%, still negative but much smaller.

## Verdict
REFUTED for call spreads, because the sign is the opposite of the idea. The effect is consistent: negative in IS and OOS, and it survives dropping the top 5%. That makes it a **bearish lead** (put spreads, or avoid these names in the swing sleeve). It is weak in 2020-21, and the median treated price is $6.4, so most names are small caps with thin or no options.
Options were not priced: the idea's call spreads go against the effect. The next step for puts:
1. Use the ThetaData expirations list to keep the optionable names (likely those >= $10).
2. Price the ~30-day ATM/-10% put spread at 15:50 on the entry day, at the ask/bid.
3. Re-check IS and OOS on that subset.
