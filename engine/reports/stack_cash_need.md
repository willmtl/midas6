
**Stack cash need with the debits counted (2026-12-22): the m2 / big-c rows were understated** (`engine/experiments/stack_cash_need.py`,
`engine/reports/stack_cash_need.txt`). stack_realism's need() counted wheel puts / shares + held-shares put spread widths
only; the monthly 2/8% put spread debit (m) and the calendar debits (c) are cash too. Added m × the open spread's logged
debit and c × 1% (calendar debit; shortcut: every day, upper bound).

| variant | peak need before | + debits | days over cap before | + debits |
|---|---|---|---|---|
| wheel alone | 1.03x | 1.03x | 0.0% | 0.0% |
| c3 a1 m1 (live, all / VIX>13) | 1.16x | 1.20x | 24.9% | 34.8% |
| c4 a1 m2 | 1.16x | 1.22x | 24.9% | 38.1% |
| c5 a1.5 m2 | 1.23x | 1.31x | 34.2% | 43.9% |
| c6 a1.5 m2 | 1.23x | 1.32x | 34.2% | 48.4% |

- Spread debit while open: 1.08% of equity per m. The VIX gate doesn't change need (calendars counted every day).
- Returns are unchanged: the all-in path already pays margin interest on calendar + spread debits on share-held days.
Verdict: confirmed understated. c6 a1.5 m2 borrows on about half the days (peak 1.32x); live sizes 1.20x, 35% of days.
