# Reg SHO joiner short as a Sharpe-3 mix sleeve: refuted (2026-12-25)

Lead (things_to_try): Reg SHO threshold-list joiners >= $10 with IBKR fee >= 100% and shares at entry, 20-session short
(backtest median +11%, n 63). Never tested as a sleeve in the mix.
Events from `engine/reports/regsho_lead_deep_rows.csv` (px >= 10, fee0 >= 100, av0 > 0); daily paths by
`EVENTS=regsho python -m engine.experiments.high_fee_short` (grouped panel, short at the first open after the join, real daily fee,
25 bp a side; windows with gaps > 7 days to entry or > 45 days dropped); mix by `SETS=regsho sharpe3_round44b.py`.
Only 31 of the 63 events survive the panel's gap filters (IS <= 2022: 8, OOS: 23).

| version | per-trade median | win | sleeve Sharpe IS / OOS | best mix IS / OOS / no-10-best |
|---|---|---|---|---|
| raw short | +2.7% | 52% | 0.63 / 0.14 | w .4 (IS pick): 3.25 / 2.68 / 2.26; fixed w .3: 3.24 / 2.76 / 2.35 |
| SPY-hedged | +0.8% | 52% | 0.64 / 0.25 | w .4 (IS pick): 3.24 / 2.69 / 2.27; fixed w .3: 3.23 / 2.77 / 2.36 |

Reference (corrected 2026-12-25, `core_candle_calendar_bug.md`): 3.17 / 2.82 / 2.41; every weight lowers OOS and no-10-best. Dropping the 10 best trades turns the sleeve negative (OOS -0.72); entering one session later
drops the mix OOS to 2.47. Only dropping the 10 worst lifts it (3.00 OOS / 2.60), i.e. the squeeze losses decide it.

Verdict: refuted as a mix sleeve: too few trades (about one open at a time), and the squeeze tail cancels the median.
The paper-trade lead stays open as a stand-alone check of borrow and recalls, not as a Sharpe-3 route.
