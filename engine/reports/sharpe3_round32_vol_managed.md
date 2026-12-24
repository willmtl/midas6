## Sharpe-3 round 32: volatility-managed p4 (Moreira-Muir) (2026-12-24) — refuted

Code: `backend/sharpe3_volmanage.py`. Weight = 1 / trailing realized vol (or variance) of the p4 return stream, lagged one day, normalized to its IS median, capped at 3x. Lookbacks 10/21/63 days. IS 2020-03-03..2022, OOS 2023+.

| variant | IS | OOS | OOS without 10 best days |
|---|---|---|---|
| p4 (unscaled) | 2.95 | 2.53 | 2.10 |
| 1/vol 10d | 2.53 | 2.58 | 2.13 |
| 1/var 10d | 2.01 | 2.14 | 1.62 |
| 1/vol 21d | 2.33 | 2.32 | 1.85 |
| 1/var 21d | 2.03 | 1.97 | 1.47 |
| 1/vol 63d | 2.47 | 2.36 | 1.93 |
| 1/var 63d | 2.07 | 2.08 | 1.62 |

Every variant lowers the IS Sharpe, so none would be picked on IS. The one OOS gain (1/vol 10d, +0.05, +0.03 without the 10 best days) is noise next to its −0.42 IS loss. p4's returns are not higher per unit risk in calm stretches: its volatility clusters without the return falling, so scaling down after volatile days cuts good days too (2024 drops from p4's level to ~1.0 in every variant).
Verdict: refuted; p4 stays unscaled. Closes backlog item "15. Volatility-managed stack (Moreira-Muir)".
