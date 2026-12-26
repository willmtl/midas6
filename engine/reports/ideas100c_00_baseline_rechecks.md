# Ideas batch 2026-12-26b, part c: baseline and lead rechecks (2026-12-26)

Scripts: `engine/experiments/ideas100c/bh.py` (harness), `n_crypto.py` (rechecks). Output: Docker, `deck-stack exec backend`.

## Baseline: main strategy on the rerun live stack

The main strategy is the unlevered idle-capital-to-stack mix. Its stack stream is swapped for the rerun live stack
(`engine/.cache/studies/n0102_stack_base.csv`, column `A+3D take 4x, wait`), using the same swap as ideas100b
`n01_02_stack.py`. Weights are fixed at the main weights:

| leg | weight |
| --- | --- |
| shares | 72% |
| buyback | 22% |
| bull call | 4% |
| BTC sleeve gated | 12% |
| BTC sleeve | 18% |
| BTC capitulation | 40% |

**Numbers differ from the brief.** The brief gave 63.2 / 2.77 / -13.0 (IS 75.0 / 2.95, OOS 49.2 / 2.51). Those numbers
came from a stale `engine/.cache/swing_entry/combo_longonly3_S.parquet` with zero T-bill returns, which fails the
script's own bills assertion. The rotation-8ca-2c95 worktree still has that stale file (2023 bill sum -0.0013 vs
0.050). It was regenerated here with `engine.experiments.swing_wheel.combo_longonly3`. The other inputs (btc_legs,
combo_all_X, swing entry) are identical to 8ca. Corrected numbers:

| series | full CAGR / Sharpe / DD | IS 2020-23 | OOS 2024+ | ex best 10 days |
| --- | --- | --- | --- | --- |
| main on the logged stack | 64.7 / 2.89 / -11.9 | 73.0 / 3.10 | 54.7 / 2.60 | |
| **rerun main, main weights (baseline)** | **60.3 / 2.66 / -12.4** | **70.5 / 2.93** | **48.1 / 2.29** | 49.9 / 2.39 |
| rerun main, refit (IS Sharpe >= 2.926) | 61.1 / 2.66 / -12.6 | 72.0 / 2.93 | 48.0 / 2.27 | 50.3 / 2.39 |
| rerun stack alone (excess Sharpe) | 37.0 / 1.75 | 41.9 / 2.00 | 31.0 / 1.41 | Sharpe 1.36 |

**Goal test** (`judge`), against the baseline:
- CAGR and Sharpe both higher in IS 2020-23.
- CAGR and Sharpe both higher in OOS 2024+.
- Still both higher after dropping each series' own 10 best days.
- Gross use at most 1.0 (no margin).

## Recheck 1: IBIT 0.20-delta weekly covered call on the BTC sleeve legs

- **Calls:** 19 per leg (2024-11..2026-10), 11 bought back. Median +48 bp per call, 95% hit, worst -55 bp.
- **Main weights:** 60.9 / 2.68 / -12.4. OOS 49.3 / 2.34 (+1.1 CAGR, +0.05 Sharpe). Ex-top-10 +0.5 / +0.02.
- **IS:** a tie, because IBIT options start 2024-11.
- **Refit:** 61.7 / 2.68, OOS +1.3 / +0.06.
- **Verdict:** still positive wherever it can trade, with a smaller gain than first logged (+1.1 OOS CAGR, not +1.5).
  Formally it fails the goal only because IS is a tie. Keep it.

## Recheck 2: Cal-Maine (CALM) 12% while the BLS egg price 3-month change is above +20%

- **Activity:** active 16% of days (13% IS, 20% OOS).
- **12%, main weights:** 60.9 / 2.70 / -11.6.
  - IS -0.1 CAGR / +0.01 Sharpe.
  - OOS 49.4 / 2.37 (+1.3 / +0.08).
  - Ex-top-10 +0.7 / +0.04.
  - Max gross use 110%.
- **6%, main weights:** +0.6 OOS, gross use 104%.
- **Refit (gross use 94%):** fails everywhere (OOS -0.6 / -0.01).
- **Verdict:** the gain needs margin. Funded from inside the mix it vanishes, so it does not meet the no-margin goal.
  It stays a lead only if margin is acceptable.
