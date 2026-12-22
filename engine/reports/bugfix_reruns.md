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
