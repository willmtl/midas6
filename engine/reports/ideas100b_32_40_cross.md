# New ideas 32-40: cross-asset signals inside the main strategy (2026-12-26)

Baseline is the main strategy (mix_sweep, unlevered idle-capital-to-stack mix): **67.3% CAGR / 2.97 Sharpe / -12.5% DD**,
IS 2020-23 77.4% / 3.10, OOS 2024+ 55.3% / 2.80, ex best 10 days 55.0% / 2.71. Stack alone 42.1% / 2.56 / -11.0%.
Gates cost 20 bp per unit change of stack exposure (a 2 bp line is shown as a check). "Main weights" keeps the main
strategy's overlay weights; "refit" re-picks them (max CAGR subject to IS Sharpe >= 3.1). Every signal is known at the
US close or earlier and is applied from the next session.

**Summary: no adoption. 0 POSITIVE, 0 NEAR-MISS, 9 REFUTED.** Every stack-cut gate costs CAGR and OOS Sharpe. The
stack does *better* after most of these "stress" signals (EUFN, JGB, Asia FX), because it is short premium that gets
paid more after a scare. The two QQQ overlays (SMH/IGV tilt, TIC, BTC breakout) get zero or 2% weight in the refit.

| # | idea | best variant tried | full CAGR / Sharpe / DD | OOS CAGR / Sharpe | ex best 10 days | verdict |
|---|------|--------------------|-------------------------|-------------------|-----------------|---------|
| 32 | OVX 5-day jump | 95th pct, stack 50% 5 sessions (main weights) | 65.6 / 2.96 / -12.5 | 53.3 / 2.77 | 53.6 / 2.70 | REFUTED (3 variants) |
| 33 | GVZ up while VXN flat | stack 50% 5 sessions (main weights) | 60.4 / 2.84 / -11.2 | 48.3 / 2.70 | 48.6 / 2.57 | REFUTED (1 gate + 3 screens) |
| 34 | JGB 10y +15 bp in 10 days | stack 50% 10 sessions (main weights) | 62.6 / 2.86 / -12.5 | 47.4 / 2.61 | 50.6 / 2.59 | REFUTED (2 variants) |
| 35 | SMH vs IGV 3-month trend | tilt as shares overlay | 67.3 / 2.97 / -12.5 (0% weight) | 55.3 / 2.80 | 55.0 / 2.71 | REFUTED in the mix (5 variants) |
| 36 | EUFN 20-day drawdown > 10% | stack 50% (main weights) | 63.8 / 2.90 / -12.5 | 54.2 / 2.79 | 51.8 / 2.64 | REFUTED (2 variants) |
| 37 | TIC foreign equity buying turning up | QQQ overlay while on (2% weight) | 67.2 / 2.96 / -12.5 | 54.7 / 2.78 | 54.8 / 2.70 | REFUTED (1 variant) |
| 38 | BTC 20-day high, QQQ not | QQQ overlay 5 sessions (0% weight) | 67.3 / 2.97 / -12.5 | 55.3 / 2.80 | 55.0 / 2.71 | REFUTED (1 variant) |
| 39 | KRW and TWD both -3% in 20 days | stack 50% (main weights) | 66.7 / 2.95 / -12.5 | 55.3 / 2.80 | 54.4 / 2.69 | REFUTED (no OOS episodes) |
| 40 | JPY and CHF both +1% in 5 days | stack 50% 5 sessions (main weights) | 63.8 / 2.93 / -12.5 | 51.4 / 2.76 | 52.1 / 2.67 | REFUTED (1 variant) |

## 32. OVX (oil volatility) 5-day jump -> cut the stack: REFUTED
- 95th percentile of IS 5-day change is +26.4%. With a 5-session hold the flag is on 9% of days (IS 10%, OOS 10%),
  21 episodes (2020-03, 2022-03, 2023-03, 2024-08, 2025-04, 2026-03 and smaller ones).
- Stack next 5 days, flag on vs off: IS median 9.5 vs 51.5 bp (hit 56% vs 68%), OOS 27.5 vs 52.3 bp (62% vs 65%). The
  stack does earn less after an OVX jump, but its 5th percentile is no worse (IS -153 vs -156 bp, OOS -180 vs -256), so
  cutting it removes return without removing the tail.
- Stack 50%: 65.6% / 2.96 / -12.5% (OOS 53.3% / 2.77, ex best 10 days 53.6% / 2.70); refit 65.3% / 2.96. Stack 0%: 63.8% /
  2.90 (refit 62.3% / 2.94). 90th percentile, stack 50% (22% of days): IS Sharpe rises to 3.14 but OOS falls to 48.8% /
  2.69; refit 65.2% / 2.92, OOS 49.4%. Even at 2 bp per change no variant beats the main strategy on CAGR or OOS Sharpe.
- The "skip new calendars" half of the idea can't be tested separately because the stack stream doesn't break calendars out.

## 33. GVZ (gold volatility) rising while VXN is flat: REFUTED
- GVZ 5-day change above the IS 80th percentile (+6.5%) with |VXN 5-day change| < 5%: 7% of days.
- QQQ next 5 days: IS on median 96 bp vs 60 off (hit 68% vs 57%), but OOS 39 vs 57 (55% vs 58%). The sign flips.
  Next 20 days: IS 360 vs 277, OOS 164 vs 169. No out-of-sample signal.
- Stack 50% for 5 sessions (24% of days cut, 126 changes): 60.4% / 2.84 / -11.2%, OOS 48.3% / 2.70, ex best 10 days 48.6%.
  Refit 54.3% / 2.96. Worse everywhere.

## 34. JGB 10-year yield up 15 bp+ in 10 business days: REFUTED
- New data: MoF JGB yield history, engine/.cache/jgb/ (1974-2026). The flag is on for 4% of days since 2020, with
  29 episodes, 22 of them in 2025-26.
- Per episode, stack over the next 10 sessions: 27 of 29 positive (worst -0.7%, 2026-07-08); QQQ was mixed
  (-9.4% 2025-02-21, -8.4% 2025-02-19, -7.2% 2026-03-17, but +11.6% 2025-04-22, +10.5% 2026-04-06).
- Stack next 10 days, on vs off: IS median 163 vs 101 bp, OOS 157 vs 104 (hit 80% vs 72%). The stack does better
  after a JGB jump, which is the opposite of the idea.
- Stack 50%: 62.6% / 2.86, OOS 47.4% / 2.61. Stack 0%: 57.9% / 2.71, OOS 39.8% / 2.30.

## 35. SMH vs IGV 3-month relative trend: REFUTED inside the main strategy; standalone tilt is a weak note
- On its own (with 5 bp per side per switch, 72 switches, SMH held 61% of days) the tilt makes 32.5% / 0.99 / -38.4%:
  IS 21.2% / 0.73, OOS 48.5% / 1.33, ex best 10 days 18.0% / 0.67. Compare QQQ at 18.0% / 0.78 / -35.6% and SMH buy-and-hold
  at 30.4% / 0.88 / -45.3%. In IS the tilt lagged plain SMH (21.2% vs 27.8%), and its edge comes from 2024-26.
- As an all-days shares overlay, the refit gives the tilt **0% weight**. The result is identical to the main strategy,
  and the same is true of a plain QQQ overlay.
- Moving 20% of the stack into the tilt (main weights): 65.2% / 2.75, OOS 56.0% / 2.63. That is higher OOS CAGR at a
  much lower Sharpe. The refit falls to 44.8% / 2.90. The QQQ control (20%) gives 62.3% / 2.75. Moving 50% gives
  61.2% / 2.25 and is infeasible at IS Sharpe 3.1.
- Variants: tilt overlay, QQQ overlay, 20% and 50% of the stack to the tilt, and the same to QQQ.

## 36. EUFN (European financials) more than 10% below its 20-day high: REFUTED
- On 6% of days (IS 12%, OOS 2%), 26 episodes. **24 of 26 were false alarms**: the stack was positive over the next 20
  sessions. The two misses were -0.3% (2022-02-25) and -2.7% (2026-12-16, still open).
- Stack next 5 days: IS on median 111 vs 41 bp, OOS 192 vs 47 (n 13). Stress days are the stack's best days.
- Stack 50%: 63.8% / 2.90, OOS 54.2%, ex best 10 days 51.8%. Stack 0%: 60.2% / 2.79.

## 37. TIC foreign net purchases of US equities turning up: REFUTED
- Monthly net equity purchases. The Treasury S1 table covers up to 2023-01 and is spliced to SLT table 1 for 2023-02 on.
  Each value is lagged 80 days after the month it covers. The rule is the 3-month mean above the 12-month mean,
  which is true on 54% of days.
- QQQ month while on vs off: IS median 4.20% vs 1.51% (hit 67% vs 55%), OOS 0.70% vs 2.12% (55% vs 75%). The sign flips.
- Stack next 20 days is lower when on in both halves (IS 166 vs 307 bp, OOS 158 vs 353).
- As a QQQ overlay the refit gives it 2% weight: 67.2% / 2.96, OOS 54.7% / 2.78. That's no change.

## 38. BTC at a 20-day high while QQQ is not -> QQQ for 5 sessions: REFUTED
- 173 signal days (IS 100, OOS 73). QQQ next 5 days: IS median 86 vs 59 bp, OOS 57 vs 57. Hit rate was 66% vs 57% in
  both halves, but the median edge is zero out of sample.
- As a QQQ overlay, refit weight is 0%, the same result as the main strategy.

## 39. KRW and TWD both down 3%+ vs USD in 20 days: REFUTED (too rare)
- FRED DEXKOUS and DEXTAUS are re-dated +7 days because H.10 is weekly. The flag was on for 1% of days, in 5 episodes,
  all in 2022-05, 2022-09/10 and 2023-08. There were **none OOS**.
- SMH next 20 days in IS: on median -236 bp vs +331 off (n 21 days, hit 29%). The direction is right but it rests on
  ~3 independent episodes. The stack next 5 days on those days: median +131 vs +46. The stack did fine.
- Stack 50%: 66.7% / 2.95, OOS unchanged (no OOS days). Refit 65.5% / 2.98.

## 40. JPY and CHF both up 1%+ vs USD in 5 days (FXY, FXF): REFUTED
- 131 signal days, with a 5-session hold on 19% of days. The stack's next-5-day median is lower when on, in both halves
  (IS 18 vs 51 bp, OOS 29 vs 50; hit 62% vs 68%, 59% vs 65%). The means are close (55 vs 72, 66 vs 75) and the OOS 5th
  percentile is better when on (-139 vs -244), so the drop is in the middle of the distribution, not in the tail.
- Stack 50% for 5 sessions: 63.8% / 2.93 / -12.5%, OOS 51.4% / 2.76, ex best 10 days 52.1%. Refit 62.4% / 2.96; at 2 bp,
  65.6% / 2.96, OOS 52.9%. All variants are below the main strategy.

## Method and data
Script: `engine/experiments/ideas100b/n32_40_cross.py` (harness `mixh.py` + shared helpers `xh.py`). Raw output:
`engine/reports/ideas100b_32_40_cross.txt`.
New data:
- FRED OVXCLS, GVZCLS, DEXKOUS, DEXTAUS, DEXSZUS, saved as fredgraph CSVs in engine/.cache/fred/
- MoF JGB yields in engine/.cache/jgb/jgbcme_20261226.parquet (`fetch_jgb.py`)
- EUFN daily bars in engine/.cache/bars/

Existing data used: VXNCLS, FXY, FXF, SMH, IGV, the TIC monthly file, and Binance BTCUSDT daily.
