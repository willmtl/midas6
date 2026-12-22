# Sharpe 3 goal: extra streams on the new mix (2026-12-22)

Goal (user): "find the perfect allocation between all our techniques depending on market condition, reach 3 sharpe".
After regime allocation was refuted (stack_regime_alloc.md), tested the most robust streams of the old Sharpe-3 search
(backend/sharpe3.py) on the new mix = stack + 4%-day sleeve + 30% shell shorts (fee 20%). Script `swing_wheel/stack_mix_mr_btc.py`,
raw `stack_mix_mr_btc.txt`. Overlays charged margin on full weight (T-bill + 1.5%). Weights picked on IS 2020-23, judged on OOS 2024+.

| row (CAGR / Sharpe / DD) | all | IS | OOS | by year 2020..2026 Sharpe |
|---|---|---|---|---|
| c0 mix (no calendar) | 40.7/2.64/-7.7 | 2.87 | 2.31 | |
| c0 + MR 0.2 + BTC 0.1 (IS pick) | 47.7/2.74/-8.7 | 3.08 | 2.25 | 3.2 3.3 2.6 4.3 1.1 2.1 3.7 |
| c0 + BTC 0.1 | 46.3/2.77/-8.9 | 3.07 | 2.32 | 3.1 3.1 2.7 4.5 1.2 2.1 3.8 |
| c3 half-spread mix | 42.8/2.67/-8.4 | 2.92 | 2.32 | |
| c3 half + MR 0.2 + BTC 0.1 (IS pick) | 49.9/2.78/-9.2 | 3.13 | 2.26 | 3.4 3.1 2.6 4.5 1.0 2.3 3.4 |
| c0 + QQQ>200d long 0.1 | 42.2/2.61/-8.5 | 2.88 | 2.22 | 2.4 3.0 3.0 4.0 0.9 2.3 3.5 |

- MR K5 above200 corr 0.21, BTC 20d trend 0.06 with the mix. Both lift IS to ~3.1; OOS flat or lower. QQQ>200d long (Sharpe 0.93, corr 0.29) lowers OOS.
- Bottleneck: 2024 (Sharpe 0.9-1.2 in every row): low-VIX grind up, the stack and the shell book both weak.
- **Verdict: Sharpe 3 is not reached out of sample with any allocation of current streams** (regime, vol target, MR, BTC, QQQ trend).
  Fitted IS reaches 3.0-3.15; best honest OOS 2.3 (no calendar) / 2.5 (calendar at mid). Best full period: c0 + BTC 0.1 = 2.77.
- Needed: a stream that earns in low-VIX up years (2024) with corr <= 0.1 and Sharpe >= ~1.5, or calendar fills near mid.
