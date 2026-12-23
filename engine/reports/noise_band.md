# Noise-area intraday momentum (video 0R9pRVGbnY8; Zarattini, Aziz & Barbon 2024), 2026-12-23: LEAD on QQQ only, cost-fragile, not adopted

**Video:** 7 viral Nasdaq day-trading strategies tested on NQ 2010-2026.
- Only the "noise band" won: about +$24k on 1 MNQ 2020-2026, win 41%.
- 10 days made 58% of the profit. 2010-19 was about break-even.

**Rules (paper):**
- sigma(m) = mean over the previous 14 sessions of |close at minute m / open - 1|.
- Bands: UB = max(open, prev close) x (1 + sigma); LB = min(open, prev close) x (1 - sigma).
- At every :00/:30 from 10:00 to 15:30: long above UB, short below LB.
- Trailing exit at the same checks, through max(UB, VWAP) / min(LB, VWAP). Flat at the close.

**Our test:**
- Scripts: `noise_band.py`, `noise_band_mix.py`, `noise_band_robust.py`. Output in `noise_band.txt`.
- 1m RTH bars 2020-01..2026-11, filled at the check's close, 1 bp a side.
- Sizing: 1x, and the paper's 2% vol target with max 4x.

| 1x, 1 bp | all | IS 2020-23 | OOS 2024+ | buy & hold |
|---|---|---|---|---|
| QQQ | Sh 0.87, CAGR 8.1%, DD -10.4% | 0.90 | 0.83 | Sh 0.75 |
| SPY | Sh 0.34 | 0.68 | -0.28 | Sh 0.67 |
| IWM | Sh -1.23 | -1.25 | -1.21 | Sh 0.41 |

- QQQ by year: positive every year, 2020 +1.6% to 2022 +15.4%. 2017-19 on 5m bars: Sh 1.31, of which 2018 alone was +29.5%.
- Vol target (QQQ): Sh 0.96, CAGR 13.5%, DD -18.8% (OOS 0.80).
- Correlation with buy & hold -0.02. On QQQ down days below -1%: +30 bp on average.

## Tails (no-average-verdicts)
- QQQ traded days: win 45%, median -6.5 bp. The top 5% of days sum to +106%, the rest to -50%.
  - Without its top 10 days: Sh 0.38.
- SPY: top 5% +83% vs the rest -66%; Sh -0.21 without its top 10 days.
- It is a long-volatility stream that bleeds small and pays on trend days, mostly crash days.

## Costs and lookback (QQQ / SPY, Sharpe all | OOS)
| | 1 bp | 2 bp | 3 bp |
|---|---|---|---|
| QQQ look 14 | 0.87 / 0.83 | 0.38 / 0.32 | -0.10 / -0.19 |
| QQQ look 10 / 20 | 0.83 / 0.78 | 0.34 / 0.32 | -0.15 / -0.13 |
| SPY look 14 | 0.34 / -0.28 | -0.31 / -1.06 | -0.94 / -1.82 |

## In the full mix (Sh 3.02, IS 3.30, OOS 2.61; intraday, so no margin charge)
- QQQ 1 bp, 1x:
  - +0.3: Sh 3.10, OOS 2.68.
  - +0.5: Sh 3.11, OOS 2.68, DD -10.1%.
- QQQ 1 bp, vol target:
  - +0.3: Sh 3.18, IS 3.48, OOS 2.74, DD -10.5%.
  - On the mix's worst 1% of days it averages +220 bp: a real crash hedge for the short-vol wheel.
- QQQ 2 bp, 1x: +0.1 to +0.3 gives Sh 3.02-3.03 (no gain). QQQ 3 bp: Sh 2.69-3.00 (it hurts).
- SPY 1 bp: Sh 3.04-3.05, with OOS down (2.56-2.60).

## Verdict
- Lead, not adopted. QQQ was picked after seeing three tickers, and SPY/IWM fail OOS.
- Its value to the wheel is real only if execution costs no more than about 1 bp a side. A gain at 1 bp turns into nothing at 2 bp and a loss at 3 bp.
- QQQ spread is about 0.2 bp, so fills at the :00/:30 checks are the open question.
- Next step: paper-trade QQQ noise-band signals (about 1-2 trades a day) to measure the cost actually achieved, before any allocation.
