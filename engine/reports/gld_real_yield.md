# GLD on real vs nominal yields (List 10 #6)

Script: `engine/experiments/gld_real_yield.py`; output `gld_real_yield.txt`.

## Data
- FRED DFII10, T10YIE, DGS10 and DFF were fetched into `engine/.cache/fred`; DTWEXBGS was already on disk.
- Note: GLD bars on disk only start around 2019, so the "pre" period is almost empty.

## Rules
- Signals use 5-session changes. Entry is at the close of d+1. Events are de-overlapped.
- decomp: real yield <= -10bp and |nominal| <= 5bp.
- nominal: nominal <= -10bp.
- Dollar control: hedge with beta x dollar, and split the events by the dollar's move before entry. OLS check on dReal, dBE and dUSD.

## Result (shares, log %)
- decomp never overlaps the nominal rule, so decomp_only is the same as decomp.
- decomp, 10d hold:
  - IS: n16, median +0.82, win 50%, sum +10.4, ex-top +1.4.
  - OOS: n3, median +0.69.
  - All-days baseline: median IS +0.17, OOS +0.82.
- decomp, 21d hold:
  - IS: n12, median +0.68, ex-top +5.7, dollar-hedged median +2.50.
  - OOS: n3, median +5.66.
- nominal, 21d hold:
  - IS: n28, median -0.67, ex-top -9.7.
  - OOS: n22, median +2.23, ex-top +15.5.
  - The sign flips between IS and OOS.
- nominal, 10d hold:
  - IS: n41, ex-top -11.1.
  - OOS: n30, ex-top -11.6.
  - Both periods are driven by the top events.
- OLS coefficient on dReal: IS -0.34, OOS -2.66 (pre period +3.80, few rows). The coefficient on dUSD flips sign (IS +18.7, OOS -8.1).

## Verdict
Inconclusive to refuted. The decomposition has only 3 OOS events. The simple falling-rate rule is unstable and driven by its top events. The decomposition does not clearly add anything after the dollar control.

Call spreads were not priced, because the share gate failed. To unblock: load GLD history from 2006 (or use futures) to get more decomp events.
