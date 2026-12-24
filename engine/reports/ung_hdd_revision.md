# UNG after winter heating-demand forecast revisions (2026-12-23): refuted

Script: `engine/experiments/ung_hdd_revision.py`. Raw output: `engine/reports/ung_hdd_revision.txt`.

## Data

**Forecasts, as issued at the time.** Open-Meteo previous-runs API, GFS (`gfs_seamless`), 2 m temperature at lead 1–7 days.
- Archived from 2021-04. ECMWF, GEM and ICON are archived only from 2024, so a test using those models would have no in-sample period.
- 12 gas-heating metros, weighted by population: NYC, CHI, BOS, PHL, DET, MSP, CMH, PIT, DCA, ATL, DFW, MKE.
- Cached in `engine/.cache/openmeteo/prev_gfs/`.

**Revision on day d** = sum over target days d+1..d+6 of the HDD issued on d minus the HDD issued on d-1, using a 65 °F base.
- One revision sd is 4.9 HDD over the 6 days; |rev| p90 is 8.1.
- Day d's last GFS run (18z) is published around 17:30–18:30 ET. So the first tradable entry is the next open.

**Sessions.** Winter only (Nov–Mar): 533 sessions, 252 in-sample (winters 2021/22, 2022/23, Nov–Dec 2023) and 281 out-of-sample (2024+).

## Results

Columns are UNG returns, colder quintile minus warmer quintile, means after dropping the top 5% |ret|. Correlation t-stats are daily; `drift5` windows overlap, so its t is overstated.

| window | IS hi-lo | IS corr (t) | OOS hi-lo | OOS corr (t) |
|---|---|---|---|---|
| same day c(d-1)→c(d) (the 00z/06z/12z runs are already public during the day) | +1.75% | +0.11 (1.7) | +0.02% | +0.10 (1.7) |
| next open→close (tradable) | -0.03% | +0.08 (1.3) | -0.14% | -0.00 (0.0) |
| close d→close d+1 | +1.06% | +0.10 (1.6) | -0.09% | +0.00 (0.0) |
| close d+1→close d+6 | +0.59% | +0.05 (0.8) | +2.44% | +0.06 (1.0) |

- The only association is on the same day: UNG moves with the forecast while the forecast is coming in.
- The tradable window (next open to close) is zero in both halves.
- The 5-day drift is not significant in either half. Its sign is also unstable: both quintiles fell in-sample, a sign of the contango and roll drag.

## Verdict

Refuted. The weather revision is priced while it is published. Nothing is left from the next open, so no ThetaData fetch was needed.

**Limits:**
- GFS deterministic only. The gas market also trades the ECMWF and GEFS ensembles, which have no free archive before 2024.
- City weights are a proxy for gas-weighted HDD. NOAA CPC's gas-weighted degree-day forecasts are not archived in a free, at-the-time form.
