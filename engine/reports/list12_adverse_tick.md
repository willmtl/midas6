# One adverse tick on the widest leg: slippage each strategy can absorb (List 12 #4)

Code: `engine/experiments/list12_exec/chain_rules.py` (output `chain_rules.txt` in the run cache). Data: chain_1550 QQQ
2020-2026, settled on the raw close. IS 2020-23, OOS 2024+.

**Test.** One package (one contract per leg) of each live structure, P&L at the mid, no fees: wheel put (7d 0.20),
0.20/0.10 put credit spread (7d), weekly double calendar (0.15 short 7d, long ~30d, closed at the short expiry), monthly
2/8% OTM put spread (~30 DTE, held to expiry). One adverse tick ($0.01) on the widest leg costs $1 per package, so ticks
absorbable = package P&L at mid / $1.

| structure | legs (+closed) | widest leg spread q50 | half-spread all legs q50 | IS P&L q10 / q50 / mean | OOS P&L q10 / q50 / mean |
|---|---|---|---|---|---|
| wheel put | 1 | $0.07 | $3.5 | -138 / +116 / +44 | -283 / +168 / +56 |
| put credit spread | 2 | $0.07 | $5.5 | -179 / +62 / +12 | -355 / +90 / +15 |
| double calendar | 4 (+2) | $0.27 | $43 | -131 / +29 / +30 | -249 / +7.5 / +18 |
| 2/8 put spread (hedge) | 2 | $0.19 | $15.5 | -431 / -314 / +102 | -719 / -458 / -131 |

Ranking by ticks absorbable (median, OOS): wheel put 168, credit spread 90, double calendar 7.5, 2/8 put spread none
(it is a hedge, negative median by design). By mean: wheel 56, calendar 18, credit spread 15.

**Verdict: confirmed ranking; the double calendar is the fragile one.** The wheel put absorbs over 100 ticks of
slippage per contract. The double calendar's OOS median edge ($7.5) is below its own half-spread on four legs ($43) and
would vanish with eight ticks of slippage, matching the earlier finding that it loses at the natural and needs mid
fills on all four legs. The credit spread survives one tick easily but its mean ($15) is thin against the left tail.
