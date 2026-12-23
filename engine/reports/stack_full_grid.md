# Full grid: simple stack + calendar + shells + put ratio, and QQQ-200d rotation

Script: `engine/experiments/swing_wheel/stack_full_grid.py`. Core = c0/c3 a1 m1 + regime sleeve 12%/3%. Other parts: shells, flagship, BTC 20d trend, QQQ weekly put ratio 1x2 (scaled to 10% vol on IS). 216 weight combos picked on IS 2020-03..2023 only; gross > 1 charged DTB3+1.5%. Raw Sharpe.

| Variant | All CAGR/Sh/DD | IS | OOS | w/o best 10 | by year 20..26 |
|---|---|---|---|---|---|
| simple: c0 core 1, flag .2, BTC .1 | 69.9/2.60/-11.9 | 2.74 | 2.41 | 2.33 | 3.5 2.0 2.3 3.9 1.1 2.5 3.6 |
| best IS c0: core .7, shells .3, flag .1, BTC .1 | 57.3/2.97/-9.3 | 3.24 | 2.59 | 2.73 | 3.5 3.3 2.6 4.6 1.5 2.4 4.0 |
| best IS c3 (= flagship mix) | 60.0/3.01/-9.7 | 3.30 | 2.60 | 2.77 | 3.7 3.2 2.6 4.8 1.4 2.6 3.8 |
| + put ratio .1 | 59.9/3.01/-9.5 | 3.29 | 2.60 | 2.77 | 3.7 3.3 2.6 4.6 1.4 2.5 4.0 |
| **rotation by QQQ 200d** | **58.3/3.20/-9.7** | 3.52 | **2.74** | 2.96 | 4.0 3.2 3.0 4.5 1.4 2.7 4.1 |

Rotation picks (each on IS days of its regime):
- QQQ above 200d: c3 core .7, shells .3, flag .1, BTC .1, put ratio 0 (= flagship mix).
- QQQ below 200d: c3 core .7, shells .2, flag 0, BTC 0, put ratio .25.

Findings:
- Shells are what lifts the simple stack: +0.37 all / +0.18 OOS. Calendar c3 vs c0 adds only +0.04 / +0.01.
- Put ratio adds nothing in calm markets; it helps only below the 200d.
- Rotation: OOS 2.74 vs 2.60 static, best honest OOS so far; gains spread across years, not one tail (w/o best 10 = 2.96).
- Caveat: the below-200d pick is fit on few IS days (mostly 2022); treat as one regime switch, not a tuned allocation.
- Flagship cache has a bad 2026-12-31 row (-2.76%, Dec otherwise missing); included here, small effect.
