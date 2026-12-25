# Short-squeeze way in with an earnings catalyst: refuted

**Verdict: refuted.** Earnings are the scheduled surprise that could force shorts to cover. Buying high short-interest or
alarm names around the report, before or after the gap, has no edge that survives walk-forward. Script:
`engine/experiments/squeeze_earn.py`, output `squeeze_earn.txt`.

## Setup
- Events: cached EODHD earnings dates with BeforeMarket / AfterMarket timing, 2020+, close >= $1, 20-session dollar volume >= $1M,
  no split around the trade. Reaction day = report day (before the open) or next session (after the close).
- Pools by the state the day before the reaction: alarm (top-2% squeeze score in the prior 20 sessions) n 874; high short
  interest (SI >= 15% of shares or days to cover >= 5) n 15,594; control n 28,183.
- Entries: buy the close before the report; buy the reaction-day close after a gap >= 5/10/20%; buy the next open after the gap.
  Stops none / -15% / -25%, hold 5 / 10 / 20 sessions. Costs 0.5% round trip >= $5, 1.5% under.

## Results
| pool | walk-forward next-year median (n) | IS-best config | IS median | OOS median |
|---|---|---|---|---|
| alarm | -6.6% (329) | next open after gap >= 10%, 20 sessions | +7.4% | -12.5% |
| high short interest | -1.4% (777) | reaction close after gap >= 20%, no stop, 20 sessions | +1.9% (n 88) | +2.1% (n 122) |
| control | +1.2% | | | |

- Alarm names held through the report lose (20 sessions: IS -1.2%, OOS -5.9%).
- The high short-interest gap >= 20% config holds in both halves (mean ex-top 5%: +0.7% IS, +2.2% OOS), but the same gap bought at the
  next open makes only +0.6% / +1.1%. That is noise for a 20-session hold. Control names with the same gap are about 0 OOS.
  High short interest adds no reliable post-earnings drift, and the effect is not specific to squeezes.

## Takeaway
A scheduled catalyst does not turn squeeze candidates into a tradeable entry. The way in is still unsolved.
