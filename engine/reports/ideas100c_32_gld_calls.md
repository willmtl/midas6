# Idea 32: GLD 0.30-delta calls instead of GLD shares (2026-12-26). Refuted.

Script: `engine/experiments/ideas100c/n32_gld.py`. Baseline: rerun main 60.3 / 2.66 / -12.4 (IS 70.5 / 2.93, OOS 48.1 / 2.29).

## Setup and deviations

- **Funding:** from equity, no margin: e = (1-b) x main + b x sleeve.
- **Contract:** monthly 0.30-delta GLD call.
- **Expiry:** longest 45-60 DTE, median 50. The GLD `chain_eod` data on disk stops at 60 DTE, so the 90 DTE the idea asked
  for would need a ThetaData fetch.
- **Fills:** ask in; bid out on the next month's first session.
- **Quotes:** 16:15 EOD quotes, because there is no GLD 15:50 chain on disk.

## Call legs

- **Sample:** 77 months. Premium 1.2% of spot; spread 2.6% of the ask.
- **IS:** median -66%, hit 24%.
- **OOS:** median -33%, hit 46%, best +428%.

## Results

| sleeve | full | IS | OOS | goal vs baseline |
| --- | --- | --- | --- | --- |
| GLD shares 10% | 55.2 / 2.69 / -10.6 | 63.1 / 2.92 | 45.7 / 2.36 | IS -7.4 CAGR; fail |
| GLD shares 5% | 57.8 / 2.68 / -11.3 | 66.8 / 2.93 | 46.9 / 2.33 | fail |
| GLD calls 1% | 60.2 / 2.54 / -12.4 | 64.0 / 2.62 | 55.4 / 2.42 | IS -6.5 / -0.30; fail |
| GLD calls 1.5% | 59.9 / 2.40 / -13.0 | 60.7 / 2.42 | 59.0 / 2.39 | IS -9.8 / -0.51; fail |
| GLD calls 1.5%, gated by GLD above its 200-day average | 60.5 / 2.47 / -13.0 | 58.7 / 2.41 | 62.9 / 2.55 | IS -11.8 / -0.51, ex-top-10 -1.3 / -0.21; fail |

**Kill rule:** CAGR >= 67 with drawdown <= -11. Not met.

**Verdict:** refuted.
- The OOS gain is the 2024-26 gold rally on a 6-14x levered call position.
- The ex-top-10 test removes it.
- In-sample the calls lose about two thirds of their premium every month.
