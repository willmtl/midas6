# Sharpe-4 check: max-Sharpe upper bound over every stream (2026-12-23, user goal "reach sharpe 4")

Script `engine/experiments/swing_wheel/stack_tangency.py`, raw `stack_tangency.txt`. Streams: stack c3 (half-spread calendar),
sleeve 4% slots 12%/3%, shells, flagship, BTC 20d trend, MR K5 above200 (overlays net of margin), 6 PIT equity factors.
Long-only tangency (max Sharpe) weights; Sharpe ignores leverage.

| fit | all | IS 2020-03..2023 | OOS 2024+ | by year 2020..2026 |
|---|---|---|---|---|
| IS fit | 3.21 | 3.51 | 2.79 | 3.8 3.3 2.8 5.0 1.5 2.7 4.1 |
| walk-forward (refit yearly) | 2021+ 1.46 (2022 refit fails: 0.6) | | 2.79 | |
| hindsight: fit on 2024+ itself | | | **3.30** | |
| hindsight: fit on full period | **3.27** | | | 3.9 3.0 3.1 4.7 1.8 2.8 4.5 |

- **Sharpe 4 is out of reach with these streams under any static weighting, even with perfect hindsight (3.27 full / 3.30 OOS).**
  2024 caps every mix at 1.5-1.8.
- Weights that hold: stack ~0.3, sleeve 0.25-0.4, shells 0.1-0.15, small flagship / factors.
- 4 needs a new stream with Sharpe >= ~2.5 uncorrelated to the stack (screens in stack_new_streams.md, stack_opt_streams.md,
  stack_intraday_streams.md found none among ~90).
