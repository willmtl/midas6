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

## Left-overs: sleeve size by regime, buffered regime, best pieces together

Sleeve slot size by regime (`stack_regime_alloc.py`), IS pick at every regime definition: 12% slots calm, 3% when VIX >= 20 / QQQ < 200d.
c0: 2.64 -> 2.70-2.72 all, OOS 2.31 -> 2.36-2.39. c3 mid: 2.80 -> 2.89, OOS 2.52 -> 2.57. VIX buffer (enter 22, leave 18) for the
stack-size rule: same as without buffer (IS 3.0-3.1, OOS 2.25-2.41). 12% is the grid edge: larger slots not tested (fit risk).

Together: sleeve 12% / 3% by QQQ 200d + BTC 20d trend 0.1 + 30% shells (fee 20%):

| stack | all CAGR / Sharpe / DD | IS | OOS | w/o best 10 days | by year 2020..2026 |
|---|---|---|---|---|---|
| c0 (no calendar) | 47.9 / 2.84 / -8.9 | 3.17 | 2.37 | 2.58 | 3.2 3.4 2.5 4.7 1.2 2.1 4.0 |
| c3 half spread | 50.4 / 2.88 / -9.4 | 3.23 | 2.38 | 2.62 | 3.4 3.2 2.5 4.9 1.1 2.3 3.7 |
| **c3 mid** | **53.0 / 3.01 / -9.3** | 3.31 | 2.57 | 2.76 | 3.6 3.3 2.6 4.9 1.2 2.5 4.0 |

- Sharpe 3.01 full period only with calendars filled at mid and two IS-picked choices (slot regime, BTC weight). OOS 2.57; 2024 still 1.2.
- At realistic calendar fills (half spread) 2.88, OOS 2.38. Sharpe 3 out of sample: not reached.

## New stream: flagship small-cap book (user chose "New strategy search", 2026-12-22)

`engine/.cache/flagship_daily.csv` (survivorship-corrected US/CA small-cap flagship, backend/regime6.py; rows after 2026-12-20 are
outside the window). Alone: 83.1 / 1.67 / -28.3 (IS 1.56, OOS 1.83), by year 2.9 0.6 1.1 1.1 1.4 2.6 1.4. Corr with the mix 0.25-0.26,
2024 0.12-0.14. Overlay margin-charged. Joint grid shells {.2-.5} x flagship {0-.3} x BTC {0-.2}, IS pick, on stack + sleeve 12%/3%:

| stack | IS pick | all CAGR / Sharpe / DD | IS | OOS | w/o best 10 days | by year 2020..2026 |
|---|---|---|---|---|---|---|
| c0 (no calendar) | shells .3 flag .1 BTC .1 | 57.3 / 2.97 / -9.3 | 3.24 | 2.59 | 2.73 | 3.5 3.3 2.6 4.6 1.5 2.4 4.0 |
| **c3 half spread** | shells .3 flag .1 BTC .1 | **60.0 / 3.01 / -9.7** | 3.30 | 2.60 | 2.77 | 3.7 3.2 2.6 4.8 1.4 2.6 3.8 |
| c3 half spread | shells .4 flag .1 BTC .1 | 58.5 / 3.02 / -11.3 | 3.26 | 2.68 | 2.77 | 3.7 3.3 2.5 4.6 1.6 2.6 3.9 |
| c3 mid | shells .3 flag .1 BTC .1 | 62.8 / 3.13 / -9.7 | 3.38 | 2.77 | | |

- Flagship 10% is the first addition that lifts OOS: +0.2 (2.38 -> 2.60 at half spread) and 2024 1.1 -> 1.4-1.6.
- **Sharpe 3 reached on the full period at realistic (half-spread) calendar fills: 3.01, survives removing the best 10 days (2.77).
  OOS alone 2.60-2.68: Sharpe 3 out of sample still not reached.**
- Caveats: flagship is a small-cap book (capacity, -28% DD alone); 3 IS-picked weights; daily rebalance.

## Unfitted allocations (honest OOS check, 2026-12-22)

| stack | inverse-vol gross 1.0 (all / OOS Sharpe) | gross 1.6 | walk-forward grid 2021+ (CAGR / Sharpe / DD) | walk-forward OOS |
|---|---|---|---|---|
| c0 | 2.50 / 2.51 | 2.29 / 2.23 | 54.3 / 2.62 / -14.3 | 2.58 |
| c3 half spread | 2.51 / 2.50 | 2.30 / 2.23 | 55.9 / 2.64 / -14.6 | 2.60 |
| c3 mid | 2.56 / 2.58 | 2.36 / 2.31 | 57.7 / 2.73 / -13.4 | 2.77 |

- Walk-forward (grid refit each January on prior data) gives the same OOS as the IS pick (2.60 at half spread). Picks settle on
  shells .3-.4, flagship .1, BTC .1 from 2023 on, so the allocation is stable, not a lucky IS fit.
- Inverse-vol (no fitting) is IS = OOS (~2.5) but lower: it underweights the core stack.
- **Honest ceiling with current streams: OOS ~2.6 at half-spread fills (2.77 at mid). OOS 3 needs a new uncorrelated stream
  earning in calm up years (2024: 1.4-1.7 in every allocation).**
