# SOFR persistently above IORB -> KRE put spread (batch 4, idea 4)

Script: `engine/experiments/sofr_iorb_kre.py`. Output: `engine/reports/sofr_iorb_kre.txt`.
Data: FRED SOFR, IOER (to 2021-07-28), IORB (from 2021-07-29). The CSVs were downloaded to `engine/.cache/fred/` because fred.stlouisfed.org times out from the stack. KRE and QQQ are Polygon adjusted daily bars.

## Test
- Signal: SOFR is above the reserve rate on at least 8 of the last 10 business days. Days in the month-end window are not counted: the last 3 and first 2 business days of each month, which covers every quarter-end. SOFR prints the next morning, so the signal is lagged one day.
- Underlying first: KRE's forward 21-day log return, and its residual after removing beta x QQQ (rolling 252-day beta). That residual is the part a QQQ hedge does not cover. Split IS 2018-23 / OOS 2024+, counted per episode.

## Result
| | days | episodes | KRE 21d median | P(KRE < -10%) | resid median | P(resid < -10%) |
|---|---|---|---|---|---|---|
| IS signal | 171 | 4 | +2.27% | 2.3% | +0.05% | 0.6% |
| IS no signal | 1265 | - | +0.03% | 10.4% | -0.94% | 11.1% |
| OOS signal | 56 | 2 | +4.90% | 0.0% | +4.96% | 0.0% |
| OOS no signal | 664 | - | -0.01% | 8.9% | -1.61% | 9.2% |

- There are only 6 episodes: Dec 2018 (twice), Apr-Aug 2019, Sep-Dec 2019 (the repo spike), Oct 2025-Jan 2026, and Mar 2026. KRE's 21-day return after each start: +13.7%, +15.4%, -1.9%, -2.9%, +0.7%, +0.1%. None of them was a bank selloff.
- Every KRE tail on record had SOFR below IORB: the COVID crash in Feb-Mar 2020 (residual -45%) and SVB in Feb-Mar 2023 (residual -37%, spread -10 bp). The bank crises came from losses on the asset side and deposit flight, not from repo funding pressure.

## Verdict
REFUTED at the underlying level, both IS and OOS. With the signal on, KRE's downside risk is lower than without it, so there is no protection to add on top of the QQQ hedge. ThetaData was not fetched.
