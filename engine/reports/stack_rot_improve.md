# Improving the QQQ-200d rotation: Down-regime stream and regime definition

Script: `engine/experiments/swing_wheel/stack_rot_improve.py`. Up weights fixed (c3 core .7, shells .3, flagship .1, BTC .1); Down weights re-picked on IS Down days only (core .7/1, shells 0/.2/.3, flagship 0/.1, BTC 0/.1, stream 0/.1/.25/.4). Each stream scaled to 10% vol on IS; weekly 7-DTE QQQ, natural fills, 15:50.

Down-regime stream (QQQ 200d):

| Stream | All CAGR/Sh | IS | OOS | w/o best 10 | Down pick |
|---|---|---|---|---|---|
| put ratio 1x2 1/4% (current) | 58.3/3.20 | 3.52 | 2.74 | 2.96 | shells .2, stream .25 |
| put spread 1x1 1/4% | 57.6/3.19 | 3.52 | 2.73 | 2.95 | shells .2, stream .1 |
| put spread 1x1 2/6% | 57.5/3.18 | 3.52 | 2.73 | 2.95 | shells .2, stream .1 |
| put ratio 1x2 1/3% | 58.4/3.14 | 3.47 | 2.68 | 2.91 | shells .3, stream 0 |
| put ratio 1x2 2/5% | 58.4/3.20 | 3.51 | 2.77 | 2.97 | shells .2, stream .25 |
| short put 4% | 58.4/3.14 | 3.47 | 2.68 | 2.91 | shells .3, stream 0 |

(Stream 0 rows = no Down stream at all: 3.14 / OOS 2.68. The Down stream adds ~+0.06; most of the rotation's gain is dropping flagship/BTC below the 200d.)

Regime definition (put ratio 1x2 1/4%):

| Regime | All CAGR/Sh | IS | OOS | w/o best 10 |
|---|---|---|---|---|
| QQQ 150d | 60.7/3.13 | 3.44 | 2.70 | 2.91 |
| QQQ 200d | 58.3/3.20 | 3.52 | 2.74 | 2.96 |
| QQQ 250d | 57.3/3.17 | 3.53 | 2.68 | 2.94 |
| SPY 150d | 59.2/3.24 | 3.62 | 2.72 | 3.01 |
| SPY 200d | 58.7/3.13 | 3.47 | 2.64 | 2.89 |
| SPY 250d | 57.7/3.09 | 3.39 | 2.66 | 2.84 |

Findings:
- 1x1 put spread 1/4% matches the 1x2 ratio (3.19 vs 3.20, OOS 2.73 vs 2.74) with no naked short below 4%: same return, capped tail. Best risk improvement found.
- 1x2 2/5% OOS 2.77 is +0.03, within noise; not worth a change.
- QQQ 200d sits in a flat neighbourhood (150/250d within 0.07): not a lucky lookback. SPY regimes no better OOS.
