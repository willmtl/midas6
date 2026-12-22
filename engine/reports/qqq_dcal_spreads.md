# QQQ weekly double calendar D: real leg spreads (2026-12-14..18)

Script: `engine/experiments/qqq_dcal_spreads.py` (ThetaData EOD QQQ chain; strike nearest spot x0.974 put / x1.026 call, same strike in ~7d and ~30d expiry).

| Day | Put legs 7d / 30d | Call legs 7d / 30d | Debit | Half-spread, 4 legs, % debit | Round trip at natural |
|---|---|---|---|---|---|
| 12-14 | 615: 4.84/5.04, 13.72/13.98 | 650: 3.69/3.84, 13.35/13.51 | 18.58 | 2.1% | 4.1% |
| 12-15 | 610: 5.11/5.24, 13.95/14.15 | 645: 3.44/3.57, 12.61/12.75 | 18.05 | 1.7% | 3.3% |
| 12-16 | 620: 4.42/4.57, 12.57/12.77 | 655: 3.66/3.78, 12.70/12.92 | 17.27 | 2.0% | 4.0% |
| 12-17 | 645: 3.22/3.37, 10.72/11.00 | 680: 2.46/2.63, 10.69/11.00 | 15.86 | 2.9% | 5.7% |
| 12-18 | 660: 1.34/1.56, 8.71/8.85 | 695: 0.56/0.61, 7.34/7.68 | 14.26 | 2.6% | 5.3% |

Leg spreads $0.05-0.34 (short 7d legs $0.05-0.22, long 30d legs $0.14-0.34). Mean round trip at natural 4.5% of debit.

Verdict: QQQ legs are liquid, but D's edge at mid is +3.41% of debit per week (`dcal_keep.py`).
- Fill at bid/ask both ways (natural): about 3.41 - 4.5 = -1.1%/week. Loses.
- Fill at half the spread: about 3.41 - 2.2 = +1.2%/week.
- Fill at mid: +3.41%/week.
The backtest's 25%-fill result (+1.70) implies ~6.8% round trip at natural, wider than today's 4.5%, so historical spreads were wider; today's spreads make realistic fills slightly better than the backtest suggests.
Caveats: EOD quotes on one week only; the 7d short often expires near worthless, so its close spread is often not paid (cost lower than shown).
Rule: D is only worth running with patient limits near mid (`--reach` steps, not marketable orders).
