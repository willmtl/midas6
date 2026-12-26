# Oil implied vol (OVX) as a gate for selling USO / XLE puts: refuted (2026-12-26)

Script: `engine/experiments/oil/ovx_puts.py`. Raw output: `oil_ovx_puts.txt`. Data: USO option chains at 15:50, fetched for this
study (`engine/experiments/oil/fetch_uso_1550.py`, `engine/.cache/chain_1550/USO/`, 2020-2026); XLE 15:50 chains 2020-2025 (cached);
FRED OVXCLS.

## Rule (fixed before the run)
- Each week's last session at 15:50: sell the put whose Black-Scholes delta (IV solved from the mid) is closest to 0.25 (0.20 and
  0.30 as robustness), expiration 21-45 days out (closest to 30). Fill at the bid, $0.65 fee, hold to expiry, settle on the
  unadjusted close (split-adjusted strike for XLE's 2025 split). Return per trade = (bid - fee - intrinsic) / strike.
- Gates on prior-close values: richness = OVX / USO 21-session realized vol (> 1.0 / 1.2 / 1.5), OVX level (> 35 / > 45), controls
  (richness <= 1.0, OVX <= 35). USO from 2020-06 (after the 1:8 reverse split). IS = entries through 2023, OOS = 2024+.
- Weekly entries overlap (about 4 open at once), so trades are not independent.

## Result, USO 0.25-delta (per trade, % of strike)

| gate | window | n | median | hit | mean without top 5 | 5% tail | worst |
|---|---|---|---|---|---|---|---|
| always sell | IS | 187 | +1.55% | 90% | +1.10% | -3.47% | -7.87% |
| always sell | OOS | 152 | +1.26% | 86% | +0.66% | -3.44% | -12.57% |
| OVX / realized > 1.2 | IS | 108 | +1.52% | 89% | +0.90% | -4.98% | -7.87% |
| OVX / realized > 1.2 | OOS | 87 | +1.17% | 83% | +0.45% | -3.97% | -8.60% |
| OVX / realized <= 1.0 (control) | IS | 26 | +1.70% | 92% | +1.02% | -1.92% | -7.42% |
| OVX / realized <= 1.0 (control) | OOS | 21 | +1.46% | 95% | +1.06% | +0.61% | -2.67% |
| OVX > 45 | IS | 67 | +2.09% | 96% | +1.68% | +0.18% | -5.33% |
| OVX > 45 | OOS | 51 | +2.12% | 82% | +0.55% | -7.99% | -12.57% |
| OVX <= 35 (control) | OOS | 64 | +1.00% | 81% | +0.28% | -2.64% | -5.14% |

- Richer implied vol vs realized makes it worse, not better: every richness gate has a lower median and a fatter tail than
  always-sell, and the opposite control (implied below realized) is best in both halves (small n).
- High OVX level (> 45) raises the median (+2.1% in both halves) because the premium is bigger, but OOS the tail opens
  (5% tail -8.0%, worst -12.6% in the 2026 spike) and the mean without the top 5 trades falls below always-sell (+0.55% vs +0.66%).
- 0.20 and 0.30 delta: same ranking (richness > 1.2 below always-sell in both halves).
- XLE: always-sell IS mean -0.03% (Covid crash, worst -49%), OOS median +0.82%; richness gate IS mean -0.48%. No help.

## Verdict
**Refuted.** OVX richness does not pick better put sales; OVX level only trades a bigger median for a bigger tail. Plain USO put
selling paid in every year 2020-2026 (yearly median +1.1 to +2.1%), but that is USO's own 2020-2026 rally (buy-hold +27%/yr in
`wheel_uso`), the same beta the USO wheel already showed, not an oil-vol edge.
