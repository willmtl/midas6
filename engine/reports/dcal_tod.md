# D entry cost by time of day (QQQ, 104 Fridays 2022-2026)

Script: `engine/experiments/dcal_tod.py`. Per Friday (D's entry day: the old short expires, the new cycle opens) and time: 1-minute NBBO
of the QQQ chain, strikes at spot x0.974 put / x1.026 call (about 0.15 delta) at the ~7d expiry, same strike at the ~30d expiry.
Cost = 4-leg half-spread / mid debit = what a natural fill gives up vs mid at entry.
Days: every 4th Friday 2022-2023 (13 + 13), every 2nd 2024-2026 (33 + 32 + 38). Holidays dropped.

| Time ET | Median | Mean | p90 | vs 15:50 (median ratio) |
|---|---|---|---|---|
| 09:45 | 1.0% | 2.1% | 2.4% | 0.42 |
| 10:30 | 0.8% | 0.9% | 1.5% | 0.36 |
| 12:00 | 0.8% | 0.8% | 1.2% | 0.32 |
| 14:00 | 0.7% | 0.8% | 1.1% | 0.31 |
| 15:30 | 0.8% | 0.8% | 1.1% | 0.34 |
| 15:50 | 2.4% | 3.6% | 9.0% | 1.00 |

Mean by year (09:45 / 10:30 / 12:00 / 14:00 / 15:30 / 15:50):
- 2022: 1.78 / 1.28 / 0.98 / 0.90 / 0.89 / 8.68
- 2023: 1.18 / 0.82 / 0.72 / 0.70 / 0.75 / 5.77
- 2024: 1.52 / 0.83 / 0.76 / 0.73 / 0.76 / 1.93
- 2025: 3.96 / 0.89 / 0.80 / 0.81 / 0.81 / 2.57
- 2026: 1.24 / 0.93 / 0.85 / 0.84 / 0.94 / 2.36

## Verdict
Confirmed, every year: 10:30-15:30 entry costs ~0.8% of debit, about a third of 15:50. The jump comes in the last 20 minutes
(Friday close, expiring weeklies), not gradually. 09:45 is noisy (mean pulled up by a few wide opens).
- Live overlays already may trade 15:30-16:00 (`overlays_live.py --live` window): run D at 15:30, not later.
- The D backtests (`dcal_liquid.py`, `mag7_dcal.py`, `dcal_keep.py`) priced entries at the 16:15 EOD close (entry median 1.4%, mean 2.9%).
  At 15:30 entry costs ~0.8%: rough gain vs those runs about +0.6% (median) to +2% (mean) of debit per cycle at natural fills.
  Estimate only: cost measured, not a full rerun (the mid at 15:30 differs from the close).
- Exit (old longs sold at expiry Friday) would get the same discount at 15:30, while the expiring shorts carry 30 more minutes of risk.
