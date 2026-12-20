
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

## 2026-12-16 — Ten more wheel ideas (batch 4): none adopted
`engine/experiments/wheel_ideas_batch4.py`, final wheel 2020-03 to 2026-12, base 32.63 / 1.83 / -10.78 (CAGR / Sharpe / DD).
1. +roll as one complex order: the backtest already fills both legs at mid. EOD half-spreads of both legs = $0.049/share,
   3.0% of the new premium, 0.14%/yr of notional at stake (61 rolls, 9/yr). 5-min chains (52 rolls): new put mid drift
   15:40->15:45 -$0.006 (t -0.45), sd $0.10 = 3.9% of premium: leg risk is noise, not cost. Fill rates of complex orders are
   not measurable (no complex-book data). Execution hygiene only.
2. Roll hurdle: net mid credit >= 0/0.05/0.10/0.20% of strike 30.0/30.2/29.9/27.9, Sharpe 1.44-1.56, DD -20; strike drop
   >= 0.25/0.5/1% 24-25, Sharpe 1.50-1.53. More assignments (19-20 vs 15) with the credit hurdle. Refuted (as roll gates).
3. Pin close-out: expiries within 0.25%/0.5% of the strike: 8/13 in 6.8 years. Close-settled model: close-out costs ~5 CAGR
   (27.9/27.6, Sharpe 1.65/1.68). After-hours proxy (assignment decided by the next open, pessimistic): base 22.9 / 1.36,
   + close-out 24.7/24.9 (+1.8..+1.9). Sign depends on the exercise model, n tiny: inconclusive, risk-control only.
4. Calls on half the shares: 13.35 / 1.15 (shares sit longer, no puts while held). Refuted.
5. Call spread after a call-away (0.50-delta / +2-4%, 7-14d, budget 0.25-1% of equity, mid): 32.6-33.5, Sharpe 1.82-1.85;
   best 1% 14d +4% 33.48 / 1.85 / -11.37, 2024 +15.4 vs +11.8. 15 call-aways: within path noise. Not adopted.
6. Stress sizing (loss at QQQ -5% / IV +10 pts <= B x equity, cap 2x) vs fixed lev at the same mean exposure:
   B 2% 25.5/1.84 vs 23.8/1.89; 3% 37.0/1.79 vs 34.6/1.83; 4% 48.6/1.76 vs 45.7/1.79; 5% 58.9/1.75 vs 56.2/1.77.
   +2..+7 CAGR but lower Sharpe everywhere: it levers up in high IV (strikes further OTM), same as the RV-leverage result.
7. Bull call vs bull put spread, same strikes (K2 = 0.20-delta put, K1 = K2 - 2%, 7d, 314 weekly samples): call route
   dearer at mid -$0.03 (t -3.0) and at natural -$0.95 (-92% of the put credit): ITM call legs half-spreads $0.99 vs $0.07.
   Ex-dividend in the window 23/314 (early exercise risk on the short ITM call). Put route always.
8. Customer buy-to-open flow: not testable (Cboe Open-Close is paid; 5-min chains have no volume); the volume/OI proxy was
   already refuted (batch 2).
9. Weekly 0.20-delta / -3% put spread funding a 0.30-delta / +2% call spread, same max loss: per-week return on max loss
   put spread alone +3.31% (Sharpe 1.10), + call spread 25/50/100% of credit +3.81/+4.28/+5.15% (1.21/1.25/1.25); natural
   fills 0.94 -> 1.02-1.05. But the call spread alone is +22.6%/trade with 2022 -17.8%: bull-sample beta, not edge. The book
   (risk 10%: 17-28 CAGR, DD -20) is below the wheel. Refuted.
10. ATM ~7d QQQ straddle the session after the last mega-cap report of each season (27): -18.8% per trade at mid (t -1.33)
   vs -2.1% on all other sessions; implied below prior seasons' realized (14): -24.9%. Refuted.
Fixes (same day), tests 3, 5, 9:
- 3. Point-in-time weights from QQQ's 29 quarterly N-PORT/N-CSR filings on SEC EDGAR (2019-09 to 2026-09), price-drifted between filings. Market-cap variant uses monthly Polygon share counts (split-adjusted, FB before 2022-06-09). Membership from the filings (only PLTR joined, counted from 2024-12-23). Bug fixed: old filings name "Apple, Inc."/"Intuit, Inc.". Real weights: 6 names >= 0.05/0.08 give 34.01-34.17 / 1.80, 21 names >= 0.10 gives 34.24 / 1.82 / -10.82; >= 0.15 drops to ~31.5 / 1.69-1.71 / -14..-15. Yearly walk-forward (best Sharpe on prior data) 2021+: real weights 22.14 / 1.46 (-4.14%/yr vs base, t -1.14), market cap 23.19 / 1.55 (-3.35%/yr, t -0.97); 2021-22 picks "any of 21 names" (78% blocked). Refuted.
- 5. Walk-forward, longs marked at bid. Short at intrinsic: IS best still protective 3% hivol 32.22 / 1.87, OOS 2021+ -0.83%/yr vs no hedge (t -0.92), picks no hedge 5 of 6 years. Short at ask: IS 32.36 / 1.93, OOS -1.98%/yr (t -1.44). The IS Sharpe is hindsight. Refuted.
- 9. Benchmark with 1 bp per dollar traded (no QQQ bid/ask in the bars; real half-spread ~0.3 bp): daily rebalance 33.79 / 1.91, wheel -0.84%/yr (t -0.44); rebalance only past 5% drift 33.73 / 1.91, wheel -0.80%/yr (t -0.41). Turnover ~16x/yr, costs ~0.2%/yr. Both halves negative. The wheel's options add nothing beyond the exposure.

## 2026-12-16 Ten wheel add-ons, batch 5 (wheel_b4_order_assign / wheel_b4_repair_bps / wheel_b4_condor_gap / wheel_b4_rs_corr)
Baseline final wheel 32.63 / Sharpe 1.83 / DD -10.8. Path noise ~±3 CAGR. None adopted.
1. Stale put order cancel + re-pick (151 sales, 5-min chains 15:40-16:00): resting mid+0.25-0.5 spread fills 58%, premium 0.412-0.419% of strike vs 0.4465% at 15:40 mid; re-pick at ±0.03/0.05/0.08 delta fires 2-5% of sales. Walking to the bid costs only 0.004 pts. No edge.
2. Partial assignment (buy back ITM puts at the close before expiry; no expiry-day quotes): 1/3 edge -5.7, 1/2 -8.6, all -14.0. Full assignment beats buyback +4.4% after 20d (t 2.0), both halves. 15 events. No edge.
3. 1x2 call repair after underwater assignment: best 7d halfway strike edge +0.31 (+1.65 / -0.70), Sharpe 1.78, DD -13.4; 30d -12..-17. Refuted (inside noise, worse Sharpe/DD).
4. Bear put spread instead of covered call: edge -11.5..-12.6, Sharpe ~1.0, DD -25..-30. Shares never called away, wheel stops selling puts. Refuted.
5. Covered calls before ex-div: 2 of 28 ex-dates had an open call, neither ITM. Not applicable to 7d calls.
6. Flat + bearish (call) signal, 27 trades: short put +0.07%, bull put +0.11%, condor +0.26% (t 1.28); call side 2020-22 only (+0.23% t 2.5, 2023+ 0.00); ~+0.6%/yr. Refuted, same as jade lizard.
7. Long iron condor after quiet week (~7d, 0.30/0.10): quintile +4.1% (t 0.5, flips by era: -25.5 / +16.8), decile -26% (t -2.4). Refuted.
8. Failed CPI gap fade debit spread (10:30 entry modelled from prior-close IV): CPI n 7 -6.0%; ordinary days +11.3% (t 0.85, flips by era); post-10:30 QQQ -0.07%. Refuted.
9. QQQ call spread + IWM put spread when QQQ leads (20/60/120d, real chains, delta-matched): pair -1.1/-3.9/+1.4% per trade, |t|<0.5; overlay edge -0.85..+0.32 at 1% equity. Refuted.
10. Put size 0.5x/0.75x on COR1M/COR3M 5d jumps (S&P only, no Nasdaq version): vs uniform smaller size -0.5..-6.4 CAGR at matched DD, -0.9..-3.2 at matched exposure. Refuted.
wheel.py gains part=(frac, lag) option (default None, unchanged).
7b. Long condor quiet-week follow-up. Quiet = trailing 5-session QQQ high-low range / close AND condor debit / spot both in bottom quintile (decile) of the prior 252 days. By year: 2020 -39% (n 10), 2021 -20% (n 49, median -101%), 2022 -67% (n 3), 2023 +25% (n 90), 2024 +17% (n 16), 2025 -26% (n 30). Pays only when the move to expiry reaches the 0.30-0.10 wing distance (2021 0.71x, 2023 1.14x); a quiet week does not predict that. 2023+ without top 3 trades +11.5%. Not an era split. Closed.
- 3, fine grid (user asked about real weights, 21 names >= 0.10 at 34.24 / 1.82): 0.085 33.85 / 1.80 / -15.83, 0.09 34.11 / 1.78, 0.095 34.08 / 1.81, 0.10 34.24 / 1.82, 0.105 32.66 / 1.77, 0.11-0.14 31.6 / 1.71 / -14.3. Narrow 0.09-0.10 ridge with drawdown cliffs on both sides; no real-weight threshold reaches base Sharpe 1.83. Not adopted.


### 2026-12-16: ten more QQQ wheel add-ons (`engine/experiments/wheel_batch4.py`, `wheel_after_close.py`)
Final wheel (7d 0.20 put, 0.50 calls down+intra, +roll, exp_same, earnings skip, tie rule, mid fills). Edge = CAGR minus leverage frontier at same max DD (1.0 32.63/1.83/-10.78 .. 1.6 50.91/1.78/-17.28).
1. Sell after 16:00 (120 sales 2022+, 5-min chains + Polygon 1-min prints, no post-close quotes on plan): 16:00 spread $0.046 vs 15:45 $0.027; 15:45 bid beats 16:00 bid +2.39% of premium (t 7.3); prints 16:00-16:15 on 54% of sales (2023+ ~75%); post-close VWAP vs 16:00 mid -0.43% (t -1.8); limit at 16:00 mid filled 32%. Calls n 13 +0.31% (t 1.4). Refuted: sell ~15:45.
2. Five sessions instead of 7 days: 28.77/1.61/-11.36 edge -5.61. Differs only in holiday weeks (21 of 29 holiday sales): bid 1.73 vs 1.53 but 8.76 vs 7.14 days, premium/day 0.194 vs 0.208. Refuted.
3. Strike by implied P(ITM) from neighbouring put prices (target 0.14-0.24): best 0.20 29.42/1.67/-17.23 edge -21.37; assignments 12-19 vs 15 delta rule; worse at every target. Refuted.
4. 1-2 session 0.50 calls on signal days: 1 session 27.31/1.57 edge -16.86 (29 calls, bid 2.86); 2 sessions 25.90/1.59/-13.23 edge -14.18 vs base 20 calls bid 6.04. Refuted.
5. 14d put when 7d share of 2w implied variance high (q 0.7/0.8/0.9 trailing 252d): edge -14.81/-8.34/-4.48; more premium (276-318 vs 258) and days at risk, assignments same, OOS collapses. Refuted.
6. Temporary collar once assigned shares +8-12% over basis: all lose; best put-only +12% edge -1.56; with calls -7.7..-25.6. Refuted.
7. Put butterfly around short strike near expiry: <=1 session never fires; <=2 sessions 14-23 flies, edge -0.38..-1.58. Refuted.
8. Sell half of long put hedge on doubled bid: already tested today (crash-put take, Sharpe 1.90-1.91 vs 1.83, 2020/2022 only, lead).
9. QQQ put vs VIX call spread: already tested today (VIX $0.33-0.51 per $ vs QQQ 0.75-0.82); sharp/slow split not re-run, no VIX chains cached, ThetaData down.
10. Bull put spread only while covered call open (120 sessions): 0.10/0.02 7d x2 edge +1.36; best 0.30/0.15 14d x2 36.73/2.01/-8.81 (IS 39.18/2.10, OOS 34.44/1.93) edge +4.11, 18 spreads all winners, -20% gap stress 10.1% equity. Small-n lead, inside path noise ±3, not adopted.
## 2026-12-16 — Ten wheel ideas (batch 6): none adopted; double calendar = mid-fill-only lead
`engine/experiments/wheel_ideas_batch6.py`, final wheel 2020-03 to 2026-12, base 32.63 / 1.83 / -10.78 (CAGR / Sharpe / DD).
1. Put by effective price (strike - premium + fee): base 20-delta discount avg 3.38% (p10/50/90 2.03/3.17/5.09%).
   Min-discount floors 1-4%: 22.7-27.8 / 1.08-1.45 / -17..-26. Refuted.
2. Call strike where strike + premium clears cycle basis (plain or call-credit-adjusted): 23.2 / 1.17 / -29;
   block variants 24.15 / 1.15 / -36.4 (2022 -25..-33 vs +28). Refuted.
3. Package close of deep ITM call + shares at time value <= 0.05-0.2%: 31.3 / 1.77 / -14; <= 0.4%: 30.6 / 1.77 / -11.8.
   Only 1.5-2 sessions earlier, 7-13 times. Refuted (no dividends/early exercise in engine).
4. Post-assignment put spread 3-5 sessions: QQQ after assignment +0.89/+2.20/+2.79% at 1/3/5d vs +0.07/+0.22/+0.37% all
   sessions; losses don't cluster. All variants 30.3-31.75 / 1.79-1.83. Refuted.
5. Put-spread wing by protection in fixed selloff under debit cap: best 32.38 / 1.85 / -10.98 (cap 10% of premium, -10%
   scenario) beats fixed -2/-3/-5% wings (29.3-30.6 / 1.80-1.82) but ties base. Not adopted.
6. Double calendar (7d 0.25-delta put + call short, same strikes ~30d long, close at 7d expiry), 288 weeks, $0.65 x 3 legs/side:
   mid fills: double +3.38%/wk on debit t 2.31 (2020-22 +2.31, 2023+ +4.08), quiet weeks +4.43 t 2.45; put cal +3.38 t 1.14,
   call cal +4.06 t 1.35. Overlay 2% of equity/week: 34.29 / 1.96 / -12.73; quiet 33.83 / 1.93 / -9.97.
   Natural fills: double -1.28 t -0.89, quiet +0.30, put/call alone -1.1/-1.3. Edge lives inside the spread: lead only
   if live fills reach mid on 4-leg orders; not adopted.
7. XND-style call spread against shares (QQQ chain proxy, delta-matched): 20.3-22.0 / 0.97-1.05 / -23..-33. Shares never
   leave, cycle stops. Refuted.
8. Earnings hedge, 162 mega-cap reports (AAPL MSFT NVDA AMZN META GOOGL), per $1 debit: stock ATM/-5% put spread pays
   $0.25 per -1% QQQ (corr -0.49), QQQ ATM/-3% $0.45 (corr -0.81); natural fills stock -0.21/$ t -3.43, QQQ -0.06.
   QQQ spread offsets the ETF loss ~2x better; neither pays for itself. Refuted.
9. ZEBRA (2x 0.70-delta, 1 ATM, ~60d) vs 0.90-delta call vs shares, 20-session hold, 213 entries: minus shares zebra
   -0.35% (mid, t -5.0) / -0.85% (nat); deep call -0.21% / -0.52%. Time value 1.43% vs 1.26% of spot. Refuted.
10. Cap next put strike at old strike after rally (+1/+2/+3/+4%): 31.21/1.81/-9.60, 30.31/1.76/-9.72, 31.24/1.78/-10.82,
   31.86/1.81/-10.80; premium given up 1.57-0.66%/yr; ITM expiries 6->1 at +1%. Refuted.
6b. Double calendar robustness (user: QQQ combos fill at mid live). Fill = fraction of the way mid (0) -> natural (1).
   Short delta 0.15: +4.62%/wk on debit t 3.12, fill 0.10 +4.13 t 2.83, 0.25 +3.43 t 2.38, 0.50 +2.33 t 1.64;
   2% overlay 34.98 / 2.00 / -11.59 (fill 0.25: 34.37 / 1.95). Delta 0.20: +3.89 t 2.81, 2% 34.58 / 1.99 / -12.29.
   Delta 0.25: +3.38 t 2.31; 0.30-0.35 weaker (t < 1 at fill 0.25). Smooth in delta: lower is better.
   Delta 0.25 sizing: 1/2/3/5/10%/wk all weeks 1.91/1.96/2.00/2.02/1.91 Sharpe, DD -11.8/-12.7/-13.6/-15.4/-20.1;
   quiet weeks only 5% 35.52 / 2.01 / -9.68. Worst week -75% of debit, p5 -39%, avg debit $9.80.
   By year (0.25, mid): 2020 +7.6, 2021 -2.3, 2022 +1.7, 2023 +0.5, 2024 +6.6, 2025 +8.5, 2026 +1.7 %/wk.
   Candidate: 0.15-delta double calendar, 2-3% of equity/week, if fills stay within ~25% of half-spread. Not in live.
6c. Double calendar tab on the QQQ wheel page `engine/reports/qqq_wheel.html` (4th tab, notes in "Strategy, in full"):
   0.15 delta, 1% of equity/week, all weeks, mid fills: 33.84 / 1.93 / -11.19 vs wheel 32.63 / 1.83 / -10.78 (2%: 34.98 / 2.00 / -11.59), 263 weeks.
   Built by `wheel_ideas_batch6.py dcalpage` -> qqq_wheel_dcal_chart.json, chart_html.py, then tabs_html.py with the 3 existing tabs
   (earn, spread, p20 pages; page + tabs_html.py taken from branch deck/rotation-ckl-366d, commit 150b88b, not yet on main).

### 2026-12-16: wheel ideas batch 8c, other ten (`experiments/wheel_ideas_batch8c.py`)

Final wheel 32.63 / 1.83 / -10.78 (CAGR / Sharpe / DD), 2020-03..2026-12. Edge = CAGR minus the 0.5-1.6x lev frontier at the same DD.
1. Skew exit (buy back the put next session when 30d 0.10-delta minus ATM put IV jumps above its 252d q, ATM steady): no warning.
   -3% weeks preceded by a q0.80 signal 28% vs 32% base rate; q0.95 signals were followed by +1.98%/5d. Edge -0.3..-25. Refuted.
2. Calls half 7d / half 14d: 29.37 / 1.75, edge -2.7; all 14d 26.23 / 1.49, edge -11.9. QQQ +0.87%/10d after a 7d call-away vs +0.48 staggered:
   no rebound kept. Refuted.
3. Put opened the session before a likely call-away (call ITM >= 0/1/2%): 9-13 events, 0-1 reversals, edge -0.7..-1.3. Refuted (no gain).
4. Broken-wing put fly instead of the weekly put (credit only, max loss = R x equity): best Sharpe 1.17 (+1%/-5% R 0.05), edge -14..-48. Refuted.
5. Standard monthly within one session of the weekly pick: only 11 of 160 sales; premium/day $0.299 vs $0.260, spread same;
   forcing it 32.68 / 1.84, edge +0.05 = noise. 5-min size data not cached for the monthlies. No change.
6. Passive mid vs marketable (5-min NBBO, fill when a later bid >= limit): 10:00 mid fills 80%, fills trail mid +5 min by 7.1% of premium
   (adverse selection), all orders incl. misses sold at 15:55 = -7.5% vs hitting the 10:00 bid; 15:00 -4.3%. Proxy fill rule overstates
   adverse selection (no queue data), but marketable never loses here. Live uses mid combos; not changed.
7. Monthly ~45-60d call spread (0.50 delta / ~+10%) funded by f of last month's net option income: f 0.25 32.96 / 1.86 / -10.46, edge +1.30;
   f 0.10 +0.99, f 0.50 +0.66. Rallies pay the debit (net +$118k on $377k spent) but within ~±3 path noise. Weak lead, not adopted.
8. Pre-FOMC ATM straddle 10:00 -> 13:55: ask->bid -2.30% (t -4.7), mid -0.61%; other days -3.12% / -0.29%. Both eras negative. Refuted.
9. Rates selloff (TLT 20d <= -3% and QQQ 20d < 0), 30d put spreads at the same debit: TLT offset 46-92% of the 4 losing wheel holds vs QQQ
   12-23%, but edge TLT -2.8/-5.7, QQQ -3.7/-8.1. Refuted (TLT best of the two, still below plain leverage).
10. CAD account, 6C call spread ATM/+2% monthly (modelled BS, 1.1 x RV, 1 tick + $2.50/leg): corr QQQ vs CAD/USD +0.18; hedge 0.25-1.0x
   costs 0.24-1.39 edge, Sharpe 1.84 -> 1.83. Refuted (confirms earlier CAD finding). No CME 6C quotes cached: modelled only.

## 2026-12-16 — Ten wheel ideas (batch 10): none adopted
`engine/experiments/wheel_ideas_batch10.py`, final wheel 2020-03 to 2026-12, base 32.63 / 1.83 / -10.78 (CAGR / Sharpe / DD).
1. Wait N sessions after put assignment before the first call: 1/2/3/5 sessions 31.59/1.77, 31.12/1.74, 30.11/1.65,
   28.65/1.55 (DD -11..-16). QQQ +0.89%/+1.13% in the 1-2 sessions after assignment, t < 1.3. Refuted: write at once.
2. First put after call-away at the old call strike, if its delta is in a band: 0.15-0.30 32.47/1.83 (3 of 15 in band),
   0.10-0.35 32.45/1.83, 0.10-0.50 31.24/1.69/-18.5. Tie at best; refuted.
3. Buy back OTM calls when the call signal clears, only if ask < k x entry credit: k 1.00/0.75 31.4-31.8 / 1.65-1.68 /
   DD -18..-20 (12-14 buybacks: the stock keeps falling after the signal clears); k 0.50/0.25 = base (1-2 buybacks). Refuted.
4. Strike touch: 160 puts, touched 18%, ITM at expiry 9%, 52% of touched end ITM, loss 122 bp of strike if touched.
   RV touch-odds terciles net +33.6 / +18.1 / +10.6 bp per put (top tercile t 0.79): every tercile still pays, so skipping
   the top tercile cannot help (gate run 3.37% CAGR on 8 trades = gate bug, ignored). Refuted.
5. Bear put spread 30d 0.40/0.20 on weak breadth (QQQ <= 2% off high, QQQE/QQQ 20d <= -3%): n 16, +37%/debit t 0.78,
   1% overlay 33.75/1.86/-9.35. On QQQ falling (3% under 20d high) n 39 -20.7% t -0.88, 50d cross -4.7%; placebo every 21st
   session -24.8%. Breadth beats placebo but n 16, t < 1: weak lead, not adopted.
6. Put stop (ask >= 2x/3x entry) then cash vs 0.30/0.15 7d bear call spread on further weakness: stops 10.7-15.5 / 1.24-1.34;
   the call spread loses on top (36 spreads -$26k at 1% max loss, 11 rebounds > 2% cost -$89k). Refuted twice over.
7. Put credit hurdle vs T-bill yield: 1x never binds; 2x/3x/4x/6x 31.6/1.80, 29.9/1.80, 28.2/1.73, 27.1/1.67. Refuted.
8. Covered calls sized to a net delta target 0.6/0.7/0.8 or half the lots: 11.7-22.4 / 1.17-1.41. Refuted: all lots.
9. Hedge refresh on vega decay vs fixed roll (3% OTM 30d put, same budget): fixed 21-session 29.83/1.96/-9.51;
   vega < 0.4-0.7 x entry 29.9-31.0 / 1.89-1.92; fixed 10/15 sessions 1.92/1.87. Vega trigger no better than the calendar.
10. Sell the protective wing (-3%/-5%) when the short put is under 0.10/0.05 delta: -3% held 29.96/1.81, sold < 0.10
    30.25/1.83 (71 wings, $34k recovered, no payout given up), -5% 30.6-30.7/1.79-1.80. Selling helps the wing a bit;
    the wing itself still costs ~2.4 CAGR vs no wing. Not adopted.
### 2026-12-16: wheel ideas batch 14 (list 5, items 1-10) (`engine/experiments/wheel_ideas_batch14.py`)

Final QQQ wheel base 32.63 / 1.83 / -10.78 (CAGR / Sharpe / DD; 2020-22 37.09, 2023+ 29.45). Sharpe first.
1. Whole-cycle delta ranking (fixed 0.10..0.40 wheels, each completed put-to-flat cycle scored by trailing log rate or
   cycle Sharpe, best delta used next): 126d rate 26.96 / 1.49 / -14.77, 252d 27.23 / 1.50 / -21.89, 504d 28.44 / 1.52,
   252d Sharpe 27.70 / 1.65 / -10.47, 504d Sharpe 23.35 / 1.33. Fixed 0.20 already the best fixed delta (0.10 1.41,
   0.25 1.60, 0.30 1.33). Refuted: past cycles don't pick the next delta.
2. Fresh call signal after a worthless call expiry (no new call until the signal clears once): 34.44 / 1.82 / -10.78,
   gain all 2020-22 (41.11 vs 37.09), 2023+ 29.78 vs 29.45. Sharpe -0.01, CAGR +1.8 inside path noise ±3. Not adopted.
3. Per-lot call strikes: n/a. Puts sell only when flat, so shares always come from one assignment with one basis.
4. Prior-session volume screen on the picked strike: >=10 32.43 / 1.83, >=50 32.48 / 1.83, >=200 25.10 / 1.51,
   >=1000 15.36 / 0.92. The 0.20-delta strike almost always traded the day before; screening moves the pick off delta
   without narrowing spreads (puts 2.89% vs 2.89-3.09%). Refuted.
5. Quote sync: chain5m has per-row 5-minute mark timestamps (no quote time, no underlying), chain1m sparse. Test with
   QQQ 5-min bar closes, 154 put sales at 15:45: spot stale 5 min (QQQ moves 8.7 bp) picks another strike 15.6% of the
   time, stale 15 min 29.2%, but the true-delta error is 0.006-0.007 vs 0.006 synced and premium differs 0.06-0.20 bp of
   strike. Harmless: a stale spot just picks the adjacent strike. No change.
6. Partial ITM call buyback: repeat (wheel-buyback-timing, batch 7 split calls). Not rerun.
7. Deep ITM put buyback + buy stock vs assignment: repeat (batch 5 partial put buyback -5.7..-14, batch 8). Not rerun.
8. Put stops: ask >= 2x premium 11.61 / 1.31 (39 stops); QQQ close below strike 13.16 / 1.36, -1% 14.44 / 1.37,
   -2% 21.27 / 1.60, -3% 23.29 / 1.70; 3-session cooldown slightly worse. Exit split: almost every stop is a stock-loss
   exit (repriced at entry IV), IV-only stops 1 per run; held-to-expiry would have been better in both classes (every
   variant "saved" $-44k..-184k). Stops sell the bottom of short drops the +roll already handles. Refuted.
9. Two-stage stops (half then rest): px 0/-2% 15.86 / 1.51, px -1/-3% 17.61 / 1.62, ask 2x / px -2% 15.04 / 1.57,
   ask 2x / 3x 12.06 / 1.35. Better than one-stage at the same first trigger, all far below base. Refuted.
10. Roll completed lots on partial fills: live-logic review only (backtest has no partial fills). `wheel_live.py`
   ~185-195: a partial +roll buyback prints "Buyback f/n filled: no new put until it is closed" and returns; more than
   one short QQQ option makes it refuse. Selling a put for the f closed lots would leave two short puts and the runner
   would then refuse every later step, so the current stop-and-finish behaviour is the safe one. No live edit.

## 2026-12-16 — Wheel ideas batch 8 + 9 (17 add-ons): none adopted; covered strangle and bear put spread hedge = leads
Base: final QQQ wheel 32.63 CAGR / 1.83 Sharpe / -10.78% DD. Add-on legs mid fills, $0.65/contract, overlay on base equity.
`engine/experiments/wheel_ideas_batch8.py`, `wheel_ideas_batch9.py` (batch 9 reuses batch 8 helpers).

Batch 8:
- Weekend close Fri / reopen Mon: 132 weekends, -0.02%/strike t -0.35; 32.08/1.84; delta/RV/Friday-down filters |t| < 1.1. Refuted.
- Credit per gamma / per 3%/5% shock loss: monotone in delta, all pick ~0.24 delta: 30.15/1.68/-17.35. Residual richness vs a
  log fit across strikes: 23.7-23.9/1.41-1.42. Refuted.
- Defend threatened put (calendar / close / lower put), threshold spot/K 1.01/1.00/0.99: all lose, DD worse (best 31.98/1.82/-13.86). Refuted.
- Call backspread after selloff: -3%/5d 39 trades +9.7%/$ max loss t 1.15, wheel + 2% risk 33.95/1.87/-10.96; -5%/5d 33.32/1.85;
  -8%/10d loses. Bull call spread worse everywhere (DD -13..-17). Weak, not adopted.
- Trailing protective put in share phases beats fixed strike at same premium (23.6/1.65 vs 21.7/1.48) but every hedge loses to no hedge. Refuted.
- Mega-cap earnings gap + first-hour break, debit spread: +7.8%/$ t 2.37 at mid, +0.8% at natural fills (42 events, 2023+ 3.6% mid);
  ordinary gaps -6% natural. Mid-only, refuted.
- Close puts at blackout start: 32.22-32.36/1.83-1.84, DD -9.9. Tie.
- Daytime 0.20/0.10 put spread (10:00->15:55): +0.44% mid t 1.46, -2.65% natural; overnight no better. Refuted.
- Premium floor after costs: 3-12% floors lose (15-31.6 CAGR), 20% = base. Refuted.
- 0.5x 30d 3%/10% bear put spread hedge: hold 31.28/1.94/-9.32 (Sharpe +0.11, CAGR -1.35); reset at 70% of width 31.61/1.93/-7.75
  (9 resets), 60/80/90% no better. Hedge = Sharpe lead (above the 3% OTM put lead 1.87); reset rule = noise.

Batch 9:
- Call spread instead of the put when 7d ATM IV < k x HAR-RV: spread - put -0.18%/notional t -2.05 (k 1.0), QQQ-down weeks
  spread -$820k vs put -$156k; overlay 29.1-31.8. Refuted.
- 45d 5% OTM 0.5x long put (cache has no 90d): always 28.73/1.97/-9.29; only when IV in bottom 20/33% of 252d: 30.3/1.75-1.76.
  Low-IV timing refuted; always-on = insurance (Sharpe up, CAGR -3.9).
- Covered strangle (0.20-delta put same expiry as each covered call in share phases): 34.48/1.90/-9.84, both halves up
  (20-22 +2.8, 23+ +1.2); only 20 puts, all won (+0.51% of strike, worst +0.29%) so the tail is unsampled. 0.10 put 33.48/1.87.
  Lev 1.1 plain 35.55/1.82/-11.75. Candidate, n too small.
- Post-FOMC iron fly at 15:15 (nearest weekly, 2% wings): 53 days, same-day -0.98%/$ t -0.58, next-day -21%; implied-vs-past filter no help. Refuted.
- VIX1D/VIX (prior close) for the 10:00 put spread, 2022-05+: carries over to QQQ (corr with |move| QQQ 0.31, SPY 0.33) but
  quartiles flat (0.4-1.2%), OOS split 1.00% t 1.45 at mid only. Refuted.
- Recycle puts at ask <= $0.03/0.05/0.10 a session early: 32.88/33.06/32.75, Sharpe 1.84-1.85, worst -$21.6k..-31.8k. Noise.
- Long upside call on covered calls: +2% one week later 33.35/1.81, same expiry 32.72/1.82, +4% lower. Refuted.

## 2026-12-16 — Covered strangle deep dive (engine/experiments/wheel_strangle.py)
Batch 9 lead: a 0.20-delta 7d put next to each covered call (contracts = call contracts), overlay with mid fills, $0.65/contract, intrinsic settle.
- Events: only 20 puts (every covered call the base sells sits in a share phase; 15 phases, 801 sessions). Strikes 2.1-5.4% OTM, worst QQQ move to expiry -3.96% (2020-09), all 20 win, +0.28..+0.78% of equity each. 20 wins is a small sample, not proof of safety.
- Placebo: 20 random-week 0.20 puts sized the same, 500 draws. Inside share phases median Sharpe 1.85, p95 1.89, p(>= real 1.90) 0.000; any week median 1.83, p 0.002. So the call-week timing beats random weeks, but the gain over random weeks is small (+0.05 Sharpe); most of the gain is the short-put premium itself.
- Every week of every share phase (7d put whenever none is open, contracts = shares / 100, 172 puts):
  - 0.10 delta: 38.22 / 1.97 / -9.76, 2020-22 44.01, 2023+ 34.13, win 98%, worst -$38k (2024-07-12).
  - 0.20 delta: 43.54 / 2.04 / -10.78, 2020-22 50.81, 2023+ 38.46, 2022 37.4, 2024 16.4, win 95%, worst -$91k (2025-11-11). Every calendar year positive.
  - Compare plain wheel lev 1.3: 41.63 / 1.80 / -13.73.
- Risk: put notional ~0.95x equity on top of 1x shares, so share phases carry ~2x gross downside. A next-day gap costs the put leg (BS at 1.5x IV) -10% gap 8.5% of equity, -20% gap 18.4%, on top of the shares' own loss (about -28% / -38% total). The sample starts 2020-03, so it holds no crash inside a share phase. The overlay settles losses at intrinsic and doesn't model assignment doubling the share count.
- Same family as the stale "held-shares put" memory (that was x2 / spread on held-no-call days, DD -16). This x1 every-week version keeps DD at -10.78.
- Verdict: candidate (best Sharpe add-on so far at unchanged DD); not adopted. Needs an in-wheel path simulation (assignment adds shares) and a margin / buying-power check before any live use.
- Bull put spread version (same every-share-week setup, sell put + buy lower put, same 7d expiry; CAGR / Sharpe / DD; put leg loss on a next-day -10% / -20% gap at 1.5x IV, % of equity):
  - naked 0.20 x1: 43.54 / 2.04 / -10.78; gap 8.5 / 18.4. naked x2: 55.11 / 2.16 / -14.58; gap 17.0 / 36.9.
  - 0.20/0.10 x1: 37.67 / 1.93 / -11.32; gap 2.4 / 3.7. x2: 42.83 / 1.99 / -11.87; gap 4.8 / 7.3.
  - 0.20/0.05 x1: 40.18 / 1.97 / -11.26; gap 3.6 / 6.1. x2: 48.01 / 2.04 / -13.x.
  - 0.10/0.02 x1: 36.59 / 1.92 / -10.18; gap 3.8 / 7.0. x2: 40.62 / 1.97 / -11.88; gap 7.6 / 14.0.
  - The insurance put costs ~3 CAGR and ~0.07 Sharpe and cuts the crash loss about 3x. Picked 0.20/0.05 x1 for the page: every year positive, worst week -2.27% of equity (2021).
  - Added as the 5th tab of engine/reports/qqq_wheel.html (wheel_strangle.py page -> qqq_wheel_strangle_chart.json, chart_html.py, tabs_html.py with the 4 existing tabs unchanged). Candidate, not in live.
## 2026-12-16 — Ten wheel ideas batch 3 (user list), five new tests on the final QQQ wheel
`engine/experiments/wheel_ideas_batch3.py`, output `engine/reports/wheel_ideas_batch3.txt`. Baseline final wheel 32.63 / 1.83 / -10.78
(CAGR / Sharpe / max DD), 160 puts, 15 assigned. Already covered elsewhere, not rerun: reused 35-45d hedge (#4, `xnd_xsp.py`), real XND
quotes (#9, 2025 only, Theta terminal down), QQQ/SPY vol-gap iron fly (#10, batch 2), deep ITM call for shares (#7, `wheel_itm_call.py`;
6-12 month chains not cached, chain_eod holds DTE <= 60).
- #2 Strike by premium minus expected loss (empirical QQQ h-session returns 2016-12+, raw or vol-scaled; max (mid - E[payoff]) / strike):
  0.10-0.30 delta 27.4-28.0 / 1.50-1.51 / -14..-20, 0.15-0.25 30.2 / 1.69 / -17. Assignment rate up (11-13% vs 9.4%). Refuted: the
  rule drifts to richer, nearer strikes that lose more than they collect.
- #3 Protection under pressure (put reaches >= 0.35 / 0.45 delta, buy same-expiry put 2-4% below at mid): 31.2-31.6 / 1.78-1.82,
  DD -9.3 at 0.35/2% (vs -10.8). Buy back outright: 11.5-15.1 CAGR. Always-on wing: 29.1-30.3 / 1.79-1.80. Conditional beats always-on
  by ~1-2 CAGR but still -1.1..-1.4 vs no hedge, Sharpe not higher. Refuted.
- #5 Call spread over shares (buy same-expiry 0.10/0.15/0.25-delta call with each 0.50 call): +0.0 / +0.2 / +0.4 CAGR, Sharpe 1.83-1.84,
  DD -10.0..-10.1. Noise (15 assignments only); long call marked at intrinsic. Not adopted.
- #6 Calls only when the 0.50-delta 7d call IV > its 20d / 60d median: -0.07 / -0.20 CAGR. Blocked days are the ones where QQQ kept
  falling (5d fwd -0.56 / -0.80% vs +0.57% kept): the filter skips the best call days. Refuted.
- #8 FOMC/CPI calendar (sell ~7d ATM straddle, buy ~21d, prior close -> event close, 104 events 2020-03..2026-12): mid +0.13% of spot
  t 3.9, executable -0.04% (t -1.1). "Rich" 7d/21d (> prior-event median): mid +0.18%, exec -0.01%. Outright short near straddle exec
  +0.04..+0.10%, t < 1. Post-hoc subset rich CPI (n 20): exec calendar +0.18% t 2.2, short straddle +0.43% t 2.7, both halves positive
  (<=2022 n 11, 2023+ n 9); chosen after seeing the split, small n: weak lead only, not tested as a wheel sleeve.
- #8 follow-up, CPI sleeve on the wheel (`wheel_ideas_batch3 cpi`, `engine/reports/wheel_cpi_overlay.txt`): k x wheel equity in straddle
  notional per CPI event, P&L compounded into equity, margin not modelled. (First write-up added P&L as flat cash, which diluted
  2023+ and wrongly said "2022 only, refuted".) Compounded: rich short x0.5 33.47 / 1.87, x1 34.31 / 1.91 / -10.36 (2023+ 30.97 vs
  29.45), x2 35.99 / 1.96 / -9.94 (2020-22 40.93, 2023+ 32.48); all-CPI calendar x2 33.86 / 1.88. Positive in both eras: lead.
- When the CPI short straddle makes money (`engine/experiments/cpi_straddle_why.py`, `engine/reports/cpi_straddle_why.txt`,
  53 CPI 2020-03..2025-10, exec bid/ask, % of spot): all +0.21% t 2.72 hit 74%; implied 1.87% vs mean |move| 0.92%.
  Not about hot CPI: headline surprise (MoM minus prior 3-month mean, no consensus data, revised FRED) cooler +0.14 / inline +0.33 /
  hotter +0.17, corr +0.10; core cooler +0.33 / hotter +0.11. It wins when the move stays inside the implied move (46/53, +0.34%);
  loses -0.62% on the 7 that break it. Best when 7d IV is high (+0.54% t 3.4 hit 89%) or 7d/21d rich (+0.43%), YoY >= 4% +0.37%.
  Placebo, same trade on 1425 non-event nights: +0.012% t 0.77, high-IV tercile -0.02%; CPI in the same high-IV bucket +0.39%
  (n 24). CPI 2023+ +0.27% t 2.37, <=2022 +0.16% t 1.49. So the edge is CPI-day overpricing (implied/|move| 2.04 vs 1.80 on
  ordinary nights), not generic VRP. Worst 2023-11-14 -1.15% (QQQ +2.15% vs implied 1.24%). Candidate, not adopted.
- CPI sleeve exit time + iron fly (`wheel_ideas_batch3 cpi`, `engine/reports/wheel_cpi_fly.txt`; buyback from ThetaData 5-min
  NBBO, 2 of 53 events missing; wings = EOD strikes nearest spot x (1 +/- w), same expiry, bought at ask, sold at bid). Rich CPI
  nights (n 20), per $ notional / sleeve on the wheel:
  - straddle bought back 09:35: -0.06% <=2022, +0.17% 2023+; x2 32.95 / 1.85. 10:00 x2 33.46 / 1.87. 12:00 x2 35.35 / 1.94.
    Close x2 35.99 / 1.96. The open is the worst exit: the post-release IV crush is not done at 09:35 and the spread is wide; hold to the close.
  - iron fly 2% wings x2 33.17 / 1.86; 3% wings x2 34.11 / 1.90, x4 35.58 / 1.95; 5% wings x2 33.57 / 1.87 (5% wing quote
    missing on 32 of 53 events, 3% on 9: treated as no trade, so fly rows understate a little). Fly bought back at 09:35 loses.
  - max loss of the 3% fly = wing width - credit: mean 1.5%, max 2.2% of notional. Fly3 x2 (worst case ~4.4% of equity, capped)
    34.11 / 1.90 vs naked x1 34.31 / 1.91 (uncapped, a 5% gap ~ -3.1%, 10% ~ -8%): same return per unit of tail, fly caps it.
  Verdict: hold to the CPI-day close; if adopted, 3% iron fly x2 on rich nights. Candidate, not adopted (n 20).

## 2026-12-16 CPI sleeve standalone (no wheel) + qqq_wheel.html tabs
Sleeve alone, cash idle between events (no T-bill), 2020-03..2026-12, compounded at k x equity notional:
- rich short straddle: x1 1.27% CAGR (Sharpe 0.90, DD -1.15%), x2 2.53%, x4 5.04%
- all CPI short straddle: x1 1.65%, x2 3.31%, x4 6.61%
- rich 3% iron fly: x1 0.56%, x2 1.11% (Sharpe 0.74, DD -2.18%), x4 2.22%; all CPI fly x2 0.81%
Small alone: ~3 rich (8 total) nights a year. Its value is as an add-on (wheel x1 straddle 34.31 / 1.91 vs 32.63 / 1.83).
Added as tabs 5-6 of engine/reports/qqq_wheel.html (`wheel_ideas_batch3.py cpipage`). Candidate, not in live.

## 2026-12-16 CPI straddle sleeve = data artefact (cpi_iron_fly.py)
EOD chains drop deep-ITM legs on release day; cpi_straddle_why.py skipped events with a missing leg = mostly big-move days (15 of 68, incl. 2022-09-13 -5.48%, 2022-11-10 +7.38%). Missing leg now priced from the other side at the same strike or intrinsic. All 68 events: naked straddle -0.060% of spot/trade (t -0.54, win 59%, worst -4.46%); iron fly wings 1x/1.5x/2x implied, 3%/5% OTM all negative (t -0.7..-2.3), lose 2020/2022/2024/2025, win only 2023. Standalone 1-3% risk sizing: CAGR -0.7..-2.1. On wheel: naked x2 30.83 / 1.69 / -10.82 (old 35.99 / 1.96 was clipped data); best fly 5% OTM 1% risk 32.38 / 1.83 tie. Refuted. Risk: same missing-leg skip may bias other event-straddle studies (FOMC etc.); recheck any lead built on "skip if leg missing".

## 2026-12-16 High-vol put-write standalone, interim OOS (hivol_putwrite.py, CACHED_ONLY, 10 of 200 new names)
Frozen rule from hivol_strangle (39 names): 7 DTE 0.20-delta put, Friday close, RV20 60-80%, put IV 0.8-1.0 or ret20 <= -15%, bid less $0.65, held to expiry. Point-in-time screen 1,311 names; new names = top by screened weeks (RUN MRNA CRSP AG MP NTLA TWST COIN ENPH XPEV W so far). Per trade on spot [IS <=2023 | OOS 2024+]: old RULE 0.48% t 1.95 | 1.20% t 15.5; new RULE 0.17% t 0.65 | 0.22% t 0.90; new not-rule -0.20% | 0.21%: the rule picks nothing on new names OOS (0.22 vs 0.21). New iv 0.6-0.8 OOS 0.34% t 2.2 but -0.23% IS. Worst new trades COIN -13%, XPEV -12%, 1st pct -9.3%. Book on 10 new names (0.6 names/week avg): Sharpe 0.25-0.44, too thin to judge. Interim verdict: lead does not replicate; the 2.42 Sharpe came from the 39 names it was fit on. Full fetch (~18 h) still running; rerun CACHED_ONLY=1 when done.

### Update: 35 new names (NEW=150 CACHED_ONLY=1, 2,016 new trades)
Per trade on spot [IS | OOS 2024+]: new RULE 0.17% t 1.15 | 0.18% t 1.07; new not-rule -0.11% | -0.02%; new all -0.01% | 0.04%. Rule spread vs not-rule ~0.2%/trade, t ~1, about 1/6 of the 1.20% the 39 fit names showed OOS. IV 1.0-1.2 IS 1.05% t 4.6 but OOS 0.58% t 0.87 (n 28). Book N 10 skip earn: 1.4% CAGR / Sharpe 0.46 / DD -5.8% (1.6 names/week); N 5 2.4% / 0.46 / -10.2%; QQQ 17.0% / 0.80; PUT index 8.8% / 0.76. Worst trades FUTU/BILI -17%, 1st pct -12.9%. Semis lose (-18% sum). Verdict: refuted as standalone; the 2.42 Sharpe was fit on the first 39 names. Fetch continues; no reason to wait for all 150.

### Update: 41 new names (2,373 new trades)
New RULE [IS | OOS 2024+]: 0.17% t 1.28 | 0.01% t 0.07 (no earn -0.04%); not-rule -0.07% | 0.02%: OOS the rule spread is gone. Book N 10 skip earn 0.8% / 0.22 / -7.8%, OOS -0.5% / -0.09; 2026 -5.1% (MSTR -20% on 2026-11-13). IV 1.0-1.2 OOS 0.80% t 1.61 n 38, IS 1.13% t 6.2: thin; book OOS 0.1% / 0.14. Refuted, stronger than at 35 names.
### 2026-12-16: wheel batch 7 (`engine/experiments/wheel_ideas_batch7.py`), base 32.63 / 1.83 / -10.78
User list of 10. Already tested, not re-run: put-spread collar (call-funded put spread -1..-8), CPI/FOMC hedge and close/reopen (macro skips lose, event spread net P&L < 0), IV-rich butterfly (smile mispricing dies at bid/ask), SPY vs QQQ hedge (XSP 0.43-0.50 per $ vs QQQ 0.75-0.82). Untestable: MNQ overnight puts and VIX put spreads (no MNQ/VIX chains cached, ThetaData down), order clips (no quote sizes or fill log).
- 3 split calls (rest at 0.50): 25/50/75% of lots at 0.25 delta 23.40/25.71/28.82, Sharpe 1.57-1.65; at 0.10 19-24; uncovered 12.9-18.1 (Sharpe 1.16-1.42); all at 0.25 30.03/1.54/-14.13. 12-23 partial call-aways. Every split loses: kept shares miss the next put cycle. Refuted.
- 4 put delta at the next open (today's spot/IV, T minus the overnight gap): every day 29.24/1.58/-21.63; weekend/holiday only 30.94/1.74/-12.88. Strikes move +0.12..+0.21% of spot closer to the money. Refuted.
- 7 wing on a share of the put lots, leverage matched on the loss at a -10%/-20% gap below the strike: -3% wing on 25% x1.27 39.87/1.81/-13.16 vs plain x1.25 40.08/1.81/-13.26; on 50% x1.54 46.81/1.79/-16.11 vs plain x1.5 47.84/1.79/-16.08; more hedged lots and leverage lower Sharpe (1.68-1.76). -5% wing the same. Equal to plain leverage at best. Refuted. All lots share one strike, so hedged and unhedged lots get assigned together.
Verdict: nothing adopted.
## 2026-12-16 — Wheel ideas batch 8
`engine/experiments/wheel_ideas_batch8b.py` (`match bw early flex fomc biddelta jade cal3`). Base 32.63 / 1.83 / -10.78.
1. Delta-steady roll (new put $delta = closed put's): closed put averages 18.3% of cash at the roll vs 20.3% for the
   reset 0.20 put, so the reset adds ~7% exposure (median 107%). Matching: 27.86 / 1.56 / -13.98, same at caps
   0.30-0.50. Refuted, keep reset to 0.20.
2. Buy-write vs short put (same strike/expiry, carry, dividends, early call exercise): 160 sales, ex-div inside 17,
   call exercised early 5. Mid: -0.10 bp of strike/trade (t -0.10). Natural (bids, stock at ask + $0.005/sh): -6.19 bp
   (t -5.70), -1.46%/yr. Parity holds; buy-write only costs spread. Refuted.
3. Deep-ITM early-assignment flag (time value <= K·r·days + slack·S): slack 0 no flags; 0.1%/0.2% 4-6 puts, all 2
   sessions left, all ended ITM. Forced assignment 31.33 / 1.79; buy back 22.2-22.5 / 1.57-1.58. Hold, don't buy back.
   No broker assignment records in repo to check against.
4. FLEX European vs listed American: early-exercise premium at sale $0.46/contract (p90 $1.06) vs half spread $2.37,
   0.28% of premium; flagged deep-ITM days $2.89 (max $7.02). FLEX wider spreads eat it. Refuted.
5. 1DTE vs 0DTE last-hour condor: untestable, cached QQQ 0DTE 58 days, 1DTE 75, no day with both; ThetaData down.
6. FOMC press-conference reversal (13:55-14:25 move, 14:25-15:00 reversal >= 50%, 15:00 vertical, out 15:55):
   n 22, mid +2.9% (t 0.60), natural -2.6%; no-reversal days n 31 natural -6.6%; placebo non-FOMC n 98 natural -5.3%.
   Refuted (only ~30-DTE quotes cached on FOMC days).
7. Bid-IV delta vs mid-IV delta for the 0.20 put: strike differs 10% of sales, bid pick 0.31% further OTM; held to
   expiry -0.71 bp/trade (t -1.45). Keep mid delta.
8. Jade lizard only when total credit >= call spread width, 9 cells (call delta 0.15/0.20/0.30 x width $1/2/3): best
   0.30/$2 33.00 / 1.88 / -10.24 (86 of 158 qualify; 20-22 38.83, 23+ 28.90 vs 29.45); others 1.82-1.86. Best of 9,
   gain all in 20-22: not adopted.
9. Three-expiry put calendar (+7d +21d -2x14d) when 14d IV rich: gap z>1 n 47 mid +4.24 bp (t 1.51), natural
   -12.81 bp (t -3.42); all natural t -12.7. Overlays 1.83-1.85. Refuted.
10. XND put hedge vs QQQ wing: not re-run, see 2026-12-16 XND/XSP hedges (XND 0.43-0.50 per $ vs QQQ 0.75-0.82).

- 2026-12-16 QQQ wheel page: added the naked covered strangle as the 9th tab of engine/reports/qqq_wheel.html.
  The rule: sell a 0.20-delta 7d put every week the wheel holds shares, 1 put per 100 shares.
  Result: 43.54 / 2.04 / -10.78 over 172 puts; the 0.20/0.05 spread is 40.18 / 1.97 and the wheel alone 32.63 / 1.83.
  The tab is built by `wheel_strangle.py nakedpage` into qqq_wheel_naked_chart.json, rendered with chart_html.py, and injected as iframe f8.
  Candidate, not in live: a -20% gap costs about 38% of equity.

### 2026-12-16: crash-put take re-test on the final wheel (`engine/experiments/wheel_crash_take.py`)
Monthly 30d QQQ put x0.5 next to the final wheel (mid fills, tie rule), half/all sold at the bid when bid >= k x cost. Edge vs leverage frontier 0.5-1.6, per window (all / ex-Mar20 / 2021+).
- Hedge alone, no take: 3% OTM 30.70/1.87/-8.56, edge +4.62 / +3.90 / +4.28; 5% OTM edge +1.09 / +0.80 / +1.36.
- Take 50% (3% OTM): 1.5x +0.77, 2x +0.90, 2.5x +1.75, 3x +1.58, 4x +1.87 (Sharpe 1.89-1.93 but DD -9.6..-10.2); take 100% always negative (-2.6..-4.7). 5%/8% OTM takes ~0 or negative. 45/60d, x0.25/x1.0, +1 session delay: edge -0.8..+1.9.
- Placebo (same holding sessions, random months, 200 draws): real edge below placebo mean, p 0.81-0.93 at 2x and 3x: the trigger adds nothing.
- 3% 2x takes: 27 of 28, 18 beat holding to month-end exit, +$15k total.
- Walk-forward (k, frac, otm) by year 2021+: 25.13/1.71/-12.53 edge -6.66 vs wheel 27.38/1.78/-10.78.
Verdict: take refuted (lowers edge vs plain hedge; trigger = placebo). Plain 3% OTM 30d x0.5 monthly put is the better variant: Sharpe 1.87 vs 1.83, edge +3.9..+4.6 in all windows; not adopted, year-by-year and month placebo not yet run.
(Recovered 2026-12-18 from orphaned agent worktree agent-a1693fd4c06694852; script copied to main.)

### 2026-12-16/17: wheel ideas batches 11, 12, 13 (`engine/experiments/wheel_ideas_batch11.py`, `wheel_ideas_batch12.py`, `wheel_ideas_batch13.py`)
Scripts written, NOT RUN: no results recorded anywhere (batch 11 recovered from orphaned worktree agent-a1693fd4c06694852;
batch 12/13 committed d7eac53 "results pending"). Ideas covered are in each script's docstring (45-DTE puts, stall calls,
two-step puts, post-earnings call spread, hedge legging, half-sell, pause after losses, strip; time-value call floor, diagonal
hedge, semis skew, rebound spreads, 5-min bracket, CPI/FOMC diagonal; pullback entry, call buy-down, call DTE by signal,
collateral buffer, roll cap, put stop + bear spread, wide vs narrow spreads, hedge widen). Untestable as written: SQQQ call
spread (no chains), NDX-addition call spreads (no PIT announcement dates). Status: open, run before drawing conclusions.

### 2026-12-18: tastylive transcript tooling (`engine/experiments/tasty_dl.sh`, `tasty_text.py`, `tasty_mine.py`)
Pipeline only, no study result: captions -> plain text -> keyword-window rule passages (batches of ~60k words) for rule
extraction. Local cache engine/.cache/tasty is empty on this host. Tested so far from it: tasty canon strangle (see 2026-12-18
entries in RESEARCH_LOG.md, no tradable edge).

### 2026-12-20: six "next level" structures on SPY (`engine/experiments/six_structures.py`)
SPY 2020-03..2026, % of spot per trade, nat and mid fills, $0.65/leg. Multi-day legs marked on EOD quotes (Theta key rejected, no 15:50 refetch).
Exits hold / tp25 / tp50 / stop / tp50_stop / best, plus roll scenarios.
- Box (mispricing.box): XSP 3.19M boxes, 0 arb; box rate = T-bill +29bp. SPY "arb" is early exercise / dividends. Dead.
- Skewed iron fly 7d: bull +1/-2 nat -0.012, mid +0.012; sym/bear worse. TP/stop rarely hit at EOD. Roll re-center at 0.75% mid +0.073 (t 2.54), only lead.
- Zebra vs shares (55d, 20-session hold): nat -0.88 (t -7.5), mid -0.58; tp50_stop -0.49..-0.83; roll-up +2% mid +0.789 vs hold +0.738. Refuted.
- Skew risk reversal 0.20d 30d: unhedged nat +0.455 (t 2.3) = beta; hedged -0.063; top-skew tercile no edge. Roll put at K: +0.409, worst -7.0 vs -10.2.
- Double calendar 7d/30d: nat -0.077 (t -1.7), mid +0.019; weekly front roll mid -0.024. Exits (all 341): nat tp25 -0.048, tp50 -0.041, stop -0.096; mid tp25 +0.059 (t 1.7), tp50 +0.041, tp50_stop +0.043; inverted mid tp25 +0.090 (t 1.45). Nat loses everywhere; mid+TP25 weak lead, needs mid on 4 legs.
- 0DTE gamma scalp (10:00 ATM straddle, 1301 days): all hedge bands / exits negative. 12:00 unhedged mid hold -0.011 (t -2.0), tp25 -0.014; 15:50 mid hold -0.132 (t -12.8), tp25 -0.052 (t -6.9). TP cuts the bleed, never positive. Dead.
