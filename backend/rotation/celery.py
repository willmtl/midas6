import os
from celery import Celery
from celery.schedules import crontab
from celery.signals import beat_init

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")

app = Celery("rotation")
app.config_from_object("django.conf:settings", namespace="CELERY")
# The @shared_task definitions live in api/celery_tasks.py, NOT api/tasks.py. Celery's autodiscover
# defaults to a module named "tasks", so pointing it at "api" alone imports api/tasks.py (which has
# NO tasks) and registers nothing — the worker then rejects every scheduled job as "unregistered"
# and the entire beat pipeline silently no-ops. related_name pins it to the real module; it is
# imported lazily on worker finalize (after django.setup()), so there is no circular-import risk.
app.autodiscover_tasks(["api"], related_name="celery_tasks")

# Periodic tasks
app.conf.beat_schedule = {
    "update-candles-hourly": {
        "task": "api.celery_tasks.update_candles",
        "schedule": crontab(minute=0),  # Every hour
    },
    "recompute-scan-hourly": {
        "task": "api.celery_tasks.recompute_scan",
        "schedule": crontab(minute=5),  # 5 min after candle update
    },
    # Daily "suddenly fresh" alert. Runs once/day after candles refresh.
    # crontab is UTC unless CELERY_TIMEZONE is set; 21:15 UTC ≈ after US close.
    "fresh-alert-daily": {
        "task": "api.celery_tasks.check_fresh_alert",
        "schedule": crontab(hour=21, minute=15),
    },
    # Point-in-time fundamentals refresh. Runs before the stock sweep (21:45) so the
    # sweep buckets trades against fresh quarterly financials. 21:30 UTC.
    "financial-history-daily": {
        "task": "api.celery_tasks.fetch_financial_history",
        "schedule": crontab(hour=21, minute=30),
    },
    # Insider open-market transactions refresh (SEC bulk Form 345). 21:35 UTC, after
    # financials (21:30) and before the sweep (21:45).
    "insider-daily": {
        "task": "api.celery_tasks.fetch_insider_data",
        "schedule": crontab(hour=21, minute=35),
    },
    # 13D/13G (activist / passive 5%+ stake) filings. 21:40 UTC, before the sweep.
    "sec-events-daily": {
        "task": "api.celery_tasks.fetch_sec_events",
        "schedule": crontab(hour=21, minute=40),
    },
    # EODHD news + sentiment for the universe → NewsItem. Incremental (last 10d, deduped).
    # No-op without EODHD_API_KEY. 21:00 UTC, before the fundamentals chain.
    "eodhd-news-daily": {
        "task": "api.celery_tasks.run_eodhd_news",
        "schedule": crontab(hour=21, minute=0),
    },
    # EODHD earnings dates + EPS surprises → EarningsEvent (PEAD + earnings-proximity awareness).
    # 21:05 UTC.
    "eodhd-earnings-daily": {
        "task": "api.celery_tasks.run_eodhd_earnings",
        "schedule": crontab(hour=21, minute=5),
    },
    # EODHD analyst estimate revisions (current vs 7d/30d) → EstimateRevision. The Earnings::Trend
    # endpoint returns ONLY the current snapshot — no history, NOT backfillable — so a PIT revision-
    # momentum series can only accrue FORWARD. Weekly (~4 asof/mo) would take years to build a usable
    # backtest; run WEEKDAY-DAILY (~21 asof/mo) to build it at monthly-rebalance resolution in months.
    # ~1174 API calls/run; no-op without EODHD_API_KEY. 21:10 UTC Mon–Fri. [[always-want-history]]
    "eodhd-estimates-daily": {
        "task": "api.celery_tasks.run_eodhd_estimates",
        "schedule": crontab(hour=21, minute=10, day_of_week="1-5"),
    },
    # DISABLED 2026-08-09 (cutover to local LLM): classify_recent_news uses the Anthropic API and
    # sends headlines OUT of Docker, against the local-only constraint. The playbook fade flag +
    # news-horizon scanner now read the LOCAL labels (local_impact/local_rating) produced on the whole
    # corpus by classify_news_local (23:15). The Anthropic task is left DEFINED (api/celery_tasks.py)
    # for manual/emergency use but is no longer scheduled — nothing leaves the container.
    # "classify-recent-news-daily": {
    #     "task": "api.celery_tasks.classify_recent_news",
    #     "schedule": crontab(hour=22, minute=40),
    # },
    # Sector/ETF studies engine (every signal × exit over the 93 ETFs). Incremental —
    # computes only is_computed=False, so this is a no-op most nights and auto-picks up any
    # newly-added signal without a manual POST. Before the fundamentals chain. 21:20 UTC.
    "sector-studies-daily": {
        "task": "api.celery_tasks.run_new_studies",
        "schedule": crontab(hour=21, minute=20),
    },
    # All-on-all stock sweep. DEACTIVATED 2026-10-11 (per user): heaviest job in the system
    # (~25.6k combos/stock, peaks ~31GiB at jobs=16 and can OOM Postgres on the shared box),
    # and the Individual-Stocks research tab it feeds is no longer needed. Re-enable by
    # uncommenting; see [[stock-sweep-memory-oom]] for the memory/jobs caveats.
    # "stock-studies-daily": {
    #     "task": "api.celery_tasks.run_stock_studies",
    #     "schedule": crontab(hour=21, minute=45),
    # },
    # Sortino-RSI cross scan (4-bar window) + TradingView-importable watchlist. Single-process,
    # light. 22:05 UTC, after the data refresh. Produces sortino_watchlist.txt (import into TV).
    # De-SPAC / reverse-merger paper shorts: new Item 5.06 closings + IBKR fee marks. 22:50 UTC, weekdays.
    "shell-paper-daily": {
        "task": "api.celery_tasks.shell_paper_daily",
        "schedule": crontab(hour=22, minute=50, day_of_week="1-5"),
    },
    # Stock-offering (at-the-market) paper shorts (Sharpe-3 round 44 lead): new 8-K offerings + IBKR fee. 23:30 UTC, weekdays.
    "atm-paper-daily": {
        "task": "api.celery_tasks.atm_paper_daily",
        "schedule": crontab(hour=23, minute=30, day_of_week="1-5"),
    },
    # Short-squeeze fade paper shorts (RESEARCH_LOG 193): new triggers + IBKR fee/locate. 23:10 UTC, weekdays.
    "squeeze-fade-paper-daily": {
        "task": "api.celery_tasks.squeeze_fade_paper_daily",
        "schedule": crontab(hour=23, minute=10, day_of_week="1-5"),
    },
    "sortino-watchlist-nightly": {
        "task": "api.celery_tasks.run_sortino_watchlist",
        "schedule": crontab(hour=22, minute=5),
    },
    # LOCAL-LLM news classification (on-box qwen, nothing leaves Docker): category + off-ticker
    # guard for news rows added by the nightly EODHD import. Incremental (off_ticker IS NULL,
    # moved-first, bounded). Runs late, after the heavy compute chain, so it doesn't contend with
    # the stock sweep / scans for the worker pool. 23:15 UTC.
    "news-classify-local-daily": {
        "task": "api.celery_tasks.classify_news_local",
        "schedule": crontab(hour=23, minute=15),
    },
    # Firing-now scan. Runs after the stock sweep (needs its StockStudy results to pick
    # the top signals). 22:30 UTC.
    "live-firing-daily": {
        "task": "api.celery_tasks.run_live_firing",
        "schedule": crontab(hour=22, minute=30),
    },
    # A/D-divergence scan. Runs after the stock sweep (needs StockStudy for the historical
    # edge join) and after live-firing. 22:40 UTC.
    "ad-divergence-daily": {
        "task": "api.celery_tasks.run_ad_divergence",
        "schedule": crontab(hour=22, minute=40),
    },
    # News-horizon scan (recent material news → horizon-conditioned validated fades). After the
    # recent-news classification (22:40), before the playbook. 22:45 UTC.
    "news-horizon-daily": {
        "task": "api.celery_tasks.run_news_horizon",
        "schedule": crontab(hour=22, minute=45),
    },
    # Options snapshot — IV / put-call / skew / GEX per liquid US name (Polygon if key set, else
    # yfinance). Once/day, 22:15 UTC.
    "options-snapshot-daily": {
        "task": "api.celery_tasks.run_options_snapshot",
        "schedule": crontab(hour=22, minute=15),
    },
    # Dark-pool (off-exchange %) snapshot from Polygon trade tape. No-op without POLYGON_API_KEY.
    # Heavy (trade-level), so once/day after close. 22:20 UTC.
    "darkpool-snapshot-daily": {
        "task": "api.celery_tasks.run_darkpool_snapshot",
        "schedule": crontab(hour=22, minute=20),
    },
    # FINRA ATS (official weekly dark-pool volume). Public API, no key. FINRA publishes weekly with a
    # 2-4wk lag, so a weekly Sunday pull suffices. Full history in minutes; idempotent. 22:15 UTC Sun.
    "finra-ats-weekly": {
        "task": "api.celery_tasks.run_finra_ats",
        "schedule": crontab(hour=22, minute=15, day_of_week=0),
    },
    # Market-adjusted news event study (our-model read). After news-classify-local (23:15) so
    # local_dir/local_impact are fresh. 23:40 UTC.
    "news-event-study-daily": {
        "task": "api.celery_tasks.run_news_event_study",
        "schedule": crontab(hour=23, minute=40),
    },
    # IV calibration (implied vs realized move; per-ticker over/under-pricing). Slow-moving → weekly.
    "iv-calibration-weekly": {
        "task": "api.celery_tasks.run_iv_calibration_task",
        "schedule": crontab(hour=23, minute=50, day_of_week=0),
    },
    # Playbook refresh (sector board + ranked candidates). After A/D-divergence. 22:50 UTC.
    "playbook-daily": {
        "task": "api.celery_tasks.run_playbook",
        "schedule": crontab(hour=22, minute=50),
    },
    # Forward paper-trade record: snapshot today's Playbook picks + mark to market. MUST run
    # after the playbook refresh (reads playbook.json). 23:00 UTC. This accumulates the real
    # out-of-sample track record over time.
    "paper-trades-daily": {
        "task": "api.celery_tasks.run_paper_trades",
        "schedule": crontab(hour=23, minute=0),
    },
    # Portfolio backtest equity curve. Heavy (~minutes) and barely changes day-to-day, so
    # weekly — Sundays 23:30 UTC.
    "equity-curve-weekly": {
        "task": "api.celery_tasks.run_equity_curve",
        "schedule": crontab(hour=23, minute=30, day_of_week=0),
    },
    # Research/Lab comparison matrices. Heavy; weekly — Sundays 23:50 UTC (after equity curve).
    "research-weekly": {
        "task": "api.celery_tasks.run_research",
        "schedule": crontab(hour=23, minute=50, day_of_week=0),
    },
    # Backtest lab (root backtest_concept.py → .data/studies/backtest_concept.json). Runs after the
    # fundamentals (21:30) + stock-studies (21:45) chain so candles + fundamentals are fresh. 22:45 UTC.
    "backtest-lab-nightly": {
        "task": "api.celery_tasks.run_backtest_lab",
        "schedule": crontab(hour=22, minute=45),
    },
    # rotation-edge decomposition (pick vs rotation vs both, 200MA both-numbers, value×technical)
    "backtest-decomp-nightly": {
        "task": "api.celery_tasks.run_backtest_decomp",
        "schedule": crontab(hour=23, minute=5),
    },
    # EODHD extra data sources — split before/after the study window so they're fresh for studies.
    "eodhd-corp-actions": {          # splits + dividends (feeds FINRA split adjustment)
        "task": "api.celery_tasks.run_corp_actions",
        "schedule": crontab(hour=20, minute=40),
    },
    "eodhd-ust-rates": {             # official Treasury curve → rates regime
        "task": "api.celery_tasks.run_ust_rates",
        "schedule": crontab(hour=20, minute=45),
    },
    "eodhd-congress-trades": {       # legislator trades
        "task": "api.celery_tasks.run_congress_trades",
        "schedule": crontab(hour=20, minute=50),
    },
    "eodhd-market-cap": {            # historical market cap + CUSIP/CIK/ISIN
        "task": "api.celery_tasks.run_market_cap",
        "schedule": crontab(hour=20, minute=55),
    },
    "polygon-etf-flows": {           # ETF fund flows (Polygon shares outstanding → creation/redemption)
        "task": "api.celery_tasks.run_etf_flows",
        "schedule": crontab(hour=21, minute=0),
    },
    "fred-macro-daily": {            # FRED macro/liquidity (M2, net liquidity, HY spread, curve)
        "task": "api.celery_tasks.run_fred",
        "schedule": crontab(hour=21, minute=8),
    },
    "eodhd-delisted-weekly": {       # survivorship-free reference (weekly)
        "task": "api.celery_tasks.run_delisted",
        "schedule": crontab(hour=21, minute=5, day_of_week=0),
    },
    "eodhd-analyst-ratings-weekly": {   # analyst buy/hold/sell distribution → Fundamental
        "task": "api.celery_tasks.run_eodhd_analyst_ratings",
        "schedule": crontab(hour=21, minute=12, day_of_week=0),
    },
    "congress-study-nightly": {         # legislator-trade forward-return study (after data refresh)
        "task": "api.celery_tasks.run_congress_study",
        "schedule": crontab(hour=23, minute=20),
    },
    "delisted-survivorship-weekly": {   # survivorship-bias audit
        "task": "api.celery_tasks.run_delisted_survivorship",
        "schedule": crontab(hour=21, minute=20, day_of_week=0),
    },
    "darkpool-backtest-nightly": {      # historical dark-pool equity-curve backtest
        "task": "api.celery_tasks.run_darkpool_backtest",
        "schedule": crontab(hour=23, minute=30),
    },
    "congress-backtest-nightly": {      # legislator-trade equity-curve backtest
        "task": "api.celery_tasks.run_congress_backtest",
        "schedule": crontab(hour=23, minute=35),
    },
    "vol-shock-study-nightly": {        # vol-normalized shock continuation + slices + exit-ladder
        "task": "api.celery_tasks.run_vol_shock_study",
        "schedule": crontab(hour=23, minute=45),
    },
    "burst-scan-nightly": {             # short-term burst + global confluence (after stock sweep/AD)
        "task": "api.celery_tasks.run_burst_scan",
        "schedule": crontab(hour=22, minute=55),
    },
    "ground-earnings-nightly": {        # grounded earnings verdict (EPS+guidance), after financials
        "task": "api.celery_tasks.run_ground_earnings",
        "schedule": crontab(hour=21, minute=55),
    },
    "signal-firing-nightly": {          # per-signal firing scan (all signals × universe) for Studies
        "task": "api.celery_tasks.run_signal_firing",
        "schedule": crontab(hour=22, minute=10),
    },
    "sector-acceleration-nightly": {    # sector-acceleration leaderboard (the validated sector signal) — 22:03
        "task": "api.celery_tasks.run_sector_acceleration",
        "schedule": crontab(hour=22, minute=3),
    },
    # refresh the live blend's data BEFORE the rotation-pick scan (else implied-upside decays to stale/empty
    # and the blend reverts to cheapest-P/B). Fast (~1-2min each); Polygon egress.
    "refresh-analyst-ratings-nightly": {
        "task": "api.celery_tasks.refresh_analyst_ratings",
        "schedule": crontab(hour=21, minute=50),
    },
    "refresh-short-interest-nightly": {
        "task": "api.celery_tasks.refresh_short_interest",
        "schedule": crontab(hour=21, minute=55),
    },
    "rotation-picks-nightly": {         # live rotation-pick basket (blend: cheap-P/B × analyst-upside; bear->FCF)
        "task": "api.celery_tasks.run_rotation_picks",
        "schedule": crontab(hour=22, minute=5),
    },
    "rotation-call-nightly": {          # flagship Rotation Call (regime-leaders ∩ value ∩ oversold entry)
        "task": "api.celery_tasks.run_rotation_call",
        "schedule": crontab(hour=22, minute=7),
    },
    "analyst-revision-nightly": {       # 2nd book: analyst target-revision momentum, large-cap (uncorrelated)
        "task": "api.celery_tasks.run_analyst_revision",
        "schedule": crontab(hour=22, minute=8),
    },
    # rotation-picks-regime-nightly removed: nothing reads ROTATION_REGIME, so it re-ran the live basket into
    # BacktestResult[rotation_picks] 2 min after the real run (no separate comparison was ever produced).
    "live-conviction-nightly": {        # score live basket 0-5, tag perfect plays — after picks — 22:12 UTC
        "task": "api.celery_tasks.run_live_conviction",
        "schedule": crontab(hour=22, minute=12),
    },
    "h4-c-live-nightly": {              # live H4 dip-buy on the C basket (oversold dip × analyst upside) + alert — after picks
        "task": "api.celery_tasks.run_h4_c_live",
        "schedule": crontab(hour=22, minute=25),
    },
    "swing-scanner-close": {            # crash-bounce BUY/WATCH alert on today's closes — runs in the post-close chain (CHAINS below)
        "task": "api.celery_tasks.run_swing_scanner",
        "schedule": crontab(hour=21, minute=40, day_of_week="1-5"),
    },
    "profitability-guard-weekly": {     # value-trap guard study (slow-moving) — Sundays 23:55 UTC
        "task": "api.celery_tasks.run_profitability_guard",
        "schedule": crontab(hour=23, minute=55, day_of_week=0),
    },
    "factor-lab-weekly": {              # factor sweep (best-return search) — Sundays 23:58 UTC
        "task": "api.celery_tasks.run_factor_lab",
        "schedule": crontab(hour=23, minute=58, day_of_week=0),
    },
    "portfolio-blender-weekly": {       # sleeve-mix study (core value + capitulation) — Sat 23:58 UTC
        "task": "api.celery_tasks.run_portfolio_blender",
        "schedule": crontab(hour=23, minute=58, day_of_week=6),
    },
    "strategy-lab-weekly": {            # rotation-vs-rules decomposition — Sat 23:52 UTC
        "task": "api.celery_tasks.run_strategy_lab",
        "schedule": crontab(hour=23, minute=52, day_of_week=6),
    },
    "value-ranking-weekly": {           # which value metric picks the best name — Sat 23:46 UTC
        "task": "api.celery_tasks.run_value_ranking",
        "schedule": crontab(hour=23, minute=46, day_of_week=6),
    },
    "return-lab-weekly": {              # 4 return levers (concentration/leverage/orthogonal/regime) — Sat 23:40 UTC
        "task": "api.celery_tasks.run_return_lab",
        "schedule": crontab(hour=23, minute=40, day_of_week=6),
    },
    "deep-pool-weekly": {               # more-stocks-per-ETF (top-20 vs full pool) — Sat 23:34 UTC
        "task": "api.celery_tasks.run_deep_pool",
        "schedule": crontab(hour=23, minute=34, day_of_week=6),
    },
    "bear-defense-weekly": {            # dual-momentum bear overlay — Sat 23:30 UTC
        "task": "api.celery_tasks.run_bear_defense",
        "schedule": crontab(hour=23, minute=30, day_of_week=6),
    },
    "v2-strategy-weekly": {             # stacked v2 decomposition — Sat 23:26 UTC
        "task": "api.celery_tasks.run_v2_strategy",
        "schedule": crontab(hour=23, minute=26, day_of_week=6),
    },
    "walk-forward-weekly": {            # subperiod validation — Sat 23:22 UTC
        "task": "api.celery_tasks.run_walk_forward",
        "schedule": crontab(hour=23, minute=22, day_of_week=6),
    },

    # Live ETF universe growth: refresh the EODHD-expanded constituents so the live scanner's pool tracks
    # current ETF membership (backtests stay on the frozen top-20). Weekly Sun 20:05, before the recomputes.
    "expanded-universe-weekly": {
        "task": "api.celery_tasks.refresh_expanded_universe",
        "schedule": crontab(hour=20, minute=5, day_of_week=0),
    },
    # Backfill candles + PIT financials for any NEW constituent from the refresh above, so newly-added ETF
    # members become tradeable by the live scanner (else build_universe() never sees them). Sun 20:10, right
    # after the membership refresh (20:05) and before the recomputes. Idempotent / fetch-only-missing.
    "ensure-universe-data-weekly": {
        "task": "api.celery_tasks.ensure_universe_data",
        "schedule": crontab(hour=20, minute=10, day_of_week=0),
    },

    # ── FINVIZ VERSION pipeline (separate industry-rotation engine) + flagship tearsheet, self-maintaining ──
    # Weekly data refresh (Sun, before the nightly recomputes use it). Universe → fundamentals → candles,
    # in order; each only fetches what's missing so weeks after the first are fast.
    "finviz-universe-weekly": {         # re-scrape 11 sectors → 149 industries → all names
        "task": "api.celery_tasks.refresh_finviz_universe",
        "schedule": crontab(hour=20, minute=15, day_of_week=0),
    },
    "finviz-fundamentals-weekly": {     # EDGAR fundamentals for newly-missing Finviz names
        "task": "api.celery_tasks.refresh_finviz_fundamentals",
        "schedule": crontab(hour=20, minute=25, day_of_week=0),
    },
    "finviz-candles-weekly": {          # EODHD daily candles for newly-missing Finviz names (breadth unlock)
        "task": "api.celery_tasks.refresh_finviz_candles",
        "schedule": crontab(hour=20, minute=40, day_of_week=0),
    },
    "survivorship-flagship-weekly": {   # ETF flagship arms → BacktestResult[survivorship_smallcap] (dashboard)
        "task": "api.celery_tasks.recompute_survivorship_flagship",
        "schedule": crontab(hour=21, minute=10, day_of_week=0),
    },
    # Nightly: recompute the Finviz engine, then rebuild the flagship tearsheet (both tabs). Ordered so the
    # Finviz tab reads a fresh BacktestResult[finviz_rotation].
    "finviz-rotation-nightly": {
        "task": "api.celery_tasks.recompute_finviz_rotation",
        "schedule": crontab(hour=22, minute=40),
    },
    "flagship-doc-nightly": {           # FLAGSHIP_TRACE → enrich → HTML (after finviz recompute)
        "task": "api.celery_tasks.rebuild_flagship_doc",
        "schedule": crontab(hour=22, minute=55),
    },
    "forward-ledger-monthly": {         # freeze last month's book before its returns exist; day 2 retries a miss
        "task": "api.celery_tasks.forward_ledger_freeze",
        "schedule": crontab(hour=23, minute=30, day_of_month="1,2"),
    },
}

# Lean mode: only the jobs behind the three live books (Sortino double-DD watchlist, Flagship, Rotation Call)
# plus the data they read. Every other entry above stays defined but is NOT scheduled; add its name here to
# turn it back on. BEAT_ALL=1 restores the full schedule.
ACTIVE_JOBS = {
    # data the books read
    "update-candles-hourly",            # Candle (all three)
    "financial-history-daily",          # FinancialReport (flagship)
    "insider-daily",                    # InsiderBuy (flagship panel, loaded unconditionally)
    "eodhd-earnings-daily",             # EarningsEvent (flagship enrich)
    "fred-macro-daily",                 # MacroSeries (flagship regime panel)
    "eodhd-delisted-weekly",            # DelistedCompany (flagship survivorship + enrich)
    "refresh-analyst-ratings-nightly",  # .data/analyst_ratings.jsonl (flagship upside/upgrades)
    "refresh-short-interest-nightly",   # .data/short_interest_polygon.jsonl (flagship SI)
    "expanded-universe-weekly",         # .data/expanded_holdings.json (rotation call EXPANDED_UNIVERSE)
    "ensure-universe-data-weekly",      # candles + financials for new ETF constituents
    "finviz-universe-weekly",           # .data/finviz_universe.json (flagship universe)
    "finviz-fundamentals-weekly",       # financials for new Finviz names
    "finviz-candles-weekly",            # candles for new Finviz names
    # the books
    "sortino-watchlist-nightly",        # Sortino double-DD 4-bar scan -> site + TradingView watchlist
    "rotation-call-nightly",            # flagship Rotation Call
    "finviz-rotation-nightly",          # flagship BacktestResult[finviz_rotation]
    "flagship-doc-nightly",             # flagship trace -> enrich -> tearsheet HTML
}
# All auto updates are OFF: beat schedules nothing (2026-12-08). Run tasks by hand; BEAT_ACTIVE=1 restores
# ACTIVE_JOBS, BEAT_ALL=1 the full schedule.
if not os.environ.get("BEAT_ALL"):
    app.conf.beat_schedule = {k: v for k, v in app.conf.beat_schedule.items()
                              if os.environ.get("BEAT_ACTIVE") and k in ACTIVE_JOBS}

# Chains: the entries listed in each run one after another in a single api.celery_tasks.run_chain at the chain's
# time; their own "schedule" above is then unused. Beat cannot make an entry wait for another, so readers placed a
# few minutes after their writer raced it (books at 22:05-22:07 on candles fetched from 22:00, the flagship doc 15 min
# after a recompute allowed an hour, ensure-universe 5 min after the membership refresh, ...). Crontab is UTC
# (CELERY_TIMEZONE unset): the old 21:00 UTC candle run is 16:00 ET in winter, before the close is final, so the
# post-close chain starts at 22:00 UTC = 17:00 EST / 18:00 EDT, after the close and the vendor's EOD bars in both.
# Only entries that survived the BEAT_ACTIVE / BEAT_ALL filter above are run; a chain with none is not scheduled.
CHAINS = {
    "candles-hourly": (crontab(minute=0, hour="0-21,23"),       # 22:00 is the post-close chain's
                       ["update-candles-hourly", "recompute-scan-hourly"]),
    "post-close-nightly": (crontab(hour=22, minute=0),
                           ["update-candles-hourly", "recompute-scan-hourly", "fresh-alert-daily",
                            "swing-scanner-close",              # daily now: it alerts only when the last close is today (ET)
                            "sortino-watchlist-nightly", "rotation-call-nightly",
                            "rotation-picks-nightly", "live-conviction-nightly", "h4-c-live-nightly",
                            "finviz-rotation-nightly", "flagship-doc-nightly",
                            "live-firing-daily", "ad-divergence-daily", "news-horizon-daily", "playbook-daily",
                            "paper-trades-daily"]),
    "universe-weekly": (crontab(hour=20, minute=5, day_of_week=0),
                        ["expanded-universe-weekly", "ensure-universe-data-weekly",
                         "finviz-universe-weekly", "finviz-fundamentals-weekly", "finviz-candles-weekly"]),
}
_sched = app.conf.beat_schedule
_chained = {name: [_sched[k]["task"].rsplit(".", 1)[1] for k in members if k in _sched]
            for name, (_, members) in CHAINS.items()}
for _name, (_, _members) in CHAINS.items():
    for _k in _members:
        _sched.pop(_k, None)
for _name, _steps in _chained.items():
    if _steps:
        _sched[_name] = {"task": "api.celery_tasks.run_chain", "schedule": CHAINS[_name][0], "args": [_steps]}
app.conf.beat_schedule = _sched


@beat_init.connect
def _disable_unscheduled_jobs(sender=None, **kwargs):
    """The DatabaseScheduler copies beat_schedule into django_celery_beat's PeriodicTask table but never
    disables rows whose entry was dropped, so they would keep firing (and catch up on start). Disable them."""
    from django_celery_beat.models import PeriodicTask, PeriodicTasks
    keep = set(app.conf.beat_schedule) | {"celery.backend_cleanup"}
    n = PeriodicTask.objects.filter(enabled=True).exclude(name__in=keep).update(enabled=False)
    n += PeriodicTask.objects.filter(enabled=False, name__in=keep).update(enabled=True)  # back in the schedule: update_or_create never resets enabled
    if n:
        PeriodicTasks.update_changed()
