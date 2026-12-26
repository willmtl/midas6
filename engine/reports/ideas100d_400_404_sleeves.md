# Ideas 400-404: new buy-only sleeves (2026-12-27)

Source: global ideas 400-404 of `engine/reports/new_ideas_2026-12-27.md`. Scripts:
`engine/experiments/ideas100d/n400_404_sleeves.py` (400, 401, 402, 404), `n403_fetch_ndx.py` + `n403_ndx.py` (403).
Raw output: `engine/reports/ideas100d_400_404_raw.txt`.

Baseline = main weights on the rerun live stack (shares leg 72%, buyback 22%, bull call 4%, BTC sleeves): full 60.3% CAGR /
Sharpe 2.66 / max drawdown -12.4%; IS (to 2023) 70.5 / 2.93; OOS (2024+) 48.1 / 2.29; without the 10 best days 49.9 / 2.39.
A new leg is funded from the idle-capital stack (same-capital control = the baseline). Deltas below are CAGR points / Sharpe.

## Verdicts

| # | Idea | Result | Verdict |
|---|---|---|---|
| 400 | Pullback swing trades on 20 sector and country ETFs | weight 0.36: IS +1.0 / -0.01, OOS -0.1 / +0.00, ex-top10 +0.1 / -0.01 | refuted |
| 401 | Buyback day trade on $1-5B names at half size | already in the main at full size; half size IS -3.6 / -0.08 | already in; variant refuted |
| 402 | Inverse Nasdaq ETF (PSQ) the day after a failed QQQ rally | weight 0.1: IS +0.2 / +0.01, OOS -0.7 / -0.03 | refuted |
| 403 | Shares-leg swing rules on names newly added to the Nasdaq-100 | IS +0.0 / -0.00, OOS +0.1 / +0.01, ex-top10 +0.0 / +0.00 | refuted (no-op, 5 trades taken) |
| 404 | Idle cash in SGOV (BIL before 2020) instead of the T-bill rate | IS -0.5 / -0.01, OOS -0.3 / -0.01, ex-top10 -0.4 / -0.01 | realism cut ~0.4 CAGR points |

No positives. No idea passes IS, OOS and without-top-10 on both CAGR and Sharpe.

## 400: pullback swing trades on sector and country ETFs

Rules: the shares-leg second-dip rules scaled for ETFs (2.5% up day, 2% pullback within 10 sessions, buy at the next open, exit at
+20% or after 21 sessions, no stop). Universe: 20 sector and country ETFs.
- Drawdown bands as for stocks: 52 trades (44 IS, 8 OOS) over 28 signal weeks, mean +8.2%, median +8.8%. Almost all of them fall in
  2020 and 2022. The leg alone has Sharpe IS 0.95, OOS 0.75.
- Weight 0.36: IS +1.0 / -0.01, OOS -0.1 / +0.00, ex-top10 +0.1 / -0.01. Peak gross capital reaches 105%.
- Weight 0.72: IS +2.3 / -0.03, but peak gross capital reaches 120% (margin, not allowed).
- Without the leg's 10 best trades: IS -0.1 / -0.04. The edge is a handful of 2020 rebounds.
- Drawdown bands halved: 80 trades (68 IS, 12 OOS). Weight 0.72: IS +1.5 / -0.18, drawdown -14.8%.
- Capped at 100% gross (the ETF sleeve is cut to the capital the main leaves free; 10 bp per resize):
  - weight 0.36: IS +1.0 / -0.01, OOS -0.0
  - weight 0.72: IS +1.1 / -0.03
  - halved bands, weight 1.44: IS -3.0 / -0.24
- Variants with other up-day and pullback sizes, and a +10% target, also fail.

Verdict: refuted. Sharpe falls in every variant, OOS is about zero, and there are only 8 OOS trades.

## 401: buyback day trade on $1-5B names at half size

The live buyback leg already takes $1-5B names at full size: 236 of 513 events (127 IS, 109 OOS). These names carry the leg, with a
mean of +0.72% per event against +0.07% for names of $5B and up.
- Half size: IS -3.6 / -0.08.
- 20 bp more cost on these names: IS -1.9 / -0.06, OOS -1.6 / -0.06. The leg is cost-sensitive here; small-name spreads matter
  (see idea 408).
- Dropped entirely: IS -7.1 / -0.21.

Verdict: already in; the half-size variant is refuted.

## 402: inverse Nasdaq ETF after a failed QQQ rally

Signal: QQQ opens more than 1% up and trades below its open at 15:30. Then buy PSQ (1x inverse QQQ) at 15:30 and sell at the next
open. PSQ has 5-minute bars for only 7 days, so PSQ is modelled as -1 x QQQ's 15:30 to next-open move, with a 4 bp round trip plus
the PSQ fee.
- 73 signal days (41 IS, 32 OOS). Mean +0.135%, median +0.018%, win rate 51%.
- The edge decays: IS +0.233% per day, OOS +0.009%.
- Weight 0.1: IS +0.2 / +0.01, OOS -0.7 / -0.03. Peak gross capital 108%.
- Gap thresholds of 0.75% and 1.5% also fail.

Verdict: refuted.

## 403: newly added Nasdaq-100 names

Membership history comes from Wikipedia "Historical components of the Nasdaq-100" (raw wikitext, cached in
`engine/.cache/ndx_hist/`, published to the shared store). The test runs the shares-leg 4% second-dip rules on names added in the
past 12 months and not removed since, merged into the shares leg under its 20-slot cap.
- 85 added names. 6 have no bars: ANT, CCEP, FER, HONA, MDLN, VSNT.
- 2 signals were already in the shares leg.
- 11 new trades (9 IS, 2 OOS), 6 of them in March-April 2020. Mean +11.0%, win rate 91%.
- Only 5 are taken under the 20-slot cap. Peak gross capital 98%.
- Result: 60.4 / 2.66 / -12.2%; IS +0.0 / -0.00, OOS +0.1 / +0.01, ex-top10 +0.0 / +0.00.

Verdict: refuted (a no-op with too few trades).

## 404: SGOV instead of the T-bill rate on idle cash

The harness credits idle cash (75% on average) with the 3-month T-bill rate. This test uses the SGOV total return instead (BIL before
SGOV existed), with 1 bp per resize.
- Result: 59.9 / 2.65; IS -0.5 / -0.01, OOS -0.3 / -0.01, ex-top10 -0.4 / -0.01.
- SGOV lagged the T-bill rate in 2022 (+1.58% vs +2.03%).

Verdict: a realism cut of about 0.4 CAGR points. Fund expectations should use the ETF return, not the T-bill rate.

## Caveats

- The shares-leg rebuild in idea 403 matches the harness exactly on returns. Its capital-use series differs by up to 0.15, so only
  deltas are used.
- Idea 403 uses split-adjusted cached bars. The live leg uses dividend-adjusted bars; over 21 sessions the difference is under 0.1%.
