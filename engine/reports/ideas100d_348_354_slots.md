# Ideas 348-354: slots, sizing and name rules for the shares leg (2026-12-27)

Source: `engine/reports/new_ideas_2026-12-27.md` (section "slots, sizing, name rules"). Frame: the main strategy (unlevered
idle-capital-to-stack mix, overlays x0.5 after VIX/VIX3M > 1.05), baseline 60.3 / 2.66 / -12.4 (IS 2020-23 70.5 / 2.93, OOS 2024+
48.1 / 2.29, without the top 10 days 49.9 / 2.39). No margin, no shorting. Same harness as 326-338 (`sh.py`, rebuilt base 60.0 / 2.64).

Script `engine/experiments/ideas100d/n348_354.py`, raw output `engine/reports/ideas100d_out/n348_354_raw.txt`.

## Results (deltas IS / OOS / without top 10 days, CAGR / Sharpe, vs baseline)

| idea | rule | trades changed | result | verdict |
|---|---|---|---|---|
| 348 | when all 20 slots are full and a new signal arms, sell the oldest position held > 10 sessions and below entry, take the new one | 6 swaps (43 full-slot arms) | 60.9 / 2.66; vs the same simulator with swaps off: +0.6/+0.03, -0.1/-0.01, +0.3/+0.01 | killed (below the idea's own 30-swap rule). 5 of 6 swaps on 2020-04-02/06 |
| 348b | same, held > 5 sessions | 11 swaps | 61.6 / 2.68; vs swaps off +1.3/+0.05, +0.6/+0.01, +0.9/+0.03 | fragile: positive in all three splits but 11 swaps, mostly the 2020 crash rebound; paper only |
| 349 | expanding median holding time of the name < 8 sessions 1.25x, > 15 sessions 0.75x | 6 | +0.0/-0.00 vs rebuilt base | killed: only 11 trades have >= 3 past trades in the name |
| 350 | name hit rate over 3 years (>= 8 past trades) >= 60% 1.25x / <= 40% 0.75x; frozen-at-2023 and >= 5 trade variants | 0 / 2 | no change | killed / no sample: no name has 8 trades in 3 years |
| 351 | 126-session cooldown after three straight losses in a name | 0 | no change | killed / no sample: no name ever had three straight losses |
| 352 | skip re-entry within 10 sessions after a losing exit in the same name | 1 (2020+) | -0.1/+0.00, +0.0/+0.00, -0.0/+0.00 vs rebuilt base | killed: the one skipped trade made +8.2% |
| 353 | same-day arm count >= 8 -> 1.25x, 1-2 -> 0.833x | 139 | -0.7/-0.10, +0.1/-0.00, -1.1/-0.06; peak use 112% | killed: per trade the crowded days are far better (+17.0% IS, +16.8% OOS vs +7%), but they are the market-wide rebound days when the mix is already loaded; size-up breaks the no-margin cap (112%) and lowers Sharpe; size-up-only variant equals its random control (0/20 seeds pass) |
| 354 | 25 slots while QQQ > 100-day average (22 / 30 variants), 20 otherwise | 0 | no change | killed: the 20 slots only fill in downtrends (2020, 2022); 25 always takes 11 more trades, +0.8 OOS but -0.10 IS Sharpe and 116% peak use (margin) |

## Notes
- Name-history rules (349-352) have no sample: the live leg rarely trades the same name often enough (only 11 of 162 trades
  2020+ have >= 3 earlier trades in the name).
- The swap simulator (348) does not reproduce the rebuilt base exactly with swaps off (60.6 vs 60.0, different refill order), so the
  swap effect is measured against its own swaps-off run.
- Stale-loser swap held > 5 sessions is listed in `docs/ideas100_positive.md` as fragile (11 swaps).
