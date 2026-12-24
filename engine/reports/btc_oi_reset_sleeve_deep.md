# Open-interest-reset BTC sleeve as an IBIT call spread sleeve: stress test (List 12 #91 follow-up, 2026-12-24)

Script `engine/experiments/list12_btc/oi_deep.py` (`fills`, `grid`, `expiry`, `premium`, `tails`; second argument = exit mode).
Outputs `.data/l12/oi_all_floor.txt`, `oi_all_mid.txt`, `oi_fills.txt`, `oi_exp.txt`; whole grid in
[btc_oi_reset_sleeve_deep/](btc_oi_reset_sleeve_deep/) (`grid_mid.csv`, `grid_floor.csv`, `grid_tables.md`).

**Rule tested** (from `signals.py`): Bybit BTC open interest <= its level 30 days ago and >= 10% under its 30-day max arms the
signal; within 30 days, once 7 days of open interest sit inside a 5% range, hold for 20 days from the next day. Sleeve: 10% of
capital in ~45 DTE 100%/110% IBIT call spreads (buy at the 15:50 ask, roll at 7 days left), 90% in bills at 4.5%. Shares =
IBIT close to close. Real IBIT quotes: 14 episodes 2025-01 to 2026-10.

## Verdict: refuted. The +57% vs +48% in #91 came from the exit assumption, not the trade

#91 valued each exit at the higher of the quoted bid and the spread's intrinsic value ("exercise rather than sell"). That
floor is not a fill you can count on: before expiry a call spread above its midpoint is legitimately worth *less* than
intrinsic (the short call still has time value). Exercising the long and buying back the short at its ask gives the same as the
quoted bid (+27%). At any fill a trader can get with a limit order (mid or worse), the spread sleeve trails shares, and in the
pre-IBIT proxy it trails BTC by a wide margin. Keep shares (or spot BTC) for this sleeve. Its real merit is a smaller worst
episode, which a smaller share position gives just as well.

## (1) Exit fill sensitivity (real IBIT, base rule, 14 episodes; shares sum +47.6%)

| exit fill | spread sleeve sum | without top 10% | without top 3 | worst | beats shares |
|---|---|---|---|---|---|
| max(bid, intrinsic), #91 base | +57.2% | +38.7% | +4.8% | -9.7% | yes |
| max(bid, intrinsic - 0.25% of spot) | +52.9% | | | -9.7% | yes |
| max(bid, intrinsic - 0.5% of spot) | +48.6% | | | -9.7% | barely |
| max(bid, intrinsic - 0.75% of spot) | +44.4% | +28.2% | -1.3% | -9.7% | no |
| max(bid, intrinsic - 1% of spot) | +40.1% | +24.8% | -3.4% | -9.7% | no |
| max(bid, intrinsic - 2% / 5% of spot) | +29.9% / +27.1% | | | -9.7% | no |
| mid | +31.8% | +16.9% | -9.3% | -9.6% | no |
| quoted bid (= actual worst quote; never crossed below zero here) | +27.1% | +12.9% | -12.3% | -9.7% | no |
| exercise long, buy back short at its ask | +27.1% | +12.9% | -12.3% | -9.7% | no |
| mid - 0.25% / 0.5% / 1% / 2% / 5% of spot | +22.3% / +13.1% / -5.1% / -36.7% / -104.2% | | | | no |

**Break-even fill: about intrinsic minus 0.5% of spot**, which is above the quoted mid on these deep in-the-money exits. Any fill
at or below mid loses to shares (shares without top 3: -3.5%; spreads at mid: -9.3%).

## (2) Parameter grid (243 cells per market and exit mode)

Drop threshold 5/10/15% x lookback 20/30/45 days x DTE 30/60/90 x lower strike 100/105/110% x width 5/10/20%, premium 10%.
Real = IBIT quotes 2024-11 onward; proxy = BTC spot model (section 3) 2021-03 to 2024-10.

| market, exit | cells where spread sum > shares | same, each without its top 3 | worst episode smaller | median cell, spread minus shares |
|---|---|---|---|---|
| real, intrinsic floor | 87% | 43% | 81% | +17.6 pts |
| real, mid | 53% | 37% | 84% | +1.1 pts |
| proxy, intrinsic floor | 29% | 30% | 100% | -9.7 pts |
| proxy, mid | 2% | 1% | 100% | -49.8 pts |

At mid on real quotes it is a coin flip across cells, and worse once the top 3 episodes go. Share of real-mid cells that beat
shares, by parameter: threshold 5% 0.78 / 10% 0.38 / 15% 0.42; lookback 20d 0.74 / 30d 0.42 / 45d 0.42; DTE 30 0.69 / 60 0.44 /
90 0.44; lower strike 100% 0.28 / 105% 0.57 / 110% 0.73; width 5% 0.36 / 10% 0.53 / 20% 0.69. The cells that "win" are the
more out-of-the-money, wider spreads, i.e. more leverage for the same 10% premium. The adopted 10%/30d cell is not one of them.
In the proxy almost no cell wins at mid.

Whole real-IBIT grid at mid exit, spread sum minus shares sum (rows DTE / lower strike / width; columns drop threshold /
lookback; episodes per column 17, 15, 16, 13, 14, 14, 6, 10, 12):


| DTE / k1 / width | 0.05/20 | 0.05/30 | 0.05/45 | 0.10/20 | 0.10/30 | 0.10/45 | 0.15/20 | 0.15/30 | 0.15/45 |
|---|---|---|---|---|---|---|---|---|---|
| 30 / 1.00 / 0.05 | +0.07 | -0.08 | -0.12 | -0.17 | -0.19 | -0.31 | +0.04 | +0.01 | -0.26 |
| 30 / 1.00 / 0.10 | +0.10 | -0.01 | -0.06 | -0.07 | -0.06 | -0.18 | +0.07 | +0.03 | -0.12 |
| 30 / 1.00 / 0.20 | +0.11 | +0.06 | +0.01 | -0.01 | +0.01 | -0.08 | +0.05 | -0.05 | -0.00 |
| 30 / 1.05 / 0.05 | +0.13 | +0.08 | +0.01 | -0.00 | +0.04 | -0.09 | +0.08 | -0.00 | +0.01 |
| 30 / 1.05 / 0.10 | +0.20 | +0.21 | +0.14 | +0.11 | +0.17 | +0.03 | +0.11 | -0.02 | +0.14 |
| 30 / 1.05 / 0.20 | +0.25 | +0.32 | +0.25 | +0.21 | +0.28 | +0.19 | +0.04 | -0.13 | +0.30 |
| 30 / 1.10 / 0.05 | +0.19 | +0.31 | +0.24 | +0.22 | +0.27 | +0.10 | +0.10 | -0.14 | +0.22 |
| 30 / 1.10 / 0.10 | +0.31 | +0.44 | +0.37 | +0.37 | +0.40 | +0.30 | +0.03 | -0.27 | +0.41 |
| 30 / 1.10 / 0.20 | +0.35 | +0.47 | +0.40 | +0.45 | +0.43 | +0.36 | -0.05 | -0.45 | +0.48 |
| 60 / 1.00 / 0.05 | -0.03 | -0.16 | -0.17 | -0.24 | -0.29 | -0.39 | -0.03 | -0.06 | -0.39 |
| 60 / 1.00 / 0.10 | +0.05 | -0.06 | -0.06 | -0.15 | -0.18 | -0.28 | +0.00 | -0.03 | -0.28 |
| 60 / 1.00 / 0.20 | +0.12 | +0.03 | +0.02 | -0.07 | -0.09 | -0.20 | +0.03 | -0.02 | -0.20 |
| 60 / 1.05 / 0.05 | +0.03 | -0.05 | -0.07 | -0.14 | -0.17 | -0.28 | +0.01 | -0.06 | -0.26 |
| 60 / 1.05 / 0.10 | +0.13 | +0.06 | +0.04 | -0.06 | -0.06 | -0.19 | +0.03 | -0.03 | -0.16 |
| 60 / 1.05 / 0.20 | +0.22 | +0.18 | +0.15 | +0.05 | +0.05 | -0.08 | +0.04 | -0.04 | -0.05 |
| 60 / 1.10 / 0.05 | +0.14 | +0.08 | +0.05 | -0.03 | -0.04 | -0.18 | +0.02 | -0.07 | -0.14 |
| 60 / 1.10 / 0.10 | +0.23 | +0.21 | +0.17 | +0.08 | +0.09 | -0.06 | +0.05 | -0.06 | -0.02 |
| 60 / 1.10 / 0.20 | +0.30 | +0.29 | +0.25 | +0.16 | +0.17 | +0.05 | +0.02 | -0.12 | +0.09 |
| 90 / 1.00 / 0.05 | -0.03 | -0.16 | -0.17 | -0.24 | -0.29 | -0.39 | -0.03 | -0.06 | -0.39 |
| 90 / 1.00 / 0.10 | +0.05 | -0.06 | -0.06 | -0.15 | -0.18 | -0.28 | +0.00 | -0.03 | -0.28 |
| 90 / 1.00 / 0.20 | +0.12 | +0.03 | +0.02 | -0.07 | -0.09 | -0.20 | +0.03 | -0.02 | -0.20 |
| 90 / 1.05 / 0.05 | +0.03 | -0.05 | -0.07 | -0.14 | -0.17 | -0.28 | +0.01 | -0.06 | -0.26 |
| 90 / 1.05 / 0.10 | +0.13 | +0.06 | +0.04 | -0.06 | -0.06 | -0.19 | +0.03 | -0.03 | -0.16 |
| 90 / 1.05 / 0.20 | +0.22 | +0.18 | +0.15 | +0.05 | +0.05 | -0.08 | +0.04 | -0.04 | -0.05 |
| 90 / 1.10 / 0.05 | +0.14 | +0.08 | +0.05 | -0.03 | -0.04 | -0.18 | +0.02 | -0.07 | -0.14 |
| 90 / 1.10 / 0.10 | +0.23 | +0.21 | +0.17 | +0.08 | +0.09 | -0.06 | +0.05 | -0.06 | -0.02 |
| 90 / 1.10 / 0.20 | +0.30 | +0.29 | +0.25 | +0.16 | +0.17 | +0.05 | +0.02 | -0.12 | +0.09 |

episodes per signal column: 0.05/20: 17, 0.05/30: 15, 0.05/45: 16, 0.10/20: 13, 0.10/30: 14, 0.10/45: 14, 0.15/20: 6, 0.15/30: 10, 0.15/45: 12

The other three grids (proxy at mid, both markets at the intrinsic floor) are in `btc_oi_reset_sleeve_deep/grid_tables.md`.

**Premium size** (base strikes, mid exit): the sleeve scales almost linearly with premium. Real: 5% +17.6% (worst -4.7%),
10% +31.8% (-9.6%), 15% +45.9% (-14.5%), 20% +60.1% (-19.4%), 30% +88.4% (-29.2%) vs shares +47.6% (-19.9%). So at the same
worst episode as shares (20% premium) it gains +60% vs +48%. But in the proxy, at 20% premium it gains +71% (-14.6%) vs BTC
+97% (-11.5%), so the edge is not stable across periods.

**Hold to expiry instead of rolling** (expiry matched to the 20-day hold, so most exits settle at intrinsic and need no fill):
DTE 20 +51.6% at mid / +45.7% at bid; DTE 25 +47.1% / +40.3%; DTE 30 +41.5% / +37.2%. All about par with shares (+47.6%), with
worse tails: without top 3 -20.6% / -14.4% / -7.9% vs shares -3.5%, worst episode -17.8% / -17.3% / -12.3%, and max drawdown
-35% / -32% / -27% vs shares -25%.

## (3) More history

DATA.md has no Deribit BTC option history and no CME BTC futures or options. Nothing on disk, and no paid fetch was made. The
disk holds Deribit DVOL daily from 2021-03 and Bybit open interest from 2020-08. **Proxy** (labelled as such everywhere): BTC
spot close, continuous strikes at 100%/110% of spot, expiry exactly 45 days out, Black-Scholes at DVOL/100 (30-day at-the-money
vol, **no skew**, r = 0), bid/ask = mid x (1 -/+ 3.9%), the median half-spread of the real IBIT 45 DTE 100/110 spread. Check on
the 10 episodes both cover: proxy vs real episode returns, correlation 0.98; sums +17.5% vs +18.8% at mid, +43.3% vs +38.8% at
the floor. So the proxy tracks the real quotes well.

## (4) Tails (base rule, mid exit; in sample = proxy 2021-03 to 2024-10, out of sample = real IBIT 2024-11 onward)

| period | | episodes | sum | median | worst | best | without top 10% | without top 3 | win | max drawdown |
|---|---|---|---|---|---|---|---|---|---|---|
| in sample (proxy) | BTC | 21 | +96.8% | +4.1% | -11.5% | +37.3% | +38.0% | +18.8% | 71% | -26.8% |
| | spread sleeve | 21 | +38.2% | +2.1% | -7.2% | +15.9% | +10.2% | +0.9% | 57% | -13.2% |
| out of sample (real) | IBIT | 14 | +47.6% | +4.0% | -19.9% | +21.2% | +26.4% | -3.5% | 64% | -24.7% |
| | spread sleeve | 14 | +31.8% | +2.5% | -9.6% | +14.9% | +16.9% | -9.3% | 64% | -22.4% |
| proxy 2021-03 to 2022-12 | BTC / spread | 3 | -4.4% / -2.6% | | -11.5% / -6.1% | | | | | -26.8% / -12.2% |
| proxy 2023-01 to 2024-10 | BTC / spread | 18 | +101.2% / +40.8% | | -10.7% / -7.2% | | +42.4% / +12.8% | +23.3% / +3.5% | | -21.2% / -13.2% |

With the #91 intrinsic floor instead: in sample spread +86.8% (without top 3 +36.0%, max drawdown -13.4%) vs BTC +96.8%; out of
sample +57.2% (without top 3 +4.8%, max drawdown -22.7%) vs IBIT +47.6%. Even with the generous exit, the spread sleeve loses to
spot in sample. Max drawdown is chained episode equity, marked daily at mid inside episodes. Out of sample, the spread sleeve's
drawdown (-22.4%) is barely smaller than shares (-24.7%) despite its capped per-episode loss, because losing episodes cluster
(2025-09 to 2025-12: three in a row).

Per episode (proxy before 2024-11, real IBIT after; mid exit):

| source | entry | exit | shares / BTC | spread sleeve |
|---|---|---|---|---|
| proxy | 2021-12-30 | 2022-01-19 | -11.5% | -6.1% |
| proxy | 2022-02-09 | 2022-03-01 | +0.0% | -0.3% |
| proxy | 2022-10-17 | 2022-11-06 | +7.0% | +3.8% |
| proxy | 2023-01-05 | 2023-01-25 | +37.3% | +15.9% |
| proxy | 2023-02-05 | 2023-02-25 | +1.0% | -0.3% |
| proxy | 2023-03-01 | 2023-03-21 | +19.2% | +9.3% |
| proxy | 2023-03-25 | 2023-04-14 | +10.9% | +6.4% |
| proxy | 2023-05-05 | 2023-05-25 | -10.4% | -7.2% |
| proxy | 2023-05-31 | 2023-06-20 | +4.1% | +2.6% |
| proxy | 2023-07-11 | 2023-07-31 | -4.5% | -5.4% |
| proxy | 2023-08-27 | 2023-09-16 | +1.8% | +1.0% |
| proxy | 2023-09-23 | 2023-10-13 | +1.1% | -0.3% |
| proxy | 2023-11-02 | 2023-11-22 | +7.1% | +3.9% |
| proxy | 2023-11-23 | 2023-12-13 | +15.0% | +9.2% |
| proxy | 2023-12-21 | 2024-01-10 | +6.3% | +3.2% |
| proxy | 2024-01-11 | 2024-01-31 | -8.2% | -6.5% |
| proxy | 2024-03-23 | 2024-04-12 | +4.9% | +2.1% |
| proxy | 2024-05-06 | 2024-05-26 | +8.5% | +5.1% |
| proxy | 2024-05-29 | 2024-06-18 | -3.6% | -3.4% |
| proxy | 2024-06-19 | 2024-07-09 | -10.7% | -7.0% |
| proxy | 2024-09-07 | 2024-09-27 | +21.5% | +12.1% |
| real | 2025-01-14 | 2025-02-03 | +5.0% | +3.4% |
| real | 2025-03-31 | 2025-04-21 | +6.2% | +3.2% |
| real | 2025-04-21 | 2025-05-12 | +16.4% | +12.8% |
| real | 2025-05-19 | 2025-06-09 | +3.0% | +1.5% |
| real | 2025-06-24 | 2025-07-14 | +13.5% | +13.3% |
| real | 2025-09-30 | 2025-10-20 | -3.2% | -4.2% |
| real | 2025-10-21 | 2025-11-10 | -5.2% | -6.0% |
| real | 2025-12-03 | 2025-12-23 | -5.9% | -6.0% |
| real | 2025-12-26 | 2026-01-15 | +8.8% | +6.7% |
| real | 2026-04-07 | 2026-04-27 | +11.4% | +6.7% |
| real | 2026-05-14 | 2026-06-03 | -19.9% | -9.6% |
| real | 2026-08-10 | 2026-08-28 | +21.2% | +14.9% |
| real | 2026-08-31 | 2026-09-18 | +3.0% | +1.8% |
| real | 2026-10-05 | 2026-10-26 | -6.9% | -6.8% |

## (5) Paper-trade spec

Its purpose is to settle the one open question, the exit fill on deep in-the-money spreads, not to adopt the sleeve. Run it
alongside the share version with no capital at risk.

- **Entry trigger**: at the daily Bybit BTC open interest close (00:00 UTC), arm when open interest <= its level 30 days earlier
  AND <= 90% of its 30-day max. While armed (up to 30 days), fire on the first day the last 7 daily readings sit within a 5%
  range (max/min - 1 <= 0.05). Enter at 15:50 ET on the next IBIT session. Ignore new triggers while a hold is open.
- **Strikes**: the IBIT expiry nearest 45 calendar days out; buy the call at the listed strike nearest spot, sell the call at
  the strike nearest 110% of spot. Skip the trade if the two strikes coincide.
- **Size**: premium = 10% of sleeve capital at the combo ask, the rest in T-bills. Log the combo bid, ask and mid, plus each
  leg's bid and ask.
- **Exit**: 20 calendar days after the trigger, or at 7 days to expiry (then roll into a new 45 DTE spread for the rest of the
  hold). Work a combo limit order at mid for 10 minutes from 15:40, then step to bid + 25% of the width of the quoted market.
  At each exit, log the fill, the quoted mid, the bid and the intrinsic value. Never pay to close: below zero, let it expire.
- **Score**: fill vs mid and vs intrinsic per exit, and the sleeve's P&L vs shares bought at the same 15:50 prints.
- **Stop rule**: drop the idea after 6 exits if the median fill is below intrinsic minus 0.5% of spot (the break-even). The
  paper trade can promote it only if, after at least 10 episodes, the spread sleeve beats shares with the top 3 episodes
  removed and the median fill is at or above that break-even. Drop it immediately if any combo order cannot fill within 1% of
  spot of mid.
- **Cheaper alternative (no fills to model)**: if the goal is a capped worst episode, hold the open-interest-reset sleeve in
  shares at 50-70% size instead. Over the real period that gives +24% to +33% with a worst episode of -10% to -14%.
