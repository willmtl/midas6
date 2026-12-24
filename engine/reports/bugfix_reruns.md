# Bug-sweep reruns (log entries 32-55, all marked "Not rerun"), 2026-12-22

Run in Docker (`deck-stack exec backend`) with THETADATA_API_KEY empty, so only cached data was used.
IS = 2020-23, OOS = 2024+. Figures are CAGR% / Sharpe / maxDD% unless labelled otherwise.

## Flagship (survivorship_smallcap_study.py, pharma-ETF fix from log 31)

| script | old | new | verdict changed? |
|---|---|---|---|
| flagship, pharma set old vs new (LEV 1.0) | old pharma set: 72.8/1.87/-20.8 | new pharma set: 72.8/1.87/-20.8, identical every month | no. The fix does nothing: the MICRO_PHARMA_MIN gate never binds (IDNA picked 111 times, GNOM 0) |
| flagship vs log line 3615 | 73.5/1.92/-18.6 | 72.8/1.87/-20.8; Sortino 6.58, Omega 4.93, t 5.94; ex-top3 CAGR 58.9 | no |
| flagship IS / OOS | - | IS 70.2/1.62/-20.8 (So 6.20, Om 4.23, ex-top3 39.8); OOS 109.4/2.49/-10.2 (So 9.04, Om 7.48, ex-top3 71.1) | no |
| adaptive config | deployed json 58.8/1.38/-39.4 | 62.8/1.41/-41.0 (old and new pharma sets identical); OOS 131.8/2.15/-26.5, Om 4.96; IS ex-top3 26.2 | no. The drift comes from other code changes made since the deploy, not from the fix |

## Engine scripts (with the fresh flagship_history)

| script | old | new | verdict changed? |
|---|---|---|---|
| overlays_live (unit tests) | - | 108 OK | no |
| flagship_dip_add (CANDIDATE) | base 70.7/1.87; 10%+0.5 80.2/1.99/-17.3 (IS 2.15, OOS 1.86); 10%+1 89.5/2.05 | base 71.1/1.85; 10%+0.5 81.3/1.97/-18.5 (2.19, 1.79); 10%+1 91.3/2.01 (2.31, 1.77) | no. Still about +0.1 Sharpe in both halves |
| flagship_tp_limit | tp10 41.8/1.96/-13.9 | 42.3/1.97/-10.8 (IS 2.25, OOS 1.74) vs base 71.1/1.85 | no |
| flagship_idle_half | cash 72.6/1.92/-18.6 | cash 71.2/1.87/-20.8; SPY 72.3/1.87/-19.2 | no (still a tie) |
| flagship_beta_hedge | IWM h0.5 67.1/2.00/-14.0 | 67.8/1.97/-15.3 (unhedged 73.5/1.90/-20.8) | no |
| flagship_sector_attr | corr +0.26 | +0.30 | no |
| flagship_news_tilt | low-news +5.9 vs +2.7, t 1.46, p 0.077 | +6.43 vs +2.12, t 1.90, p 0.032 | in-sample result is stronger; the 2016-21 OOS refutation (flagship_8k, not rerun) still stands. Worth a re-check |
| chs_flagship (reverse veto) | 2021+ 1.25 to 1.49; 2016-20 1.57 to 1.50 | 2021+ 1.71 to 1.92 (CAGR 60.6 to 66.3, DD -22.2 to -19.9); 2016-20 1.99 to 1.77 | no. Weak lead, still fails the first half |
| akbas_flagship_veto | refuted | 2021+ 1.71 to 1.55 | no |
| flagship_ratings | refuted | veto/tilt 2021+ 1.71 to 1.13 / 1.64 | no |
| flagship_kw | refuted | no keywords selected | no |
| insider_sell_veto | refuted | the veto lowers Sharpe | no |
| other flagship_* arms (52wk_high, calls_model, crash_breaker, voltarget_daily, dip_limit, ...) | refuted | auto-scan finds no arm that beats base in both halves | no |
| cross_asset_tsmom | IEF to QQQ 3m t +2.8/+3.2/+0.9; strategy Sharpe 0.90/1.20/0.58 | t +2.7/+3.2/+0.7; Sharpe unchanged (B&H 0.90/1.17/0.69) | no (refuted) |
| calendar_windows | Santa +1.00 t 3.8; 2009+ +0.01 | same | no |
| analyst_ratings | IS-best +34%/1.08, OOS -8%/-0.03 | same | no (refuted) |
| gap_week_qqq | SMH 2024+ 54.6/1.66; 5bp 14.1/0.84/-17.1 | 54.9/1.67; 14.1/0.84/-17.1 | no (weak lead) |
| gap_who | single-stock t 2.0 | 1.9 | no |
| gold_platinum_lunar | new-moon Sharpe 0.50/0.63 | 0.52/0.65 (hold 0.75/0.88) | no |
| tlt_lead | ~0 up to 2021, positive 2022+ | same | no |
| fed_speak | hawk +5d +0.62pp t 2.2 | +0.64pp t 2.25 | no |
| inv_check | OOS 32%; 1.5x 44.7/1.32 | 32.8%; 46.2/1.37 | no |
| adr_next_day | signed t -3.36 / -2.79 | same | no |
| bb_rsi_mag7 | refuted | refuted | no |
| month_seasonality2 | turn-of-month share 39% | 40% (rounding) | no. The report file was rewritten by the rerun |

## Option scripts run on 16:15 EOD chains: INVALID, need ThetaData with QUOTE=15:50

There is no chain_1550 cache, so these fell back to the cached 16:15 `chain_eod`. Example: wheel_itm_buyback /
wheel_mid_lev / wheel_roll_untested "final wheel" 31.22/1.83/-9.56 became 25.92/1.55/-10.48 (OOS 29.5/1.76 became 20.4/1.29).
This comes from the quote basis, not from a bug fix. **The rerun overwrote those three tracked report files with the
EOD numbers. Restore them with `git checkout -- engine/reports/wheel_{itm_buyback,mid_lev,roll_untested}.txt`.**
The same applies to: wheel_jade_lizard, wheel_synth_overlay, wheel_synth_hedge, wheel_vrp_gate, wheel_diversifiers,
wheel_gold_mix, swing_sleeve, qqq_put_take50, panic_putwrite, opex_week, btz_vrp.

## Not done
- Needs ThetaData: wheel.py, swing_wheel/stack_equity_dump.py, stack_sleeve, stack_put_hedge, wheel_knob_edges
  (call-delta plateau), live/morning_pm (HOURS=8,9), wheel_combo_full, wheel_ten, stack_* / guard_each / shell_hold,
  wheel gates (ema/ad/ha/dd), itm_buyback, mid_lev, extra_put_boot, held_spread_tiltfix, hedged_vrp, dispersion,
  mega_shock_followup, es_smoke, iv_skew, post_earnings, earnings, qqq_rsi10, today, and about 130 other chain scripts.
- Missing caches: FRED NASDAQCOM (box_index, dst_effect, dollar_regime, calendar_batch2, fed_regime, epu_timing,
  oil_predicts, output_gap, sentiment_claims), gw.xlsx (cape_ecy, september_effect, trend_deviation), BAA10Y
  (flagship_credit_gate), nport_rosters, top10/top100_pit, stack_equity.csv, swing_trades/why, VVIX, OI, short interest, margin, NOAA.
- HTTP 403/500/402: amihud_market, volume_batch, lead_combo, rebound_detectors.
- Timed out (15 min): gap_count_month, mega_30_drivers, acg_reversal, brand_trend_earnings, volume_leadlag, coskew,
  ipo_lockup, split_drift, market_illiq, market_turnover, intraday, breadth_washout, gdelt_tone, return_seasonality, pre_spike, payout_scan, orb_news.
- Stopped during the time-box: xs_52wk_low, xs_batch3/4, xs_pocket_vcp, xs_price_delay, xs_volofvol, xs_overnight_jumps,
  xs_daytime_reversal, xs_buy_lows, xs_cgo, stock_factors, zerodte_long.
- Data crashes (empty or None inputs, not caused by any fix; nothing was fixed): breakout_entry, cot_positioning, mag7_options, hedged_vrp,
  qqq_wheel, no_top_wick_nextday, reverse_split_veto, wiki_views_moat, macro_timing.
- Ran OK but not compared: reddit_mass/daily, top_mcap, news_intraday, mega_resid_mom (rewrote resid_mom_top10.csv), lead_lag.
- Backend scripts other than the flagship were not run.

## Round 2 (non-ThetaData leftovers)

Run via deck-stack exec, THETADATA_API_KEY empty, no chain-reading scripts. FRED caches seeded (`_fred_seed.py`, NASDAQCOM <- ^IXIC
proxy); cot / wiki / splits_all caches copied from sibling worktrees (gitignored). Logs: `engine/.cache/runs/*.log`.

| script | old | new | verdict changed? |
|---|---|---|---|
| box_index | 2010+ IPN/IPG 0.84 vs B&H 0.98 (as logged) | 2010+ IPN 1.09 / IPG 0.98 vs B&H 0.92; still loses 1972-2009 | no (2010+ numbers disagree with log) |
| dst_effect, dollar_regime, calendar_batch2, fed_regime, epu_timing, oil_predicts, output_gap, sentiment_claims | refuted | same signs/magnitudes | no |
| flagship_8k | refuted | 2016-21 low-news +4.32% vs +6.95% (t -1.12); 2021+ +3.75% vs +5.07% (t -0.62); timed 80.0/1.44 vs const 90.0/1.69; veto 71.7 vs 72.0 | no |
| reddit_daily | QQQ IBS<0.2 IS 1.20/1.14; SPY rule 0.18; EMA200 10d -0.36 t -1.8 | QQQ IBS 0.93/0.98 (IS edge gone); SPY 0.60/0.71; IS loses to B&H on 4/4; 2021+ beats B&H SPY/QQQ/IWM, not DIA; EMA200 10d -0.15 t -1.3 | no (IS fails) |
| top_mcap 2021+ | conf1 2.7/0.24, conf5 5.4/0.33, QQQ 12.8/0.64, EW 25.7/0.92 | 2.7/0.24, 5.5/0.33, 13.8/0.68, 27.1/0.96 | no |
| reddit_mass | rank corr 0.19; top20/100/500 OOS excess -0.20/-0.18/-0.22 | 0.20; -0.17/-0.20/-0.21; random -0.19 | no |
| mega_resid_mom | top10 resid 6%/0.36, raw 20%/0.68 (2018+) | 7%/0.44, raw 22%/0.75 (2017-02+), ex-2020 resid 7.8%; SPY 0.74, QQQ 0.85 | no (csv rewritten, full universe) |
| lead_lag | weekly TLT->SPY +2.5\|+1.8, ->QQQ +1.9\|+1.9 | +2.7\|+1.8\|+2.0, +3.1\|+2.3\|+1.9; OOS book ~1.0-1.1 vs B&H 0.59 | no (regime/anchor-dependent per tlt_lead), TLT slightly stronger |
| news_intraday | fade -35.7% | follow -32.7%, fade -35.5% | no |
| cot_positioning | SPY lev 4w t +3.7\|+2.8\|+2.2 (from 2016-12) | +3.3\|+2.0\|+2.7 (from 2010-07); dealers/AM flip sign; books 0.17-0.67 vs B&H 0.78/0.91 | no |
| no_top_wick_nextday | exact-0 vs SPY ~-10bp | **bug fixed** (`_old` filenames crashed parse); 1399 tk: exact-0 vs own -10.2bp t -3.1, vs SPY -8.4 t -5.6 | no |
| wiki_views_moat | L/S 5.4%/0.36 | 4.7%/0.32; long-only 2022+ -0.22..0.36 vs B&H 0.63 | no |
| reverse_split_veto | base 98.3/2.03, 55.7/1.74 | 0/625 vetoed (no-op); base 91.1/2.04, 58.9/1.82 (12-14 history) | no |
| gap_count_month (A) | SPY 0.68 vs 0.91 | SPY 0.73 vs 0.95; QQQ 0.30/0.76, IWM -0.04/0.41, DIA 0.49/0.82; part B unfinished | no |

**Blocked**
- EODHD HTTP 402 for pre-Polygon (pre-2016-12) bars: flagship_credit_gate (HYG 2014), macro_timing (SPY/QQQ 2000), gdelt_tone (QQQ 2016-09),
  mega_30_drivers (205 tickers skipped, 163 vs 567 episodes; csv restored).
- Backend studies: PermissionError on root-owned /app/.data/studies.
- ThetaData: zerodte_long, mag7_options, hedged_vrp, qqq_wheel. BAA10Y not in DB beyond the copied state csv.

**Over 1 h, no result** (exec drops ~1 h; container logging used, still nothing after 1-2.5 h): acg_reversal, pre_spike,
return_seasonality, split_drift, market_illiq, xs_batch4, xs_52wk_low, ipo_lockup, breakout_entry, xs_batch3, gap_count_month part B.
**Not started** (lanes stopped): brand_trend_earnings, volume_leadlag, coskew, market_turnover, intraday, breadth_washout, payout_scan,
orb_news, xs_pocket_vcp, xs_price_delay, xs_volofvol, xs_overnight_jumps, xs_daytime_reversal, xs_buy_lows, xs_cgo, stock_factors.

## Round 3 (2026-12-22, one at a time, timeout inside the container)
Fixes first: `data._get` no longer retries 4xx (EODHD 402 cost ~7 s per uncached ticker); `data.bars` falls back to a cached
superset file on 402. Logs: `engine/.cache/runs/long_<name>.log`.

- **xs_52wk_low** (top 500, 2017+), finished. Price / 52-week low quintiles +0.39 +0.60 +0.92 +0.88 +1.24 (was +0.26 +0.35 +0.78 +0.75 +1.10).
  Q1-Q5 -0.86% t -1.6 (all) | -1.10% t -2.0 (<=2021) | -0.60% t -0.6 (2022+); was -0.84% t -1.3. Range position Q1-Q5 -0.55% t -1.1.
  Verdict unchanged: stocks at their 52-week low lag a little, never significant OOS; nothing to trade.
- **ipo_lockup**: dropped at exactly 1 h again (deck-stack exec limit, no PYEXIT); rerun queued with its bars now cached.
- **gap_count_month** part B: hit the 2 h timeout on 402 retries; rerun queued after the `_get` fix.
- **breakout_entry**, finished but NOT comparable: 165 breakout events vs 502 in `engine/reports/breakout_entry.txt`. It loads each
  ticker's bars from 2004 (EODHD history); tickers with no cached 2004 file now get 402 and are skipped (`except: continue`).
  Kept the old report; rerun needs a paid EODHD plan. In the 165 kept: 60d vs SPY median -2.5% at offset -5 (all 3556 spikes: -0.0%),
  same direction as before.
- Caveat on every round-3 rerun of a stock cross-section (xs_52wk_low included): tickers whose pre-Polygon history is not cached
  are now dropped on 402, so the universe can be smaller than in the original run. Shifts of that size are not evidence of a bug fix.
- **return_seasonality** (top 500), finished; partial-Dec-2026 fix in. Now 118 months for every signal (5-year signals had 60-84 before).
  Q5-Q1 next-month, all | <=2021 | 2022+: same month last year +0.53% t +1.2 | +0.51% t +0.9 | +0.55% t +0.8;
  same month 5y mean +0.05% t +0.1; other months 5y mean +1.11% t +2.0 | +1.51% t +2.1 | +0.70% t +0.8; same minus other -0.31% t -0.8.
  Verdict unchanged: no same-month seasonality (Heston-Sadka). "Other months" is plain 5-year momentum, t 2.0 overall from the
  <=2021 half, not significant 2022+; nothing to trade.

### split_drift (rerun 13:26)
88 forward splits (was 91; 402 universe caveat), prior-252d decile 6.7. Columns [all | <=2021 | 2022+].
- 21d vs SPY -0.93% t -1.1 | +0.22% t +0.2 | -1.74% t -1.5 (was -1.20% t -1.4); vs momentum decile -0.41% t -0.5.
- 63d vs SPY -0.36% t -0.2 (was -1.06%); 126d +0.86% t +0.3; 252d +1.12% t +0.2.
- Calendar-time 126d book minus matched decile: +0.67%/mo t +1.2 Shp 0.37 | +0.98%/mo t +1.5 Shp 0.67 | +0.35%/mo t +0.4 Shp 0.17
  (was +0.10%/mo t 0.2). Larger mean but no window significant, both halves weaker than t 2. Verdict unchanged: refuted.

### wheel_itm_buyback / wheel_mid_lev / wheel_roll_untested (ThetaData QUOTE=15:50, after the QQQ 2023 strike fix)
Baseline "final wheel" 25.87/1.49/-11.12 (IS 30.82/1.68, OOS 19.75/1.23); round 2 had 25.92/1.55/-10.48, the 16:15 run 31.22/1.83.
- itm_buyback: take assignment stays best Sharpe; buy back at expiry 7.45/1.10, close before 15.51/1.20, half 14.46/1.45. Unchanged.
- mid_lev: leverage still trims Sharpe (1.25x 1.46, 1.5x 1.44, 2x 1.41); mid fills add ~0.1-0.3 CAGR only. Unchanged.
- roll_untested: ATR rolls 24.73/1.38, 27.44/1.44 (DD -16.3), 21.60/1.15; +1 put on resale 26.50/1.50 (+0.01 Sharpe, within noise,
  OOS 19.68/1.25); roll up 1/2/3% 1.37/1.11/1.33. None adopted, unchanged.

### QQQ wheel gate / knob reruns (ThetaData QUOTE=15:50, base 25.87/1.49/-11.12)
All cols [all | IS | OOS]; none now beats the base on Sharpe by more than noise, so no verdict changes.
- knob_edges: live 25.4/1.46/-14.2 (was 31.3/1.84). Call delta 0.40-0.55 a plateau (1.46-1.49, 0.55 DD -10.9), 0.60 1.39.
  DTE 7 still the peak (5 1.13, 6 1.36, 8 1.28, 9 1.28). Fill 0.3-0.6 flat (1.45-1.47).
- ema_gate: sma150 1.30, sma200 1.24, ema25/50 1.16, ema50/100 1.39, ema100/200 1.42, ema50/200 1.40. All below base; refuted.
- ad_gate: ad63<0 1.33, obv21<0 1.08, ad-tilted deltas 1.31/1.43/1.48. Refuted.
- ha_gate_final: gate n4 18.54/1.43 vs base at same DD 27.56/1.48. Refuted.
- dd_gate_final: sizing variants fixed $210k 1.49, quarterly 1.50, fixed $420k 1.51 (lower CAGR); within noise, unchanged.
- extra_put_boot: put 0.10 x2 1.56 vs wheel 1.53, P(Sharpe > wheel) 68% (not 95%); bull put 35%. Unchanged: not adopted.
- wheel_ten: put-spread hedges 1.48-1.50, edge -0.2..+1.35 CAGR, pay in 2020-03 and lose in 2022. Unchanged.
- morning_pm: 8h base 32.87/1.77; morning gates 1.77-1.79, hedges 1.69-1.79, gap gates 1.09-1.61. Nothing adds. Unchanged.
- held_spread_tiltfix: tilt rules lose to fixed 2 (mean edge -14.71 / -7.96 vs -6.02). Unchanged.

### xs_batch3 (died 14:26)
No output, no PYEXIT, killed at exactly 1 h, as ipo_lockup was. Both print only at the end; gap_count_month printed early and ran 2 h.
Likely an idle-output cutoff on deck-stack exec. Both requeued with a heartbeat line every 4 min (/tmp/runs/hb_rerun.sh).

### gap_count_month (rerun 15:08, after the data._get 402 fix)
Completed in ~40 min (part B had timed out at 2 h on 402 retries). B) top 500 PIT 2021+, 28376 stock-months, q4-q0 next-month excess:
- up count +0.56% t +0.8 (was +0.68 t 1.0) | 2021-23 +0.53 t 0.6 | 2024+ +0.60 t 0.6.
- down count +0.01 t 0.0 (was -0.42 t -0.6). Net +0.34 t 0.6 (was +0.66 t 1.0) | +0.51 t 0.8 | +0.16 t 0.2.
- Best book long up-q4 7.3/0.43/-26.3 vs SPY 12.1/0.83/-20.9. Part A unchanged. Verdict unchanged: no edge.

### ipo_lockup (rerun 15:21 with heartbeat; the quiet run had died at 1 h)
1087 IPOs, but only 283 events at day 180 (IS <=2023 n 49, OOS n 234): EODHD 402 drops most pre-2024 names, not comparable in size.
Abnormal return vs IWM (short earns minus this) [all | IS | OOS]:
- day 180 [-5,+5] +4.06% t +1.9 | +1.73% t +1.1 | +4.55% t +1.7; [0,+5] +1.89% t 1.2; [0,+20] -0.76% t -0.4 | +2.74% | -1.49% t -0.7.
- placebo day 150 [-5,+5] -1.33% t -0.8 (IS -5.24% t -2.5); day 210 [0,+20] -0.45% t -0.2.
Lockup names rise into expiry, the wrong sign for a short; the 20-day drift is within placebo range. Verdict unchanged: refuted.

### xs_batch3 (the 14:26 "death" was only the exec's 1 h return timeout; the container finished and wrote its log)
118 months [all | <=2021 | 2022+], Q5-Q1 = -(Q1-Q5):
- Echo 12-7 momentum +0.52% t 1.0 | +0.01 | +1.05 t 1.3; standard 12-2 +0.68% t 1.2 (was +0.91 t 1.4); 6-2 +0.36% t 0.7 (was +0.46 t 0.9).
  12-7 still no better than 12-2: no echo.
- Correlation with SPY Q1-Q5 -0.68% t -1.4 (was -0.63 t -1.2): low correlation still worse, both halves.
- 36-13 reversal (94 months) Q1-Q5 +0.28% t 0.5 | -0.37 | +0.69 t 1.0. Verdicts unchanged: all three refuted.
`deck-stack exec` answers "no answer from Psychosis AI" at 1 h whatever the output, but the container keeps running;
ipo_lockup's first run also finished in its container (long_ipo_lockup.log). Read script logs under /app, not the exec's return.

### iv_skew (15:50 chains, 2020-03..2026-12; SPY n 1669, QQQ n 1523)
- CBOE SKEW vs SPX 1990-2026: return IC -0.07..+0.04, no NW t above 1.9; 1990-2009 and 2010-2026 halves agree. SPX out when pct1y > 0.8: Sharpe 0.52 vs 0.55 buy-hold.
- Raw chain skew 21d: SPY IC +0.14 t 2.25, QQQ +0.15 t 2.44 (was SPY +0.13 t 2.07), still riding the vol level (fwd vol IC +0.40 / +0.46).
- Normalized pct1y 63d: SPY IC +0.18 t 1.77, QQQ +0.18 t 1.49 (was +0.17 / +0.21); Q5 +5.6% / +7.6% vs Q1 +2.2% / +1.9%; fwd vol IC -0.28 / -0.16.
- Timing (cash when norm pct1y > 0.8): QQQ Sharpe 0.77 vs 0.68 buy-hold, SPY 0.50 vs 0.77 (was 0.64 vs 0.74): still contradicts across ETFs and the IC sign.
Verdict unchanged: skew is a vol signal, not a direction signal.

### FRED timeout at the cache rollover (2026-12-23 00:09)
data.fred caches per calendar day; the first run after midnight refetched CPIAUCSL/VXNCLS, FRED timed out and killed
dispersion (mid-download, TSLA) and mega_shock_followup. fred now falls back to the newest cached day; both requeued (queue10/11).

### macro_timing (rerun 12-23, sample now 2000-01.., split <=2021 | 2022+)
- The 2000-09 bear markets now in the sample lift every timing rule over buy-and-hold on Sharpe (SPY B&H 0.39), but none beats the 10-month SMA control by more than noise:
  SPY SMA 0.57 / growth-trend 0.59 / credit 0.55 / NFCI 0.47 / term spread 0.30; QQQ SMA 0.64 / growth-trend 0.61 / credit 0.55 / NFCI 0.45 / term 0.30.
- 2022+ (the out-of-sample half): every macro rule trails buy-and-hold (QQQ B&H 0.50, SMA 0.66, growth-trend 0.27, credit 0.35, term -0.16).
Verdict unchanged: refuted; the macro layer adds nothing over a price trend filter, and fails 2022+.

### wheel overlays on QQQ (rerun 12-23, 15:50 chains; control = live wheel, IS 2020-23 Sharpe 1.68 / Omega 1.51, OOS 2024+ 1.23 / 1.36)
- **wheel_strangle_flat** (add a short call when flat): every variant trails control OOS (Sharpe 1.00-1.15, Omega 1.26-1.33), IS flat (1.62-1.69). Best, "+call 0.10 calm": months 47 better / 26 worse but sum gap -2.33pp; call P&L -23.6k, worst day 2026-05-04 -28.9k, 2026 alone -21.2k. Refuted: the call leg loses on rallies.
- **wheel_jade_ratio** (call spread / jade lizard / put ratio): every overlay loses money (call spread total -30.2k, worst 2026-11-25 -10.2k; ratio 0.30/0.15 total -36.0k, w/o best 3 -72.1k, months 24 better / 57 worse, sum gap -14.5pp). "ratio 0.40/0.20" OOS Sharpe 1.28 vs 1.23 with lower DD, but CAGR equal and IS no better. "plain put 0.15" has higher Sharpe (1.74 / 1.27) only by taking less risk (CAGR 29.6 / 18.4 vs 30.8 / 19.8). Refuted.
- **wheel_rsi_intraday** (gate put sales on 1h/4h RSI(14) at 15:45): best rows look good on Sharpe (1h >70 skip OOS 1.42 / Omega 1.48; 4h >70 skip IS 1.74, OOS 1.30) but the gain is a few months: 1h >70 skip sum gap +2.66pp, without best 3 -5.28pp (2026-07 +4.90 alone); 4h >70 skip +4.60pp, without best 3 -4.07pp (2021-12 +5.72 alone). Oversold gates (<30, <35) hurt. Not adopted: fragile, tail-driven.
- **wheel_pivot_4h** (4h pivot S1/S2 as put strike or entry timing): strike S1/S2 raise OOS CAGR (23.6 / 25.9 vs 19.8) but IS Sharpe collapses (1.18 / 1.08 vs 1.68, DD -19.9 / -17.7 vs -10.5); sum gap +19.7 / +9.4pp turns -12.8 / -22.6pp without the best 3 months (2026-04, 2020-11, 2026-05). Timing gates lose (time <= S1 -93.6pp; skip < S2 -8.6pp, no upside month). Refuted.

### es_smoke (event_study smoke test, rerun 12-23 on 15:50 chains)
- Crashed twice on missing put/call volume (15:50 chains carry no volume): fixed in event_study.py (pc_v NaN, spy_pc left blank). Now runs: 39 samples, put_bp median 62.8 / mean 103.5, call_bp median 29.4 / mean -211.7 (min -2724), skew_v n 35. Smoke only, no verdict; pc_volume / spy_pc factors are untestable at QUOTE=15:50 (use EOD volume if needed).

### wheel_intraday_late (rerun 12-23, 15:50 chains; crashed once on a new put expiring past the data, fixed in wheel_intraday_move.new_put)
- Per share, take + re-sell minus hold: up 0.5% n 135 +$1.298 t 8.07 (IS n 58 +$1.136, OOS n 77 +$1.420); up 1% n 58 +$1.115 t 3.17 (IS +$1.140, OOS +$1.097). Placebo (flat day, act 10:30) n 39 -$0.467 t -0.76 (IS -$0.757, OOS -$0.304): the gain is the move, not the extra put.
- Bull filter (50d > 200d SMA, 76% of rows), up 1%: n 60 +$1.105 t 3.87, win 92%, worst -$11.67; IS +$0.931 t 3.46, OOS +$1.247 t 2.63.
- Verdict unchanged vs 12-16 (up 0.5% bull-filtered n 117 +$1.075 then): holds IS and OOS; wins small, the tail is a single -$11.67 put.

### wheel_qqq (rerun 12-23, `-m engine.experiments.wheel --tickers QQQ`, 15:50 chains; script's own split 2020-22 / 2023+)
- Live rule "down+intra +roll" still ranks first: CAGR 27.2, Sharpe 1.21, DD -18.4, 2020-22 24.6, 2023+ 29.1; next "down+vol +roll" 24.5 / 1.21 / -15.5. Buy-hold 18.1 / 0.79 / -35.6. Unchanged.

### pivot_r2 (calls struck at weekly pivot R1/R2, rerun 12-23)
- Control (0.50 delta) IS 30.81 / Sharpe 1.68 / Omega 1.51 / DD -10.5, OOS 19.83 / 1.23 / 1.36 / -11.1.
- Weekly R2: IS 24.10 / 1.08 / 1.23 / DD -31.1 (worst month -12.95), OOS 23.89 / 1.25 / 1.27 / DD -21.1. Weekly R1: IS 28.78 / 1.37 / DD -19.5, OOS 19.54 / 1.17. OOS CAGR gain of R2 costs double the drawdown and a worse Omega; IS clearly worse. Refuted, unchanged.

### stack_put_hedge (rerun 12-23, 15:50 chains; all | IS 2020-23 | OOS 2024+ as CAGR / Sharpe / DD)
- Base stack + sleeve: 40.72 / 2.05 / -16.41 | 45.71 / 2.21 / -16.41 | 34.53 / 1.84 / -11.94.
- Best of 16 hedges, "QQQ day<-2%, OTM 3% 7d, hold 5, budget 0.25%": 39.88 / 2.07 / -16.10 | 43.75 / 2.18 / -16.10 | 35.03 / 1.92 / -10.40; hedge alone sum -0.046. Always-on weekly hedges cost 5-11 CAGR points.
- Verdict: marginal. Full-sample DD only -0.3pp better (the 2020-03 / 2026-06 gaps are not covered by a trigger that fires after a -2% day); OOS DD -1.5pp better, IS CAGR -2.0. Not worth a live leg. Known caveat (RESEARCH_LOG 13522): strike set off the 16:00 close for a 15:50 fill.

## hedged_vrp rerun (12-23, 16:15 EOD chains, not 15:50; PYEXIT 0)
- Hedged ~30 DTE short straddle / 25d put, daily BS-delta hedge, 1 bp hedge cost, 13 tickers. Mean net per ticker is negative everywhere (straddle -0.78, put25 -0.22..-0.24).
- IWM is the only survivor (rank 1/13 in every cell): monthly straddle net +0.23 t 1.42 (IS +0.18, OOS +0.30), weekly straddle +0.27 t 1.72, worst -9.7%. Best of 13 at t < 2 is a multiple-testing pick; worst trade -20% of margin.
- Skew terciles: SPY/QQQ risk reversal loses (SPY all t -2.07, OOS t -2.39); QQQ put25 when puts richest (> 2/3) +0.21 t 1.46, OOS +0.13 t 0.53: weak.
- Verdict: refuted, not adopted. Quotes are 16:15 EOD (chain_eod); a 15:50 recheck would only lower these.

## Live stack at 15:50 quotes: 36.01 vs the 44.90 EOD baseline is the quote time, not a regression (12-23)
- Diagnosis (cached data, engine/.cache/diag/legs2.py): the current code on EOD quotes gives A+3D base 45.23/2.31/-10.94 (the old CSV is 44.90/2.36/-10.98; 2020-09-04 matches to the dollar). The same code on 15:50 quotes gives 36.01/1.88/-16.41. The code fixes since 12-20 move it by < 1 pt; the data.chain_at float cast changes nothing (QQQ 15:50 files are already float).
- The -16.41 DD is one A-leg assignment. The 2020-08-31 put spread expiring 09-04 was sized at 2200 shares. At 15:50 the 0.10-delta short is 285 (delta -0.104); at EOD it is 283 (delta -0.0919 vs 284 at -0.1083, a near tie). QQQ closed at 283.58, so the 285 put is assigned and the shares are held over Labor Day (opened at 272.27 on 09-08): -24.9k, -8% that day. Booking is correct (no double count).
- Tails (15:50, CAGR/Sharpe/DD, Omega):

| curve | all | IS 2020-23 | OOS 2024+ | ex 2020-09-04 | ex best 3 months |
| --- | --- | --- | --- | --- | --- |
| wheel alone | 25.90/1.49/-11.12 om 1.44 | 30.81/1.68/-10.48 | 19.83/1.23/-11.12 | 26.16/1.50/-11.12 | 20.70/1.27/-11.12 |
| A+3D base (mid) | 36.01/1.88/-16.41 om 1.48 | 41.16/2.09/-16.41 | 29.64/1.61/-11.93 | 37.75/1.99/-11.93 | 29.17/1.66/-16.41 |
| A+3D take 4x, wait | 37.27/1.93/-16.41 om 1.50 | 41.85/2.11/-16.41 | 31.57/1.69/-11.93 | 39.02/2.04/-11.93 | 30.38/1.72/-16.41 |

- Verdict: 36-37% CAGR / Sharpe 1.9 is the honest 15:50 live-stack baseline. The stack beats the wheel alone in every split, including OOS and without the best 3 months. The DD depends on a strike-choice tie, so read the drawdown as roughly -12 to -16%.
- Open sensitivity checks (not fixes): close A positions before a long weekend; break delta ties toward the lower strike.
- Separate, small: the 2020-09-08 wheel loss is -15.0k now vs -7.7k in the old CSV (wheel.py fill/roll changes); wheel alone on EOD is 31.48 now vs 31.12 before.

## Stack-based reruns at 15:50 (12-23; all PYEXIT 0, read against the 36-37 baseline above)
- stack_iter_check: take 4x, wait 37.27/1.93/-16.41 is still best of the take/hold variants (base 36.01).
- combo_full: live wheel 25.90/1.49/-11.12; A+D+L+H 30.06/1.87/-8.59 (edge +11.22); A+D+L 32.18/1.77/-11.24. Ranking unchanged.
- stack_sleeve: pullback10 w30% S5 39.51/2.01/-16.41 vs A+3D base 36.01/1.88/-16.41. The sleeve still adds, as before.
- guard_each: the vol guard lowers CAGR on every piece. It only cuts the DD: stack 37.27/1.93/-16.41, with vol>40% 33.21/2.00/-11.13; best blend (40% shells, guard vol>30%) 31.67/2.54/-9.94, OOS 22.37/2.11/-5.93. Same picture as before: a risk-off trade, not an edge.
- shell_hold: hold 252 blend 40% 38.70/2.44/-12.34 (IS 47.67, OOS 27.92/2.32/-6.69) beats hold 21 (25.32/2.14) and hold 63 (29.51/2.29). Longer holds still win.

## dispersion rerun (12-23, 15:50 chains, after the FRED fallback fix)
- Short dispersion (sell names' straddles, buy QQQ's), 60 monthly trades. Implied corr mean 0.31 (0.11..0.67); QQQ IV 0.231 vs names 0.370.
- Net after costs: -0.047 per trade, t -0.16, win 43%; IS -0.250 (t -0.73), OOS +0.360 (t 0.63). At mid: +0.321, t 1.09 (IS 0.18, OOS 0.59); cost 0.73 per trade eats the whole mid edge. Reverse trade: -0.69.
- Tails: per-trade results swing from -3.5 to +1.8 (2025 rows), and 20 OOS trades is too few.
- Verdict: refuted, not adopted. Gross edge not significant, net about zero.

## mega_shock_followup rerun (12-23, after the FRED fallback fix)
- Unchanged vs 12-16 (568 vs 564 name-days, from data through 12-22). Up-on-earnings x10 +2.73 (t 3.0), 2019-22 +2.40 (t 2.1), 2023+ +2.94 (t 2.3); leave-one-name-out x10 t 2.6-3.4.
- Book long, 10-day hold: 36.1/1.35/-22.7 (2019-22 23.5/1.07, 2023+ 50.2/1.59); hedged with short QQQ 26.3/1.25/-20.4; QQQ B&H 20.2/0.88.
- QQQ short straddle after a shock vs control: mid +0.16, t mid-ctrl -0.8; 2023+ t -2.0. No edge.
- Verdict unchanged: stock follow-through is a lead, not adopted (survivorship: today's large caps; overlapping events). Straddle leg refuted.

## Stack sensitivity: delta tie / long-weekend close (A+3D base, QUOTE=15:50)

Two env flags, both off by default; live behavior is unchanged unless they are set.
- `STACK_TIE=<x>` (engine/experiments/wheel_gated_put_check.py `pick_low`): the short legs take the lowest strike
  whose |delta| is within x of the nearest pick (same expiry, same spread filter). Run with 0.01.
- `STACK_LW=<days>` (engine/experiments/stack_realism.py `assign_adj`): an A spread assigned before a session gap of
  >= `days` calendar days is closed at that close, with no hold to the next open. Run with 4. A value of 3 would catch
  every normal Fri->Mon weekend. Weekly A expiries fall on the last session before the holiday, so the flag only
  acts on assignments.

Over 2020-2025, 4 A assignments happened. Only one came before a gap of 4+ days: 2020-09-04 (short 285, Labor Day).
With the tie flag, that short becomes 284 instead of 285, but it is still assigned.

| variant | all CAGR/Shp/DD | Omega | IS 2020-23 | OOS 2024+ | ex best 3 months |
|---|---|---|---|---|---|
| base (live) | 36.01/1.88/-16.41 | 1.48 | 41.16/2.09/-16.41 | 29.64/1.61/-11.93 | 29.17/1.66/-16.41 |
| tie 0.01 | 35.44/1.88/-16.05 | 1.48 | 40.60/2.08/-16.05 | 29.05/1.61/-11.82 | 28.71/1.66/-16.05 |
| long weekend >=4d | 37.61/1.98/-11.93 | 1.51 | 44.12/2.27/-9.50 | 29.64/1.61/-11.93 | 30.75/1.77/-11.93 |
| both | 37.03/1.98/-11.82 | 1.50 | 43.55/2.27/-9.12 | 29.05/1.61/-11.82 | 30.28/1.77/-11.82 |

- Long weekend: the whole gain is one event, the 2020-09-04 hold over Labor Day (IS -16.41 -> -9.50; OOS is
  identical to base). This matches the earlier "without 2020-09-04" number (37.75/1.99/-11.93). The rule is sound
  risk hygiene, but n=1 is not an edge. Not adopted; it is a reasonable live rule if a holiday assignment is pending.
- Tie: the lower strike costs about 0.6 CAGR in IS and in OOS alike, and only trims the DD. Refuted; keep the nearest
  delta.
- Repro: engine/.cache/diag/flags.py (execs stack_iter_check with the flags set), tails in
  engine/.cache/diag/flag_tails.py. Not committed (diag).
