# Zero-bid long wings: keep the wing vs close the package (List 12 #9)

Code: `engine/experiments/list12_exec/chain_rules.py`. Data: chain_1550 QQQ 2020-2026, settled on the raw close.

**Test.** A long wing with bid 0 can only be sold for $0 plus a fee, so closing the package means buying back the short
leg and giving the wing away; keeping means buying back the short leg alone and letting the wing settle. Measured on
every OTM QQQ put with bid 0 and ask > 0, 1-30 DTE (what keeping is worth), and how often the 0.20/0.10 put credit
spread's long wing goes zero-bid during its life.

80,581 zero-bid quotes on 1624 days; median ask $1, median 15.3% OTM. Pay anything at expiry: 0.01% of quotes.

| settlement value of a kept zero-bid put, $ per contract | n | q50 | q90 | win | mean |
|---|---|---|---|---|---|
| IS | 51,214 | 0 | 0 | 0.010% | $0.03 |
| OOS | 29,367 | 0 | 0 | 0.003% | $0.00 |

Mean payoff $0.02 vs mean ask $12.75 vs the $0.65 fee saved by not closing. The credit spread's long wing is zero-bid on
some later day before expiry in 15.2% of 1746 spreads.

**Verdict: keep the wing, for the fee, not the lottery.** Keeping saves $0.65 per contract and costs nothing; the
residual payoff is nil (the ask overprices it about 600x). No exercise risk on a long OTM wing. Only reason to close:
a broker that requires the package closed together, or margin on the naked short if the wing were sold first (never
sell the wing first).
