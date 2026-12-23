# 5-bar close z-score mean reversion (video 7G8HOUttqIw, "4,360 SPY mean-reversion backtests"), 2026-12-23: REPLICATES, NOT ADOPTED

**Video:** 4,360 mean-reversion configurations on SPY, walk-forward selected, final holdout Nov 2019-Jul 2026.
- After a max-t multiple-testing correction, nothing is significant.
- Strongest lead: daily, long-only, z = (close - mean5) / std5, enter when z < -1, open-to-open execution.
- Holdout: Sh ~0.97, CAGR ~13%, total ~127%; positive at 4x costs and with one extra bar of delay. Adjusted p ~22.7%.

**Our rules (`engine/experiments/zscore5.py`):**
- Signal on the close, trade the next open.
- Exit when z >= 0. This is assumed; the video doesn't state it.
- 1 bp a side. Adjusted daily bars 2000-2026.

**Results (Sharpe; buy & hold in brackets):**

| | all 2000-26 | 2000-19 | IS 2020-23 | OOS 2024+ | DD all | exposure |
|---|---|---|---|---|---|---|
| SPY z5<-1 | 0.62 (0.40) | 0.52 (0.30) | 0.88 (0.54) | 0.98 (0.97) | -24.9% | 41% |
| QQQ z5<-1 | 0.60 (0.41) | 0.48 (0.29) | 1.16 (0.74) | 0.82 (0.86) | -37.6% | 42% |
| IWM z5<-1 | 0.45 (0.40) | 0.42 (0.40) | 0.49 (0.31) | 0.56 (0.55) | -37.4% | 43% |
| SPY one bar later | 0.54 | 0.49 | 0.70 | 0.70 | -31.0% | 41% |

- The video's SPY holdout number replicates: we get OOS Sh 0.98 against the video's 0.97.
- Over 26 years it beats buy & hold's Sharpe at about 40% exposure, but it has no edge over buy & hold in OOS 2024+.
- Neighbours are weaker: z5<-1.5, z10<-1 and z3<-1 run Sh 0.30-0.54 over the full span. The 5/1.0 cell is the best of the ones we tried.
- Tails: on SPY the top 5% of in-trade days carry 202% of total P&L (buy & hold 444%). That is less tail-dependent than holding, but still not a broad body.

**Same file: video 3l5YrQl9mnk's "buy Nasdaq overnight only after a red day".**
- Daily bars, close to next open, 1 bp a side.
- QQQ: Sh 0.49 overall, 2000-19 0.52, IS 0.20, OOS 0.78. Every night: 0.38.
- The red-day filter helps a little, but our overnight work (vwap_overnight_wheel, wheel_overnight) already covers this edge, and better (below VWAP: Sh 0.92).

**Mix test (`zscore5_mix.py`):** 3.02 baseline (OOS 2.61).

| Stream | +0.1 | +0.2 | +0.3 |
|---|---|---|---|
| SPY | 3.00 (OOS 2.56) | 2.97 (2.51) | 2.93 (2.45) |
| QQQ | 3.02 (2.55) | 3.00 (2.49) | 2.95 (2.41) |
| IWM | 2.97 (2.54) | 2.89 (2.46) | 2.80 (2.37) |

- Correlation with the mix is about +0.22. The stream is long the index 40% of days, and the mix is already long-beta.
- **Verdict:** the video's lead replicates as a standalone. It adds nothing to the stack and lowers OOS at every weight. Not adopted.

**Fix in the same commit:** the four `*_mix.py` scripts now use `MYDOC`.
- `stack_gex_all.py` execs `wheel_swing_switch.py`, whose docstring overwrites `__doc__`, and then `DOC`.
- The headers of the three_down, noise_band and zscore5 .txt mix sections were corrected by hand.
