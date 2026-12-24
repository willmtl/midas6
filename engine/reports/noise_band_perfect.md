# QQQ noise-band intraday momentum, perfecting pass (2026-12-24): KEEP AS LEAD, paper rules win, cost decides

First pass: `noise_band.md` (2026-12-23). Scripts: `engine/experiments/noise_band_perfect.py` (grid, tails, pre-sample, stack mix) and
`noise_band_perfect_cost.py` (1 vs 2 bp on the stack). Raw output: `noise_band_perfect.txt`.
Numbers: CAGR / Sharpe / maxDD. IS 2020-23, OOS 2024+ (to 2026-11). Stack = live 'A+3D take 4x, wait' (wheel + held-shares bull put +
3 weekly double calendars + monthly put spread, take profit 4x): 44.9 / 2.36 / -11.0, IS 46.8 / 2.53, OOS 42.5 / 2.17 / -9.2.

## What changed versus the first pass
- **Execution realism:** the signal is the check bar's close; the fill is the next minute's open (the first pass filled at the signal close).
  Exit is the 15:59 bar close. Cost 1 bp a side, with 0.5 / 2 / 3 bp as sensitivity checks.
  - Next-minute fills cost only 0.02 Sharpe (0.87 -> 0.85; OOS 0.83 -> 0.81). Fill timing is not the risk; cost per side is.
- **Grid of 432 variants:**
  - lookback 10 / 14 / 20 days
  - band width 0.75 / 1 / 1.25 / 1.5 sigma
  - checks every 15 / 30 / 60 min
  - trailing exit: paper (max(band, VWAP)) / band / VWAP / hold to the close
  - both sides / long only / short only

  The pick was made on IS only, by the worst IS Sharpe among each variant and its lookback / band-width neighbours (plateau rule).
  - 97% of the variants have IS Sharpe > 0, and 83% have OOS Sharpe > 0. The effect is broad on QQQ.

## Tuning result: overfit, paper rules kept
| rule (next-minute fill, 1 bp, 1x) | all | IS | OOS |
|---|---|---|---|
| paper rules (14d, 1 sigma, 30 min, max(band, VWAP) exit, both) | 7.9 / 0.85 / -10.4 | 8.4 / 0.87 / -10.4 | 7.1 / 0.81 / -10.1 |
| IS plateau pick (10d, 1.5 sigma, 30 min, VWAP exit, both) | 8.6 / 1.15 / -8.9 | 11.4 / 1.40 / -4.6 | 4.9 / 0.76 / -8.9 |
| top raw IS peak (20d, 1 sigma, 60 min, VWAP exit, long only) | | IS 1.60 | OOS -0.13 |

- The pick's IS edge disappears OOS (1.40 -> 0.76, below the paper rules' 0.81).
- Grid medians, IS / OOS:
  - long only 1.01 / 0.15: IS loves it and OOS kills it.
  - both sides 0.90 / 0.56.
  - band width 0.75 sigma: OOS -0.01; 1.5 sigma: OOS 0.63.
  - hourly checks 0.78 / 0.68; 15-min checks 0.64 / 0.26.
- Wider bands, hourly checks and hold-to-close do better OOS. That was read from the OOS medians, so it is snooped. Its best cell (14d, 1.5 sigma, 60 min, hold, both) scores OOS 8.4 / 0.90 / -6.8 alone. Treat it as a hypothesis only.

## Tails (no average verdicts): IS plateau pick
- All: 686 traded days, win 49%, median -2.0 bp. The top 10% of days (68) sum to +109%, the rest to -51%.
  - Without the top 5 days: 0.92.
  - Without the top 10%: -1.46.
- IS: without the top 5 days 1.07. OOS: without the top 5 days 0.05. The OOS edge is about 5 trend days.
- By year: 2020 +13.4, 2021 +7.4, 2022 +16.7, 2023 +6.5, 2024 +8.7, 2025 +6.5, 2026 -0.5.
- Pre-sample 2017-19 (5m bars, next-bar fill): the pick scored 8.2 / 1.19, and the paper rules 10.5 / 1.30.
  - 2018 alone is +22% / +29%, with 2017 and 2019 flat.
  - Without the top 10%, both are deeply negative.
- This is a long-volatility stream: it bleeds a little each day and pays on trend and crash days. On the stack's worst 1% of days it averages +109 bp (paper rules, 1x) and +175 bp (pick, vol target).

## On the live stack (intraday, so no overnight margin)
| added stream | weight | IS | OOS |
|---|---|---|---|
| none (stack) | | 46.8 / 2.53 / -7.3 | 42.5 / 2.17 / -9.2 |
| paper rules, vol target 2% max 4x, 1 bp | 0.3 | 52.5 / 2.70 / -8.4 | **47.4 / 2.28 / -8.1** |
| paper rules, vol target, 1 bp | 0.5 | 56.3 / 2.71 / -9.6 | 50.6 / 2.28 / -8.4 |
| paper rules, 1x, 1 bp | 0.5 | 52.0 / 2.61 / -8.2 | 47.5 / 2.25 / -8.5 |
| IS pick, vol target, 1 bp | 0.3 | 54.2 / 2.78 / -8.0 | 45.9 / 2.26 / -7.6 |
| paper rules, vol target, **2 bp** | 0.3 | 49.0 / 2.55 / -9.6 | 43.5 / 2.13 / -8.4 |
| IS pick, vol target, 2 bp | 0.3 | 52.4 / 2.71 / -8.9 | 43.8 / 2.17 / -7.9 |

- At 1 bp a side the stream adds about +0.1 OOS Sharpe and +5 pt CAGR, and cuts DD by about 1 pt.
- At 2 bp it adds nothing (IS pick) or hurts (paper rules). At 3 bp the standalone OOS Sharpe is 0.04.
- On weights: IS favours 0.5 by 0.01 Sharpe. 0.3 is chosen for the lower DD.

## Verdict: keep as lead (not adopted)
- **Best rule:** the paper rules unchanged:
  - sigma(m) = 14-day mean of |close at minute m / open - 1|
  - UB = max(open, prev close) x (1 + sigma), LB = min(open, prev close) x (1 - sigma)
  - checks at :00 / :30 from 10:00 to 15:30: long above UB, short below LB
  - trailing exit through max(UB, VWAP) / min(LB, VWAP)
  - flat at the close

  Execute at the next minute's open, size at a 2% vol target (max 4x), and add it at 0.3 on the stack.
- Tuning did not help OOS. 432 variants make the IS pick a peak, so the paper rules stay.
- Adoption depends on one number: cost achieved per side. Under 1 bp it helps (OOS 2.17 -> 2.28); at 2 bp it hurts.
  - QQQ's spread is about 0.2 bp, so 1 bp is plausible with marketable limits, but it is unproven.
- Next step: paper-trade the signals (1-2 trades a day) and log the fill versus the next minute's open. Adopt at 0.3 if the median cost is <= 1 bp a side over 40+ trades.
- Blocked or untested:
  - QQQ futures (NQ/MNQ) execution: no futures data on disk; cheaper per side and the paper's instrument.
  - Retest the snooped wide-band hourly hold-to-close version on 2026-12+ forward data.
