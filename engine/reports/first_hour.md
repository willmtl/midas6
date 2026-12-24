# Does the first hour (09:30-10:30) dictate the rest of the day?

`engine/experiments/first_hour.py`, QQQ / SPY 5-minute bars 2017-02..2026-12, 2,487 full sessions.
h1 = 09:30 open -> 10:25 bar close; rest = 10:30 -> 15:55 close.

## Direction: no
| | corr(h1, rest) | same sign | follow h1 sign 10:30->close, 1bp a side |
|---|---|---|---|
| QQQ all | +0.043 | 53.6% | +1.5bp t 0.78 |
| QQQ <2021 / 2021+ | -0.042 / +0.092 | 50.3% / 55.8% | -3.9bp t -1.3 / +5.1bp t 2.1 |
| SPY all | +0.031 | 51.4% | -1.5bp t -0.96 |
| SPY <2021 / 2021+ | -0.036 / +0.076 | 47.7% / 53.9% | -3.7 / +0.1bp |

- Sign flips between halves on both. QQQ 2021+ follow is mostly 2022 (+13.6bp/day); 2023-26 +2.5 to +6.5bp.
  Without the 2% biggest-|P&L| days: QQQ +2.8bp t 1.8, SPY +0.5bp t 0.4. Top 10 days +47%, bottom 10 -46% (QQQ):
  tails cancel, no single-day story.
- Tails: h1 > +1% QQQ n 98 rest +0.07% (t 0.4; <2021 -0.44%, 2021+ +0.38%); h1 < -1% n 97 -0.15% (t -1.1).
  >1.5% moves (n ~20) mean-revert slightly before 2021, follow after: noise.
- Quintiles 2021+: QQQ worst -0.10% rest, best +0.10% (median +0.20%, up 61%); <2021 flat. Weak, recent-only drift,
  in line with Gao et al. intraday momentum results already refuted in RESEARCH_LOG (2026-12-15).

## Range: yes, partly
Day's high or low set in the first hour (random-walk baseline from 78-step simulation: high 25.5%, low 25.5%, either 50.9%):
- QQQ high 36.5%, low 44.4%, either 77.1%
- SPY high 32.2%, low 38.1%, either 68.3%

Stable in both halves. First hour sets one extreme of the day far more often than chance (volatility is front-loaded,
U-shape); the low more than the high (down opens get bought).

## Verdict
First hour does not tell the rest of the day's direction (|corr| < 0.1, sign flips by period, follow trade ~0 after
cost). It does usually mark one end of the day's range: ~3 of 4 QQQ days have their high or low in by 10:30.
Possible use: put-sale timing / strike reference after 10:30 (first-hour low as support); not tested here, see
the 2026-12-21 retest study (first-hour low retest -> close -0.04%, t -1.0).
