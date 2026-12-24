# Pricing the stack's two QQQ downside books together, and redesigning H width only where protection duplicates (2026-12-23)

Script: `engine/experiments/swing_wheel/stack_hedge_pair.py` (needs `stack_orders_dump.py` first). Rows: `stack_hedge_pair.txt`.

## Setup
- The live stack 'A+3D take 4x, wait' has one explicit hedge: H, a monthly 2%/8% OTM put spread (1x notional, re-bought after +3%, take profit at 4x).
- The other put protection held is D's long ~30d puts (3x weekly double calendar).
- The live stack has no dcal3_protect put and no guard.
- Every open leg on every session is repriced at an instant -3/-5/-10% gap, using its own IV from the close mid. The book is wheel short put, A spread, held shares, H and D.
- No vol-up is applied, so put gains are a floor.

## Combined gap P&L, % of equity (median / 5th pct / worst)
| gap | H | D long puts alone | D net (with its short 7d legs) | H+D | whole book |
|---|---|---|---|---|---|
| -3% | +0.85 / +0.26 / 0 | +1.39 / 0 / 0 | -0.25 / -0.99 / -2.09 | +0.58 / -0.22 / -1.96 | -1.66 / -4.13 / -9.20 |
| -5% | +1.57 / +0.33 / 0 | +2.70 / 0 / 0 | -0.62 / -1.94 / -2.96 | +0.87 / -0.39 / -2.59 | -3.20 / -8.06 / -14.61 |
| -10% | +3.40 / +0.41 / 0 | +7.40 / 0 / 0 | -2.08 / -2.99 / -4.76 | +1.30 / -0.54 / -3.13 | -7.26 / -16.51 / -22.45 |

- D is not a second hedge. Its long 30d puts gain, but the short 7d legs at the same strike lose more. D net gains at a -5% gap on only 3% of sessions and at -10% on none.
- H is the only real protection: positive on 95% of sessions, absent 5% (between a take-profit and the next buy).
- The two books do not duplicate. H+D is about half of H alone at -10%.

## Redesign: change H width only when D already protects (same premium)
- H buy days where D gains at -5%: 13 of 161 (IS 8, OOS 5).
- On those days, buy a different width with the same debit (contracts x old debit / new debit). Annual premium matches within $200.

| variant | full | IS 2020-23 | OOS 2024+ | worst gap hole vs current (-3 / -5 / -10%) |
|---|---|---|---|---|
| current (this run's tot) | 46.22 / 2.34 / -10.95 | 48.48 / 2.47 / -8.24 | 43.35 / 2.17 / -10.95 | |
| narrow 2%/5% | 46.40 / 2.35 / -10.95 | 48.57 / 2.48 / -8.24 | 43.63 / 2.18 / -10.95 | -0.41 / -0.78 / **-1.10**% of equity |
| wide 2%/12% | 46.01 / 2.33 / -10.95 | 48.22 / 2.47 / -8.24 | 43.21 / 2.17 / -10.95 | -0.28 / -0.35 / -0.38% |

- Narrow: +0.81pt summed (IS +0.24, OOS +0.57). The top 1% of days carry +0.53, so the gain is mostly a few days.
  - It leaves a hole at a -10% gap: up to -1.10% of equity worse, in both IS and OOS, on 8% of sessions.
  - The worst-case book loss is unchanged (-22.45%).
- Wide: -0.99pt summed, the same sign in both halves, with almost no hole.

## Verdict
REFUTED / no change.
- D is not protection at any gap (it loses -0.25 / -0.62 / -2.08% median at -3/-5/-10%). Real "duplication" is rare (13 of 161 buys, by the loose definition that D gains at -5%).
- The narrow redesign's +0.18 CAGR is within noise, carried by a few days, and opens a -1.1% hole at -10% gaps.
- Keep H at 2%/8% every month.
- Side finding: the book's worst instant gap loss is -9.2 / -14.6 / -22.5% of equity at -3/-5/-10%, driven by A + wheel + held shares. H offsets a median of only 0.85-3.4% of it.

Note: the "current" row comes from ttt_stack_legs `tot` (46.22 CAGR), which differs from stack_equity.csv (44.84) by normalization. Only the differences between rows are used.
