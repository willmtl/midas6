
### 2026-12-13: covered calls, pre-earnings drift, P/E-bottom combo (`backend/cc_*_study.py`, `backend/earnings_drift_study.py`)

Covered calls on real Polygon OPRA closes (top 20, 2022-10..2025-12, raw strikes vs raw spot; the dividend-adjusted
Candle close bug had produced every earlier "edge"). Covered minus hold, per cycle: 30d +5/+10/+15/+20% -0.99 /
-0.59 / -0.46 / -0.39pp; weekly -0.29 / -0.13 / -0.06 / -0.02pp. Gates (rich IV -1.20pp, calm + IV spike +0.67pp
t 0.8, call into earnings -0.58 / -0.50 / -0.34pp at ATM/+5/+10%, quiet day after a storm) all fail. Buy back at 50%
profit (`cc_takeprofit_study.py`, daily option closes): +10%/30d win 84% -> 89%, excess unchanged (-0.59 -> -0.60pp);
buy back then resell same expiry -0.71pp; 45d -1.12..-2.31pp; t -2.2..-4.4 everywhere. No covered-call rule beats holding.

Pre-earnings drift, buy t-21 sell t-1 vs SPY, every EODHD calendar report 2015-2026 with a Candle price (78,099
events, 4,870 names incl. delisted, close >= $5, 20d median $vol >= $1M): -0.16% (t 0.9 on monthly means, win 48%);
control window t-41 -> t-21 -0.07%; small / mid / large -0.25 / -0.13 / -0.10%. The top-20 +1.23pp (t 2.9, 315
events) was megacap survivor bias: no drift on the broad universe.

Sector P/E bottom scan rerun with 1,420 delisted names: bottom rel6 +1.2% vs all sector-months +0.9% (hit6 53%), so
~+0.3pp of edge, down from +2.0%. Combo (name in a sector with a bottom in the 6 months before entry): drift +0.72%
t 2.8 (n 3,830) but its own control window is +0.60%: it is sector momentum after a bottom, not an earnings effect;
bottom at entry month +0.09% (n 1,595). Best rule after this batch: none new; hold beats every option overlay tested.
2021+ -3% CAGR Sharpe -0.18 DD -38%. Refuted. SPY 2021+ 11.3% / 0.72.

## 2026-12-16 Open buyback authorization / buyback yield, refuted
`backend/buyback_backtest.py` (live list: `backend/buyback_scan.py`). SEC XBRL frames point-in-time: remaining
authorization (`StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1`, tagged 2014+ only, ~300-490 filers),
dei shares YoY (split-adjusted via EODHD splits), last-CY buyback cash. Quarter data used 3 months after quarter end,
3m hold, equal weight, excess vs the universe ($300M+ mcap, $5+, incl. 1,396 delisted names matched by name).
Remaining auth / mcap quintiles: non-monotonic, top quintile +0.86%/yr (t 0.48), 2014-17 -4.64% (t -1.10), 2018+
+3.16% (t 1.08). Net share shrink top quintile +1.96%/yr (t 1.51), 2018+ +2.83% (t 1.41). Buyback cash / mcap top
quintile +2.53% (t 1.58): 2010-17 -0.02%, 2018+ +4.91% (t 1.82), works only in the second half. Long-only: top
shrink quintile 14.5% CAGR Sharpe 0.82 vs SPY 14.3% / 0.98 (2009+); top auth quintile 10.6% / 0.52 (2014+). No book
beats SPY on Sharpe. Refuted. Untested: announcement-day event (8-K/press release dates, not in XBRL).
2021+ only (`START=2021 MID=2024`, 23 quarters, ~2,000 names/qtr): tagged authorization vs universe +3.7%/yr (t 1.92).
Remaining auth / mcap quintiles flat (top +3.0% t 1.2, 3rd best +6.6%). Share shrink top +3.5% (t 1.4): 2021-23 +7.9%
(t 2.7), 2024+ -1.0%; top issuers 2021-23 -9.0%, 2024+ +2.5%. Buyback cash top +4.1% (t 1.8): 2021-23 +7.5% (t 2.8),
2024+ +0.6% (t 0.2). The 2022 value/buyback rally only, gone since 2024. Long-only 2021+: shrink 10.0% CAGR Sharpe 0.80,
top auth 8.7% / 0.56, SPY 12.0% / 0.82. Refuted.

## 2026-12-16 Buyback + fundamentals/price combos, 2021+ (lead, defensive)
`backend/buyback_combo.py`, `backend/buyback_combo_check.py`. Bases: shrinking shares (YoY < -2%), top-quintile buyback
cash / mcap, top-quintile remaining authorization; cuts = top/bottom half (within base, per quarter) of FCF yield,
earnings yield, ROA, OCF/assets, leverage, dividend yield, shareholder yield, 12-1 momentum, 6m return, 12m vol, 52w-high
distance, size, FCF-funded. 78 single cuts + 7 two-way cuts, picked on 2021-23, checked 2024+. 0.2%/quarter cost.
SPY 2021+: 12.0% CAGR Sharpe 0.82 DD -23.9 (2024+ Sharpe 0.95).
- shrink + low vol + large: 12.9% / 1.11 / -16.1, 2024+ Sharpe 1.75; same cuts on all stocks 8.6% / 0.77, non-buyers 4.8% / 0.42.
- shrink + large + dividend: 13.7% / 1.15 / -15.3, 2024+ Sharpe 1.48.
- buyback cash top5 + low vol + large: 14.5% / 1.15 / -16.1, 2024+ Sharpe 1.86.
Placebo (random same-size draws from the same cuts on all stocks, 2000x): Sharpe 95th pct 0.88-0.92, p 0.000.
Shrink threshold dose-response: 0% / -1% / -2% / -4% Sharpe 0.85 / 0.93 / 1.11 / 1.16 (low vol + large).
But excess return vs SPY only +0.3..+1.9%/yr (t 0.1-0.5): the Sharpe gain is lower drawdown (2022: -1..-4% vs SPY -8%),
not more return; 2023-25 lag SPY in most years. 23 quarters, Sharpe SE ~0.4. Lead only: a defensive large-cap
buyback book, not alpha. Buyback condition itself adds +4..+6% CAGR over the same style without it.

## 2026-12-16 — Does yesterday's daily range (ADR) predict the next day? Volatility yes, direction no
`engine/experiments/adr_next_day.py`. Range = (H-L)/prev close; ratio = today's range / prior 20d ADR. ETFs pooled
(index + sector, 2009+) and 390 liquid stocks (2015-12+, excess vs universe mean), next-day close-to-close.
- Volatility: ratio rank corr with next |ret| 0.10, next range 0.19 — wide day = wide next day (vol clustering, known).
- Direction, ETFs: rank corr ratio vs next ret +0.02. Wide down day (q5) next +11.2 bps t 3.9, wide up day -13.1 bps
  t -4.3 = 1-day reversal on big days, but era-bound: 2009-19 wide down +1.4 bps t 0.4, 2020-26 +16.8 t 4.1.
- Books (long next day only on signal, no fees): QQQ wide-down Sharpe 1.02 vs B&H 0.85 but in market 12%, CAGR 9.8 vs
  18.1, 2009-19 Sharpe 0.21; SPY 0.86 vs 0.81 (2009-19 -0.02); IWM 0.16 vs 0.50. Narrow-range days 0.16-0.34. Wide-up
  days negative (-0.56..-0.62) on SPY/QQQ = skip-day idea only.
- Stocks: unsigned ratio IC +0.001 t 0.5 (none); signed ratio (x day sign) IC -0.012 t -4.1 both halves = plain
  1-day reversal, not an ADR effect.
Verdict: ADR forecasts tomorrow's size, not tomorrow's direction. Wide-down bounce is 2020+ crash clustering (same as
BB+RSI). No edge.

## 2026-12-16 Ten more wheel ideas, round 2 (user list): all refuted or not testable
Final QQQ wheel on current data: 31.28% / Sharpe 1.83 / DD -9.6%, 2020-03..2026-12, EOD ThetaData quotes.

#3 Losing-put exit with cooldown (`wheel_put_stop.py`, new `pstop=(mult, wait)` in `wheel.py`): buy the put back at the
next session's ask once QQQ closes below the strike and the ask >= mult x premium; cooldown = no new put until the old
expiry session; "replace" = new put as usual. Refuted, far worse:
| variant | CAGR | Sharpe | DD | IS | OOS | stops |
|---|---|---|---|---|---|---|
| final wheel | 31.3 | 1.83 | -9.6 | 33.2 | 29.6 | 0 |
| 1.5x or 2x, cooldown | 11.7 | 1.09 | -17.9 | 8.9 | 16.1 | 17 |
| 1.5x or 2x, replace | 14.9 | 1.46 | -12.6 | 13.1 | 17.3 | 17 |
| 3x, replace | 15.0 | 1.47 | -11.0 | 13.4 | 17.1 | 12 |
1.5x and 2x fire on the same days: a 7-day 0.20-delta put closing below its strike is already above 2x. The stop sells
at the low and misses the assignment-then-rebound that earns the wheel's return; the cooldown adds missed premium.

#2 GLD call-spread sleeve (`wheel_gld_spread.py`): GLD close at a 30-session high, buy ~35 DTE ATM call at the ask, sell
1.05 x spot call at the bid, close after 20 sessions. Debit 1.6% of spot, P&L +0.41% of spot. While a wheel put is open:
n 17, +27% on debit t 1.06; any day: n 37, +26% t 1.49, but IS (<=2023) -0.2% n 21 vs OOS +60%: the 2024+ gold boom.
Sleeve at 2% of equity per trade (P&L booked at exit, so vol understated): 34.8 / 1.92 / -10.2 vs 31.3 / 1.83 / -9.6;
zero in 2020-22 (35.4 vs 35.2). Same as GLD shares (wheel + gold mix): regime, not signal. Not adopted.

#5 QQQ vs SPY implied-vol gap (`wheel_ten2_options.py volgap`): gap = (IVq - IVs) - (RVq - RVs), z vs prior 252d;
short QQQ ATM iron fly +-5% wings, long SPY fly, vega-matched, bid/ask on 8 legs. To expiry: every day n 67 -0.45% of
spot t -2.9; z>1 n 25 +0.04% t 0.19; z>2 n 9 +0.19% t 0.63. 10-session exit: -0.22..-0.30% t -2.4..-4.2. At mid z>1
+0.14% t 0.77: costs eat the partial convergence. Refuted.

#8 Double diagonal in a quiet range (`wheel_ten2_options.py ddiag`): quiet = 20d RV < 1y median and |20d ret| < 3%;
short 0.20-delta put+call ~8d, long 0.10-delta ~14d later, all four closed the session before the near expiry.
Quiet: n 80 -0.07% of spot t -1.06 (mid -0.01%); same-strike condor -0.17% t -1.63; diagonal minus condor +0.06% t 1.71.
Every day: diagonal +0.01% t 0.21 (mid +0.07% t 2.16), condor 0.00%. Quiet filter hurts; 4-leg costs eat the mid edge.

#9 Overnight vs intraday split (`wheel_overnight_split.py`, 09:35 marks: cached 5m NBBO mid, else BS at prior-close IV;
only 8 of 107 call-open sessions quoted). Per session, bp of prior close per 100-share unit:
| state | n | shares night | shares day | option night | option day | net night (t) | net day (t) |
|---|---|---|---|---|---|---|---|
| call open | 107 | +23.9 | +5.9 | -1.0 | -3.9 | +22.9 (4.3) | +2.0 (0.3) |
| put open | 628 | 0 | 0 | +4.9 | -1.8 | +4.9 (3.0) | -1.8 (-0.9) |
| shares, no call | 684 | +12.2 | +8.5 | 0 | 0 | +12.2 (3.7) | +8.5 (2.3) |
Calls give back 4% of the overnight QQQ move (39% on up nights; overnight theta offsets the rest), 66% intraday. The
night gap is 2023+ (44.4 vs -9.7 bp; 2020-22 9.5 vs 16.8). Model marks dominate: no change to call timing.

#6 Earnings follow-through (`wheel_ten2_flow.py earn`): no first-hour test (5 of ~165 reaction days have cached 5m bars
or chains; earnings cached for Mag 7 + SNDK only). Fallback: persist = reaction day closed beyond its open in the gap's
direction; ~30 DTE ATM / 5% OTM debit spread at the close ask, out at the bid. Gap >= 5%: persist n 34 r20 -6.4% t -0.35,
fade n 43 +4.0% t 0.25; persist - fade -10.3 pts t -0.43 (3% cut -12.4 t -0.64); persist swings by year (2022 -50%,
2024 +47%). Refuted.

#1 Opening put flow, proxy (`wheel_ten2_flow.py oiflow`; Open-Close not available): 155 wheel put sales, prior-session
put volume within +-2% of the strike (same expiry) / its 20d median, and the OI change. Top - bottom tercile: volume
ratio credit -4.0 bp t -1.42, P&L +9.0 bp t 0.41; OI change P&L +24.8 bp t 1.15 (IV/delta residual +27.1 t 1.26, IS +28.8
/ OOS +15.5). No richer credit, no larger loss. Refuted (proxy cannot separate customer buy-to-open).

Not testable here: #4 premarket option quotes (no historical pre-09:30 quotes;
forward capture only), #7 SOFR futures options (no futures options data), #10 forward paper contest (needs a running
job; no challenger beats the wheel).

## 2026-12-16 Ten wheel ideas on the final QQQ wheel (8 run, 2 blocked by data)

Baseline: the final wheel on current data (2020-03 to 2026-12, $1M) makes 32.63 / 1.83 / -10.78 (2020-22 37.09, 2023+ 29.45). Scripts: `engine/experiments/wheel_partial_backspread.py`, `wheel_roll_straddle_limit.py` (`strike|straddle|limit`), `wheel_earn_weight.py`, `wheel_itm_call.py`, `wheel_delta_bench.py`.

1. Partial +roll (roll 2/3, 1/2 or 1/3 of the lots, hold the rest to expiry, collateral reserved for both): 23.1-25.9 CAGR, Sharpe 1.58-1.69, 5-6 more assignments. Rounding at $208,623 changes nothing. Refuted.
2. Strike reset vs extra time (67 rolls at the replacement's expiry: 26 had a higher fresh strike, 41 lower). Fresh 0.20-delta minus original strike = -0.064% of strike per roll (t -0.76). The original strike (delta 0.29) earns twice the premium and is assigned 19 times against 8. The reset is risk control, not edge.
3. Earnings skip weighted by market cap (shortcut: today's Polygon share count × close, weights within the name set, not Invesco point-in-time). With 6 names, skipping only when w >= 0.08 gives 35.03 / 1.87 / -10.85. With 21 names, w >= 0.10 gives 34.77 / 1.86 / -10.83. Gain almost all in 2023+. Any reporter among the 21 names: 15.6 CAGR. Above w 0.20 the drawdown goes to -14..-15. Tuned in-sample, Sharpe +0.04: weak lead, not adopted.
4. Deep in-the-money call (0.80-0.95 delta, 30-55 days, the cache has no options past 60 days) instead of assigned shares, freed cash in T-bills: 26.4-30.8 CAGR, Sharpe 1.63-1.79. Gets closer to the base as the call gets closer to shares. Forgone dividends not even counted. Refuted.
5. Put backspread (2 lower puts per short put, 3/5/8% below) on every put, on +roll puts only or on high-vol days: CAGR -1 to -4, drawdown often deeper (-12..-15). A protective put at the same budget beats it almost everywhere. Best row, 1 protective put 3% below on high-vol days: 32.36 / 1.91 / -9.68, picked from 18 variants, longs marked at intrinsic. Weak lead.
6. Next-day ATM straddle after wide QQQ days (top decile/quintile of 252d range), close ask to next close bid: -9.4% per trade at ~3 days (t -3.3), -4.0..-4.2% at ~7 days. IV-matched control: -4.1% / -2.8%. The bigger move (1.92% vs 1.46%) is already priced: the straddle costs 2.81% vs 2.27% of spot. At mid no edge either. Refuted.
7. MNQ overnight put spread: not tested. No futures-option data (ThetaData has no futures options, Polygon has none either).
8. Resting entry limit 15:40-16:00 with a 0.10-0.30 delta cancel (151 put sales, 5-min NBBO, filled when a later bid reaches the limit, no trade prints). Fills 57-58%, +0.4-0.8% of premium on fills. Overall -4.8..-5.1% of premium vs selling at the 15:40 mid (t -6.2..-6.6). The delta cancel never fired. Refuted. Side note: the backtest's 16:00 mid is ~3% of premium below the 15:40 mid, so the backtest's fills are conservative.
9. Delta-matched benchmark (QQQ worth the wheel's prior-close dollar delta, rest in T-bills, frictionless): 34.00 / 1.92 / -11.05 vs wheel 32.63 / 1.83. Wheel minus benchmark -1.0%/yr (t -0.5), both halves negative. Mean exposure 0.50 of equity. After spreads the options add nothing measurable: the wheel's return is the exposure its rules carry.
10. Frozen rule on 2012-2019 quotes: not tested. ThetaData is refused before 2020-01, Polygon option quotes start in 2022, and Polygon 2014-19 day bars have no bid/ask.
