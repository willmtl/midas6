# ttt_eng_duplicate_scripts

Engineering line "compare duplicate root and backend scripts". Generated 2026-12-22 with read-only shell tools (cmp, wc,
diff) over every `*.py` that exists both at the repo root and in `backend/`, cross-checked with the `x-backend-volumes`
block of `docker-compose.yml`.

## Finding

`docker-compose.yml` mounts `./backend` at `/app` and then bind-mounts 89 individual root files over `/app/<name>.py`
(the per-file mount wins over the directory mount). Inside every backend/celery container the **root copy is the one
that runs**; checked in the container: `/app/config.py` is 10151 bytes, `/app/sector_holdings.py` 32733 bytes, while
`backend/config.py` and `backend/sector_holdings.py` on disk are empty. The empty `backend/` files are mount
placeholders, not code (`backend/fetch_delisted.py` says so explicitly).

Rule: **the root file is authoritative for every name in this table; edit the root copy.** `backend/` is authoritative
only for code that has no root twin (Django apps `core/`, `rotation/`, the `ttt_*` studies, `forward_score.py`, ...).
Caveat: a script run outside compose (e.g. a bare `python backend/x.py` on a checkout) would import the empty
placeholders, which is why some study docstrings say "config.py is empty in this checkout".

Summary: 85 backend placeholders are empty (all mounted over), 2 identical and not mounted (backend copy runs; identical anyway), 4 differ (all four: root is the newer superset, see below).

| file | root lines | backend lines | status | authoritative |
|---|---|---|---|---|
|_oival.py | 107 | 107 | identical, NOT mounted (backend copy runs in the container) | either: identical; keep one |
|ad_state_now.py | 58 | 58 | identical, NOT mounted (backend copy runs in the container) | either: identical; keep one |
|all_on_all_study.py | 377 | 0 | backend copy empty mounted | root |
|backtest.py | 480 | 0 | backend copy empty mounted | root |
|backtest_concept.py | 355 | 328 | both differ (27 changed lines) mounted | root |
|backtest_lowpb.py | 416 | 413 | both differ (15 changed lines) mounted | root |
|burst_scan.py | 420 | 0 | backend copy empty mounted | root |
|config.py | 247 | 0 | backend copy empty mounted | root |
|congress_backtest.py | 269 | 0 | backend copy empty mounted | root |
|congress_study.py | 341 | 0 | backend copy empty mounted | root |
|darkpool_backtest.py | 289 | 0 | backend copy empty mounted | root |
|data_fetcher.py | 189 | 0 | backend copy empty mounted | root |
|data_store.py | 134 | 0 | backend copy empty mounted | root |
|delisted_survivorship.py | 230 | 0 | backend copy empty mounted | root |
|dim_intersection_study.py | 156 | 0 | backend copy empty mounted | root |
|diversifier_scan.py | 111 | 0 | backend copy empty mounted | root |
|drilldown.py | 352 | 0 | backend copy empty mounted | root |
|entry_signal_study.py | 479 | 0 | backend copy empty mounted | root |
|factor_lab.py | 256 | 0 | backend copy empty mounted | root |
|fetch_congress.py | 236 | 0 | backend copy empty mounted | root |
|fetch_corp_actions.py | 185 | 0 | backend copy empty mounted | root |
|fetch_delisted.py | 178 | 3 | both differ (181 changed lines) mounted | root |
|fetch_financial_history.py | 345 | 0 | backend copy empty mounted | root |
|fetch_insider.py | 125 | 125 | both differ (2 changed lines) mounted | root |
|fetch_market_cap.py | 245 | 0 | backend copy empty mounted | root |
|fetch_option_gex_theta.py | 103 | 0 | backend copy empty mounted | root |
|fetch_option_oi_theta.py | 94 | 0 | backend copy empty mounted | root |
|fetch_sec_events.py | 123 | 0 | backend copy empty mounted | root |
|fetch_short_interest.py | 68 | 0 | backend copy empty mounted | root |
|fetch_ust_rates.py | 225 | 0 | backend copy empty mounted | root |
|fundamentals.py | 174 | 0 | backend copy empty mounted | root |
|ground_earnings.py | 131 | 0 | backend copy empty mounted | root |
|h4_c_conviction.py | 233 | 0 | backend copy empty mounted | root |
|h4_c_ema.py | 129 | 0 | backend copy empty mounted | root |
|h4_c_enhance.py | 307 | 0 | backend copy empty mounted | root |
|h4_c_fees.py | 63 | 0 | backend copy empty mounted | root |
|h4_c_final.py | 118 | 0 | backend copy empty mounted | root |
|h4_c_indicators.py | 238 | 0 | backend copy empty mounted | root |
|h4_c_liquidfloor.py | 105 | 0 | backend copy empty mounted | root |
|h4_c_live_scan.py | 254 | 0 | backend copy empty mounted | root |
|h4_c_options.py | 134 | 0 | backend copy empty mounted | root |
|h4_c_optstrat.py | 149 | 0 | backend copy empty mounted | root |
|h4_c_portfolio.py | 257 | 0 | backend copy empty mounted | root |
|h4_c_regime.py | 197 | 0 | backend copy empty mounted | root |
|h4_c_short.py | 187 | 0 | backend copy empty mounted | root |
|h4_c_upside.py | 171 | 0 | backend copy empty mounted | root |
|h4_c_volpick.py | 148 | 0 | backend copy empty mounted | root |
|h4_on_signals_study.py | 534 | 0 | backend copy empty mounted | root |
|h4_study.py | 532 | 0 | backend copy empty mounted | root |
|h4_vol_ddfix.py | 152 | 0 | backend copy empty mounted | root |
|h4_vol_dipbuy.py | 128 | 0 | backend copy empty mounted | root |
|h4_vol_universe.py | 129 | 0 | backend copy empty mounted | root |
|indicators.py | 584 | 0 | backend copy empty mounted | root |
|intraday_data.py | 111 | 0 | backend copy empty mounted | root |
|intramonth_overlay.py | 124 | 0 | backend copy empty mounted | root |
|live_firing_scan.py | 224 | 0 | backend copy empty mounted | root |
|market_regime.py | 166 | 0 | backend copy empty mounted | root |
|news_overreaction.py | 293 | 0 | backend copy empty mounted | root |
|oi_manifest.py | 47 | 0 | backend copy empty mounted | root |
|oversold_bounce.py | 163 | 0 | backend copy empty mounted | root |
|pit_fundamentals.py | 511 | 0 | backend copy empty mounted | root |
|portfolio_blender.py | 267 | 0 | backend copy empty mounted | root |
|profitability_guard.py | 59 | 0 | backend copy empty mounted | root |
|profitability_guard_study.py | 212 | 0 | backend copy empty mounted | root |
|rates.py | 226 | 0 | backend copy empty mounted | root |
|regime_scan.py | 148 | 0 | backend copy empty mounted | root |
|rotation_call_scan.py | 174 | 0 | backend copy empty mounted | root |
|rotation_pick_scan.py | 348 | 0 | backend copy empty mounted | root |
|rs_methods_backtest.py | 414 | 0 | backend copy empty mounted | root |
|rsi_4h_study.py | 260 | 0 | backend copy empty mounted | root |
|sector_holdings.py | 890 | 0 | backend copy empty mounted | root |
|seq_fundamental_study.py | 521 | 0 | backend copy empty mounted | root |
|signal_firing_scan.py | 102 | 0 | backend copy empty mounted | root |
|stock_drawdown_study.py | 176 | 0 | backend copy empty mounted | root |
|stock_drilldown.py | 309 | 0 | backend copy empty mounted | root |
|stock_studies.py | 255 | 0 | backend copy empty mounted | root |
|stock_studies_v2.py | 280 | 0 | backend copy empty mounted | root |
|strategy_lab.py | 252 | 0 | backend copy empty mounted | root |
|studies.py | 3432 | 0 | backend copy empty mounted | root |
|study_curves.py | 207 | 0 | backend copy empty mounted | root |
|synthetic_ma_cross.py | 175 | 0 | backend copy empty mounted | root |
|test_h4_c_indicators.py | 69 | 0 | backend copy empty mounted | root |
|test_h4_c_upside.py | 42 | 0 | backend copy empty mounted | root |
|test_h4_on_signals.py | 85 | 0 | backend copy empty mounted | root |
|test_h4_study.py | 122 | 0 | backend copy empty mounted | root |
|test_pit_fundamentals.py | 151 | 0 | backend copy empty mounted | root |
|trend_analyzer.py | 194 | 0 | backend copy empty mounted | root |
|trend_stock_studies.py | 349 | 0 | backend copy empty mounted | root |
|trend_studies.py | 269 | 0 | backend copy empty mounted | root |
|value_ranking_lab.py | 192 | 0 | backend copy empty mounted | root |
|vol_shock_study.py | 250 | 0 | backend copy empty mounted | root |

## The four real divergences

- `backtest_concept.py`: root adds `_rotate_in_monthend` (month-end ROTATE IN timing signal); backend copy is the older version.
- `backtest_lowpb.py`: root uses `price_basis.as_traded_close` for P/B (as-traded price, see item 59) and adds `t_excess`
  (t of monthly excess vs SPY); backend copy lacks both. Root is correct.
- `fetch_insider.py`: root loops to `datetime.now().year + 1`, backend hard-codes 2027. Root is correct.
- `fetch_delisted.py`: backend is a 3-line "NOT USED" stub pointing at the root file.

Recommended follow-up (not done here, it touches shared code): delete the stale non-empty backend twins or replace
them with the same one-line stub as `fetch_delisted.py`, so nobody edits the copy that never runs.
