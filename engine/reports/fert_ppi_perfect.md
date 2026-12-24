# Fertilizer momentum after the producer price index release: perfected, verdict refute (2026-12-24)

Lead: List 12 #101 (`ntr_ppi.md`, RESEARCH_LOG "fertilizer signal kept as a forward lead").
Script: `engine/experiments/fert_ppi_perfect.py`. Raw output: `fert_ppi_perfect.txt`.

## Setup
- Signal: k-month change in log nitrogen fertilizer producer price index (FRED PCU325311325311). Either past-only
  terciles over 60 months (long the top tercile, short the bottom) or the sign of the change.
- Entry: close of the first session on/after the 20th of the month after the index month. Hold 10 sessions or until the
  next monthly entry.
- Costs: 10 bp a side (12 bp with the SPY hedge). A short pays a 3%/yr dividend carry, because bars are split-adjusted only.
- Grid: 288 variants = k {1,3,6} x signal {tercile, sign} x hold {10d, month} x side {both, short, long} x instrument
  {NTR, CF, MOS, equal-weight basket} x {raw, minus SPY}.
- Variants were picked on in-sample 2020-23 Sharpe only. Out-of-sample 2024+ was untouched. 2008-19 is an older
  out-of-sample; NTR covers only 2018-19 there.

## Results
- OOS Sharpe > 0 in 49% of all variants (a coin flip). Among the IS top 20: 80% OOS-positive, but only 30% positive in 2008-19.
- Plateaus, as median Sharpe IS | OOS | 2008-19:
  - k3 +0.56 | +0.11 | -0.26
  - month hold beats 10d (OOS +0.11 vs -0.22)
  - long side +0.58 | +0.17 | -0.16; short side +0.15 | -0.25 | -0.27. The short side is the weakest, which contradicts
    the earlier "short side carries it".
  - raw beats minus SPY OOS (+0.16 vs -0.17)
  - NTR is the only instrument not negative in 2008-19 (+0.02)

| rule | 2008-19 | IS 2020-23 | OOS 2024+ | OOS trades: sum / ex-top5 / ex-top10% |
|---|---|---|---|---|
| original: k3 tercile, month hold, both sides, NTR | +0.3% / 0.08 / -23.7% | 21.3% / 0.71 / -43.8% | 6.6% / 0.37 / -28.1% | +34.8 / -10.1 / +11.4 pt |
| IS best both: k6 sign, month, NTR minus SPY | - | 39.4% / 1.15 / -27.7% | -1.8% / 0.10 / -36.5% | -7.7 / -52.4 pt |
| IS best long: k3 sign, month, MOS | -16.3% / -0.27 / -93.8% | 45.3% / 1.16 | 0.3% / 0.17 / -40.9% | ex-top5 -45.4 pt |
| IS best short | - | - | 4.4% / 0.41 / -17.4% (8 trades) | ex-top5 -12.3 pt |

(CAGR / Sharpe / maxDD of the 1x daily book.) In sample, the original rule's trades sum to +92.5 pt, -36.8 without the
top 5 and -23.4 without the top 10%.

Mix into the live stack (A+3D take 4x, wait; base OOS 42.5 / 2.17 / -9.2):
- Original rule at 5% / 10% / 20%: OOS 43.3/2.18/-9.0, 44.0/2.19/-8.9, 45.3/2.16/-10.1. The all-period Sharpe of
  2.42-2.46 comes mostly from IS.
- IS-best long: OOS Sharpe drops to 2.14 / 2.10 / 1.98.

## Verdict: refute (no adoption)
- Every IS winner loses its OOS profit once its top 5 trades are removed.
- 2008-19 is flat to negative.
- The OOS positive share is 49%.
- The best mix gain is +0.02 OOS Sharpe and comes from one or two cycles.
- Only the original rule stays on the forward paper watch, at 5% at most: k3 tercile, month hold, both sides, NTR, entry
  at the close of the first session on/after the 20th. Do not trade it.
- Blocked: options on NTR/CF/MOS are not in the cached chain store, so there is no option form. No fetch was made.
