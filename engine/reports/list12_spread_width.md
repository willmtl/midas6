# Wider spreads, fewer contracts at the same max dollar loss (List 12 #7)

Code: `engine/experiments/list12_exec/chain_rules.py`. Data: chain_1550 QQQ 2020-2026, settled on the raw close.

**Test.** Monthly debit put spread (the hedge), long ~2% OTM, short 5 / 8 / 11 / 15% OTM, ~30 DTE, $2,000 debit budget at
the natural (same max loss), whole contracts, $0.65 per contract; held to settlement vs closed at the natural 5 sessions
before expiry. 83 months (IS 48, OOS 35).

| short leg | contracts q50 | opening fees q50 | max payoff q50 | close cost vs mid q50 | settle IS q50 / q90 | settle OOS q50 / q90 | QQQ down > 5% months, IS q50 (n 12) |
|---|---|---|---|---|---|---|---|
| 5% | 6 | $7.8 | $7,350 | $25 | -1,799 / +4,942 | -1,787 / +3,737 | +4,642 |
| 8% | 4 | $5.2 | $9,000 | $14 | -1,723 / +5,718 | -1,714 / +2,484 | +5,643 |
| 11% | 3 | $3.9 | $11,250 | $12 | -1,689 / +5,509 | -1,673 / +1,064 | +5,102 |
| 15% | 3 | $3.9 | $14,250 | $9 | -1,613 / +4,045 | -1,599 / +912 | +3,721 |

Closing 5 sessions early lifts the median (IS about -1,450 to -1,510 for every width) and cuts the upside.

**Verdict: refuted.** Fewer, wider spreads save $2-4 of fees and $5-16 of closing cost per month, noise next to the
payoff. What changes is the shape: the 8% short (the live width) pays most in IS down months; wider shorts only pay
more in crashes deeper than the sample's down months and pay less OOS (q90 +912 at 15% vs +2,484 at 8%). OOS has only 4
down months, so the down-month comparison is IS-only. Keep 2/8.
