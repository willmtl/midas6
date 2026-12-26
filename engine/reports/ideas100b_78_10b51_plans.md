# Idea 78: Rule 10b5-1 plan adoptions (Item 408)

## Verdict: REFUTED

Firms disclosing a Rule 10b5-1 plan adoption (Item 408, 10-Q/10-K, 2023+) vs same-period filers whose only hit is the
"adopted or terminated" negative boilerplate (control, mostly no plan activity). Drift minus SPY from the close after the file date.

- 20 sessions, median: 2023-24 adoption -0.54% vs control -2.53% (+2.0 pt for adopters), but 2025+ adoption -1.71% vs control
  -1.04% (-0.7 pt). The sign flips between halves; hit rates 48% vs 42% then 44% vs 46%.
- 5 sessions: no difference in either half (-0.60 vs -0.76; -0.74 vs -0.67).
- 60 sessions: 2023-24 -3.08% vs -5.27%, 2025+ -4.82% vs -5.05%; tails (p10 / p90) overlap almost fully.
- Per quarter (20 sessions) adopters beat the control in all 6 quarters of 2023-24 but only 4 of 8 quarters from 2025 (lost 2025Q1, 2025Q3, 2026Q1, 2026Q3): the edge did not persist out of sample.
- Means are useless here (control mean +11% from a few micro-cap blowups); medians and tails are the verdict.
- One variant (plain adopt vs control, 3 horizons); no gates tried because there is no consistent sign to gate.
- Caveat: a clean "termination" event set cannot be built from phrase hits (the termination phrase sits inside the boilerplate),
  so the termination side of the idea is untested; it would need parsing of the Item 408 table text per filing.

## Output

```
hits: adopt 2146 filings (2003 with ticker), term-only 22742 (19815 with ticker)
priced: adopt 1869, control 3480
  adopt   x5  2023-24: n 635 med  -0.60% p10 -10.90% p90  +9.39% mean  -0.66% hit 47%
  control x5  2023-24: n 1026 med  -0.76% p10 -10.91% p90 +10.90% mean +11.44% hit 45%
  adopt   x5  2025+: n 1234 med  -0.74% p10 -12.45% p90 +10.93% mean  -0.59% hit 45%
  control x5  2025+: n 2454 med  -0.67% p10 -13.03% p90 +11.45% mean  +0.05% hit 46%
  adopt   x20 2023-24: n 635 med  -0.54% p10 -16.53% p90 +16.24% mean  -0.19% hit 48%
  control x20 2023-24: n 1026 med  -2.53% p10 -19.45% p90 +15.63% mean +10.93% hit 42%
  adopt   x20 2025+: n 1224 med  -1.71% p10 -17.41% p90 +17.45% mean  -0.08% hit 44%
  control x20 2025+: n 2389 med  -1.04% p10 -20.66% p90 +18.89% mean  +9.02% hit 46%
  adopt   x60 2023-24: n 635 med  -3.08% p10 -30.54% p90 +23.20% mean  -2.49% hit 41%
  control x60 2023-24: n 1025 med  -5.27% p10 -32.81% p90 +22.82% mean  +1.93% hit 37%
  adopt   x60 2025+: n 1055 med  -4.82% p10 -31.25% p90 +32.44% mean  -0.40% hit 40%
  control x60 2025+: n 2084 med  -5.05% p10 -38.73% p90 +31.32% mean  -1.20% hit 41%

per quarter, x20 median (adopt vs control, n):
  2023Q3: adopt -3.10% (n  56) vs control -3.38% (n  121)
  2023Q4: adopt +3.08% (n  96) vs control +1.28% (n  130)
  2024Q1: adopt -2.34% (n 108) vs control -2.64% (n  161)
  2024Q2: adopt -3.51% (n 131) vs control -4.87% (n  193)
  2024Q3: adopt +0.15% (n 123) vs control -2.07% (n  203)
  2024Q4: adopt +2.05% (n 121) vs control -1.89% (n  218)
  2025Q1: adopt -3.20% (n 150) vs control -0.95% (n  273)
  2025Q2: adopt -0.60% (n 129) vs control -1.64% (n  288)
  2025Q3: adopt +1.40% (n 133) vs control +1.55% (n  286)
  2025Q4: adopt +1.21% (n 144) vs control +0.13% (n  317)
  2026Q1: adopt -3.60% (n 176) vs control -0.92% (n  308)
  2026Q2: adopt -3.24% (n 155) vs control -3.47% (n  337)
  2026Q3: adopt -3.76% (n 168) vs control -2.40% (n  308)
  2026Q4: adopt +0.29% (n 169) vs control -1.26% (n  272)
```
