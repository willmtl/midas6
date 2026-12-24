# Sharpe-3 round 44: short sleeves (de-SPAC shells, ATM-offering shorts at fee >= 10%) (2026-12-24) — ATM short: lead, tail-driven; de-SPAC: refuted

Scripts: `engine/experiments/sharpe3_short_sleeve.py` (daily sleeves from `short_leads_real_borrow.py` events, real IBKR borrow fee each held day,
25 bp a side, equal entry notional, raw and hedged with a long SPY of the same marked notional), `backend/sharpe3_round44.py` (sleeve scaled to
10% IS vol, weight picked on IS from 0.1-1.0), `backend/sharpe3_round44b.py` (robustness). Base = turbulence-gated four-signal portfolio + .5 earnings
yield: IS 3.22 / OOS 2.88 / no-10-best 2.47. SEC full-text search returns HTTP 500 for the live quarter (2026Q4); that quarter is treated as empty.
Report: [sharpe3_round44_short_sleeves](sharpe3_round44_short_sleeves.md).

| sleeve | alone IS | alone OOS | corr | w (IS) | mix IS | mix OOS | no-10-best |
|---|---|---|---|---|---|---|---|
| de-SPAC short raw (194 events) | 0.53 | -0.01 | -0.04 | 0.4 | 3.29 | 2.87 | 2.46 |
| de-SPAC short SPY-hedged | 0.71 | 0.25 | 0.08 | 0.2 | 3.24 | 2.88 | 2.47 |
| de-SPAC short, cover when fee doubles, raw | 0.16 | 0.32 | -0.04 | 0.2 | 3.23 | 2.91 | 2.50 |
| de-SPAC short, cover when fee doubles, SPY-hedged | 0.27 | 0.50 | 0.05 | 0.1 | 3.21 | 2.90 | 2.49 |
| ATM short fee >= 10% raw (817 events) | 0.61 | 0.67 | -0.20 | 0.7 | 3.46 | 3.16 | 2.78 |
| ATM short fee >= 10% SPY-hedged | 0.96 | 1.09 | -0.01 | 0.5 | 3.33 | 3.12 | 2.73 |

ATM short robustness (mix OOS / no-10-best; raw | SPY-hedged): fixed w .3 3.00/2.60 | 2.97/2.56; w 1.0 3.10/2.70 | 3.04/2.64;
+25 bp a side 3.11/2.71 | 3.06/2.66; +75 bp 3.01/2.61 | 2.95/2.55; enter one session later 3.06/2.66 | 3.00/2.60;
drop 10 best events 3.03/2.63 | 3.00/2.60; **drop best 5% of events: sleeve alone OOS -0.13 | 0.02, mix 2.90/2.49 | 2.85/2.43**;
drop 10 worst events 3.28/2.91 | 3.27/2.89. Event return (hedged): median +2.9%, win 61%, worst 5% -35%, best 5% +34.5%; ~6 positions open per day.
Mix by year (hedged, w .5 vs base): 2020 4.31/4.35, 2021 2.61/2.51, 2022 2.92/2.78, 2023 3.90/3.64, 2024 1.21/1.17, 2025 3.32/3.22, 2026 3.96/3.84.

Verdict: de-SPAC shorts refuted (no OOS lift). The ATM-offering short is the first sleeve to take the mix past 3 OOS (3.12-3.16), and it helps in 6 of
7 years and survives +25 bp a side and a one-day-late entry (3.0-3.1). It is not Sharpe 3: the edge sits in the best 5% of events (without them the
sleeve is flat OOS), no-10-best stays 2.6-2.8, and +75 bp a side or a later entry drops it to ~3.0. Names trade $1-10M a day and are hard to borrow
(fee >= 10%), so capacity is small and borrow recalls are not modelled. Next: paper-trade it (fill price, borrow actually located, recalls) before any sizing.

Addendum (same day): auditor-resignation shorts (8-K Item 4.01 resignations, no SPAC/name-change deal, entry >= $5, hold 126 sessions, 266 events)
as a sleeve on the same base. Refuted. Raw: event median -3.4%, alone IS 0.50 / OOS -0.81, IS-picked w .8 drops the mix OOS to 1.34. SPY-hedged:
event median +7.1% but alone OOS 0.02; IS-picked w .2 gives mix OOS 2.77 (below the 2.88 base); without the best 5% events alone OOS -0.38.
ATM + auditor events pooled in one equal-notional sleeve (SPY-hedged): mix OOS 2.83-2.94 across weights, so pooling dilutes the ATM lead
instead of spreading its tail risk. Script `backend/sharpe3_round44b.py` (event sets atm, aud, atm+aud).
