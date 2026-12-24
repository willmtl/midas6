# Bond-market holidays: short-dated index option pricing vs matched days (List 12 idea 28)

Script: `engine/experiments/bond_holiday_options.py`; raw output: `bond_holiday_options.txt`.

**Question.** On SIFMA full-close days (Columbus Day, Veterans Day: Treasuries closed, equities open) are short-dated
QQQ/SPY options priced differently, and does the next session move more or less than implied?

**Method.**
- Events: 14 holidays, 2020-2026.
- Controls: the same weekday 1-4 weeks before and after each holiday, other holidays excluded; the holiday is compared
  with the median of its matched days.
- Implied move: nearest-expiry ATM straddle at 15:50, converted to a per-session move as
  straddle / spot / sqrt(sessions) × sqrt(pi/2).
- Realized move: the next session's absolute close-to-close return.
- Also the 7-day 3% OTM put (the wheel's strike area): price and spread.

**Results.**

| | n | implied gap vs matched (holiday higher) | realized/implied: holiday vs matched | 7d 3% put, % of spot: holiday vs matched |
|---|---|---|---|---|
| QQQ IS | 8 | -0.075 pt (1/8) | 0.39 vs 0.68 | 0.307 vs 0.287 |
| QQQ OOS | 6 | -0.130 pt (1/6) | 0.34 vs 0.69 | 0.159 vs 0.255 |
| SPY IS | 8 | -0.062 pt (3/8) | 0.59 vs 0.63 | |
| SPY OOS | 6 | -0.092 pt (1/6) | 0.32 vs 0.55 | |

- QQQ put spread: 8.1% on holidays vs 6.7% on matched days, IS.
- Tails: a QQQ straddle seller lost only on 2021-11-11 and 2024-10-14. The biggest holiday next-session QQQ moves were
  1.37% (2022-10-10) and 1.34% (2024-10-14).

**Verdict.** Note only; not adopted.
- Holidays imply a slightly smaller next-session move, and the realized move comes in smaller still. The pattern holds
  both IS and OOS.
- There are about 2 events a year (14 in total), and the wheel already sells weekly without regard to the day. Too thin
  to add a rule.
