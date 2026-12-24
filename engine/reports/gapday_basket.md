# Gap-day repricing of the whole basket (List 7 #1, 2026-12-23)

Script `engine/experiments/gapday/gapday_basket.py` (fetch mode: ThetaData `chain_5m` for every leg on every gap day),
raw `gapday_basket.txt`, per-day CSV `gapday_basket_rows.csv`. Prior: `stack_hedge_pair.md`, which assumed fixed IV and
instant gaps.

**Setup.**
- Gap days: QQQ open at least -1.5% below the prior close, from 2020-03. 83 days, 81 priced; 448 legs, 8 quotes missing.
- Every stack leg open at the prior close (H monthly 2/8% put spread, D weekly double calendar, A held-shares put spread,
  wheel 7d puts) is repriced from the prior 15:50 NBBO to the real 09:35 NBBO.
  - act = mid to mid.
  - mod = the old model: same IV at the actual 09:35 spot.
  - exit = closing at the open (longs at the bid, shorts at the ask).
- Held QQQ shares and the swing sleeve (12% slots, max 4) move by their actual gap.
- All figures are % of equity.

| sum over 81 gap days, pt | all | IS 2020-23 | OOS 2024+ | worst day |
|---|---|---|---|---|
| H, actual | +41.3 | +22.7 | +18.6 | 0.0 |
| H, same-IV model | +44.1 | +24.3 | +19.8 | |
| H, exit at the open | +32.0 | +16.5 | +15.6 | -1.9 |
| wheel, actual | -19.7 | -10.7 | -9.0 | -3.2 |
| D, actual / exit | +2.5 / -3.1 | | | |
| held QQQ shares | -66.4 | -38.3 | -28.1 | -3.6 |
| swing sleeve | -22.9 | -13.4 | -9.5 | -2.9 |
| **book, actual** | **-69.0** | -39.2 | -29.8 | **-4.3** (2025-04-07) |
| book, exit at the open | -86.1 | -51.0 | -35.1 | -6.0 (2020-03-18) |

- **The monthly hedge does not cover the wheel and the swing sleeve on gap days.** On the 50 days when the rest of the book
  lost more than 0.5%, H covered a median **24%** of the loss, IS and OOS alike. H held no spread on 7 of 81 days
  (2022-02-24, 2020-04-01, 2020-03-27 and others), which were the worst uncovered days.
  - The loss is mostly held QQQ shares after assignment (-66 pt), which H was never sized for. The wheel puts (-20) and
    the swing sleeve (-23) come next.
  - Days the gap cut deepest: 2025-04-07 (-4.3%: wheel -3.2, swing -1.7, H +0.6), 2020-04-01 (-3.9%, no H), 2022-10-13 (-3.8%).
- **The fixed-IV assumption was nearly right at the open.** Actual minus model: book sum -7.3 pt over 81 days (median
  -0.03 pt, worst day -0.77). For H: -2.8 pt; the same-IV model overstates H by about 6%.
  - On gaps of -3% or worse (n 12): book -15.7 actual vs -12.8 model; H +10.0 vs +11.3.
  - Short-dated wings carry most of the vol jump: ≤10d puts more than 6% OTM +10.6 vol pts, ≤10d calls +14.6.
  - Longer tenors move about +1 vol pt.
  - Spreads on far OTM short-dated puts narrow (28.6% → 18.2% of mid), while calls widen.
- **Cashing the hedge at the open costs a quarter of it.** H exit +32.0 vs mid +41.3; D turns from +2.5 to -3.1 at bid/ask.
- **Every-session instant gaps redone with the fitted vol shift vs same IV.**

  | instant gap | book median | book worst | H median | change vs same IV |
  |---|---|---|---|---|
  | -3% | -2.13% | -8.8% | +0.91 | median -0.12, worst day -2.3 |
  | -5% | -4.02% | -13.9% | +1.61 | median -0.18, worst day -3.7 |
  | -10% | -9.0% | -22.2% | +3.17 | median -0.18, worst day -6.6 |

  The stack_hedge_pair.md conclusions stand, slightly worse in the median.

**Verdict.** Historical IV/skew/spread changes do not break the old model. The real gap is coverage: H covers about a
quarter of the gap loss, and none of it on the 7 days without an open spread. A hedge sized to cover the
shares + wheel + swing exposure would have to be about 4x H, and it has to be in place on every session.
