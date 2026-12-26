# Data map

Where every dataset lives, who writes it, and the rules for reading and refetching it. Read this before fetching
anything: most data is already on disk. Sources, API keys and tiers: [README.md](README.md#data-dependencies) and
[engine/README.md](engine/README.md#data-providers); parquet column schemas:
[engine/README.md](engine/README.md#data-schema-parquet-cache).

## Stores

| Store | Path | Written by | Holds |
|---|---|---|---|
| Postgres | compose service `db` (`db:5432`) | Django models `backend/core/models.py`, Celery tasks, `fetch_*.py` | candles, delisted companies, sectors/holdings, financial reports, trades; the backend's source of truth |
| DB dump | `rotation_db_2026-10-01.sql` (project folder, 4.4G, gitignored) | manual `pg_dump` | snapshot of the DB above; restore only into a fresh database |
| Engine cache | `engine/.cache/` in **each worktree** (gitignored) | `engine/data.py` `_cached()` and `engine/experiments/*` | parquet market data (bars, option chains, OI, FRED...), study outputs; see below |
| Legacy data | `.data/` in the project folder (gitignored, mounted at `/app/.data`) | root scripts, `backend/*` studies | JSON candles, intraday bars, TradingView exports, study results; see below |

| Polymarket up/down books + Binance | `polymm/data/YYYY-MM-DD.jsonl.gz` (gitignored, ~2 GB/day) | polymm, written by `polymm/record.py` / stack service `polymm-recorder` | see polymm/README.md |

## engine/.cache (research engine)

Point-in-time, write-once fetch caches (safe to share between worktrees):

| Dir | Content | Source |
|---|---|---|
| `bars/`, `bars1m/`, `bars5m/`, `bars5m_q/`, `m15/`, `openbar/`, `grouped/`, `diary_grouped/` | stock/ETF bars (daily, 1m, 5m, 15m, open bar, whole-market grouped days) | Polygon, EODHD before Polygon history |
| `iv_eod/<tk>/<YYYYMMDD>` | ThetaData EOD greeks for one session (17:15 close): expirations <= 50d, 3 strikes around spot, vendor `implied_vol`, `underlying_price`; `engine.data.iv_day()`, 30d ATM IV via `atm_iv30()`. History back to 2019 | ThetaData `option_history_greeks_eod` (expiration=*, one day per call, ~2-4s) |
| `chain_eod/`, `chain_eod_m/` | option chains, **16:15 EOD** quotes | ThetaData |
| `chain_1550/` | option chains, **15:50** quotes (the ones to use for fills) | ThetaData |
| `chain1m/`, `chain5m/`, `q1s/`, `chain_evt/`, `leaps/` | intraday / per-contract option quotes, event and LEAPS chains | ThetaData. `chain5m/IBIT`: 2024-11-19+, expirations <= 14d (`engine/experiments/ideas100c/fetch_ibit5m.py`) |
| `open_interest/` | OI per ticker-year | ThetaData |
| `splits/`, `dividends/`, `earnings/`, `fred/` | corporate actions, EPS dates, macro series (file name carries the fetch date) | Polygon, EODHD, FRED |
| `finra/`, `gdelt/` | FINRA weekly OTC volume, GDELT news tone | FINRA, GDELT |
| `iborrowdesk/usa.parquet` | stock borrow fee %, rebate %, shares available (IB), `engine.data.borrow()` | IBorrowDesk export, project `.data/iborrowdesk-export-*.zip` (usa, canada, europe, asia, mexico) |
| `ib1m/QQQ/{TRADES,BID_ASK}/<day>.parquet` | QQQ regular-session 1m bars from IBKR: trades (with average price) and BID_ASK (open = time-average bid, close = time-average ask) | IBKR read-only API, `engine/experiments/noise_band_paper.py` |
| `expirations/`, `regsho/`, `sec_ftd/`, `edgar/` | option expiration lists, Reg SHO threshold lists, SEC fails-to-deliver, EDGAR filings | ThetaData, Nasdaq, SEC |
| `edgar/dei_shares/<cik>`, `studies/squeeze_cik/<ticker>` | SEC shares outstanding per filing cover (point-in-time, 2009+); ticker -> CIK for delisted names | SEC companyconcept, Polygon reference (`short_squeeze_warn.shares_out` / `cik_of`) |
| `crypto1h/` | crypto 1h bars (BTC ETH SOL ADA AVAX BNB DOGE XRP, `<SYM>-USD.CC_<fetch date>`), 2020-10 → | EODHD (`intraday_data.fetch_1h`) |
| `onchain_btc/` | BTC on-chain + Binance inputs of the saved BTC sleeve (cm_btc, cm_usdt, bn_klines, bn_funding, bn_metrics parquet), fetched 2026-12-25 to 12-24; copy into `engine/experiments/onchain_btc/` to run its scripts | Coin Metrics community API, Binance (`onchain_btc/fetch_a.py`, `fetch_bnm.py`; fetch_bnm needs `mkdir bnm`) |
| `kalshi/` | Kalshi daily BTC range (KXBTC 5 pm ET): settled event list, `markets/<event>` (strikes, result), `candles/<event>` (hourly yes bid/ask, buckets within 6% of spot), 2024-06 → | Kalshi public API (`experiments/kalshi_btc_range.py`) |
| `deribit/` | BTC DVOL (30-day implied vol index), hourly, 2024-05 →; daily `dvol_btc_1d_20261226.parquet` 2021-03-24 → (ideas100b/fetch_dvol_daily.py); `options_trades/btc_opt_trades_0800_*.parquet` option prints 08:00-09:00 UTC, 2024-11-21 → | Deribit public API |
| `deribit/options_trades/` | Deribit BTC option trades (price, mark, iv, index, size, side), `btc_opt_trades_0800_<year>.parquet`; history API has nothing before 2024-11-21 | history.deribit.com (ideas100/fetch/deribit_option_trades.py) |
| `cboe_vx/` | Cboe VX (VIX futures) monthly contract settlement histories, one CSV per expiry `VX_<expiry>.csv` (Trade Date, Futures, OHLC, Settle, volume, OI), expiries 2019-07..2027-10 | cdn.cboe.com free CSVs (ideas100c/fetch_vx.py) |
| `cboe_skew/` | Cboe SKEW index daily close 1990-01 →, `SKEW_History.csv` (DATE, SKEW) | cdn.cboe.com, `engine/experiments/ideas100c/fetch_68_100.py skew` |
| `wiki/views/` | Wikipedia daily pageviews 2015-07 → per article (`<Article>.parquet`: Avian_influenza, H5N1, Bitcoin, Stock_market_crash, ...) | Wikimedia REST API, `fetch_68_100.py wiki` |
| `bars1m_m/<TK>/<YYYY-MM>.parquet` | Polygon 1-minute bars (unadjusted, with VWAP) per month 2020-01 → 2026-11; QQQ, SPY, IWM | `engine/experiments/vwap_fade.py bars1`, `fetch_68_100.py m1` |
| `treasury/auctions_10_30.parquet` | TreasuryDirect 10- and 30-year auction results (all fields as strings: auctionDate, highYield, ...) | `fetch_68_100.py auct` |
| `polymarket_hist/` | `markets.parquet`: 552k closed markets with volume >= \$10k, 2018-06 →; `prices/<YYYY-MM>.parquet` (token, t, p): 12-hour prices only, markets >= \$250k + Fed/FOMC markets >= \$10k; `earnings_prices.parquet`: 12-hour prices of 499 earnings-beat market tokens (ideas100b/fetch_pm_listing_extra.py); AMM era (2020-22) has no prices | Polymarket gamma + data-api v2/prices-history (ideas100/fetch/polymarket_*.py) |
| `kalshi_hist/` | Kalshi `events_/markets_/candles_<SERIES>.parquet` (hourly yes bid/ask/last, daily if > 4,990 h): CPI, CPI yoy, core CPI, core CPI yoy, NYC high temp 2021 →; Chicago, Miami, Austin, KXINX, KXNASDAQ100 in progress | Kalshi API (ideas100/fetch/kalshi_hist.py, resumes from `_work/`) |
| `binance_listings/` | Binance new-listing announcements (catalog 48), 2,326 rows 2017-07 → 2026-12; `klines1h.parquet`: 1h spot klines from 24 h before to ~8 days after each spot listing (USDT pair else BTC pair, delisted pairs missing), 78k rows (ideas100b/fetch_pm_listing_extra.py) | Binance CMS API (ideas100/fetch/binance_listings.py) |
| `jgb/` | Japan government bond yields by tenor, daily (MoF jgbcm CSVs, shift_jis) | MoF Japan (ideas100b/fetch_jgb.py) |
| `treasury/` | `dts_deposits_withdrawals.parquet` Daily Treasury Statement deposits/withdrawals 2005-10 → (category names change over time; individual refunds = "Taxes - Individual Tax Refunds (EFT)" from 2023-02); `tic_monthly.parquet` TIC net foreign purchases (s1 1977-2023-01, SLT 2023-02 →) | Fiscal Data API, Treasury TIC (`experiments/ideas100/fetch/`) |
| `eia/` | EIA weekly petroleum: gasoline product supplied (WGFUPUS2), gasoline stocks (WGTSTUS1), crude stocks incl. SPR (WCRSTUS1), refinery utilisation (WPULEUS3), SPR stocks (WCSSTUS1, `eia/WCSSTUS1.parquet`), 1990 → | EIA HTML history pages (xls returns 403) |
| `ici/ici_flows.parquet` | ICI fund flows: monthly mutual funds 2007 →, ETFs 2014 →; weekly gappy (Wayback snapshots) | ici.org |
| `ports/port_teu_monthly.parquet` | Port of Los Angeles 2015 → and Long Beach 1996 → monthly TEUs (loaded/empty imports/exports) | port sites, Wayback |
| `dow/` | Dow Jones Industrial Average changes 1896 → and membership at every change since 1999 (with tickers) | Wikipedia |
| `ndx_hist/` | Nasdaq-100 component changes (added / removed ticker per date, ~1985 → 2026-12) as Wikipedia "Historical components of the Nasdaq-100" wikitext; parsed by `ideas100d/n403_ndx.py` | Wikipedia |
| `lobbying/` | Senate LDA filings (> \$500k first, 2015 →) and client x quarter spend; fetch in progress via `lda_fetch.sh` | lda.gov API |
| `sec_xbrl/` | SEC XBRL frames (31 tags, 2009-2026, latest filed value per period, not point-in-time), company_tickers, MSTR companyfacts, DEF 14A pledge hits 2010-2026 | data.sec.gov frames API, efts.sec.gov |
| `backend/<name>/` | backend study panels (were `backend/_<name>/`): `alt` EODHD earnings/insider/sentiment, `bb` buyback/share-count panels, `intraday` EODHD 1m, `chain_SPY`, `0dte`, `flow`, `eflow`, `straddle`, `iv_month`, `iv_wk` option pulls; scripts run from `/app` read `engine/.cache/backend/<name>/` | EODHD, ThetaData, SEC (`backend/sharpe3_*_fetch.py`, `buyback_explore_prep.py`) |

Everything else (top-level `*.csv`/`*.pkl`/`*.parquet`, `studies/`, `paper/`, `tv/`, `tools/`, `pydeps/`) is study
output or scratch, rewritten in place by its script: worktree-local, never shared.

### Coverage (shared store, 2026-12-23)

| Dir | Tickers / series | Span | Size |
|---|---|---|---|
| `bars/` | 11,376 tickers (incl. delisted) | 1990 → 2026-12 | 3.6G |
| `bars1m/`, `bars5m/` | ~5,200 tickers, one file per day | 2020 → | 1.0G, 0.7G |
| `m15/`, `openbar/` | 510 tickers per year | | 0.5G |
| `grouped/` | whole US market, one file per day | 2017-01 → 2026-12 | 0.8G |
| `chain_1550/` | AAPL AMZN AVGO BRK.B COST GOOGL IWM JNJ JPM META MSFT NFLX NVDA QQQ SPY TSLA V VXX WMT XLE XLF XLK XLV (2020-25); all ~78 pullback10 swing names (ADBE BA BAC CRM ... WFC, see the folder): single days only (`days/YYYYMMDD`, swing entry/exit/expiry/take-profit days and random placebo days 2020-25, bull_call_swing / bull_call_swing2 / bull_call_ivr); SMH: last session of every week 2020-01 → 2026-12 (`days/YYYYMMDD`, 365 days, margin_leads_fetch_smh.py) | 2020-01 → 2026-12 | 1.0G |
| `chain_eod/` | 210 names, per ticker-year | 2020 → | 2.2G |
| `chain_eod_m/` | 200 names, monthly, ~12 DTE | 2020 → | 0.2G |
| `chain5m/` | 140 names | 2020-03 → 2026-12 | 2.2G |
| `chain1m/` | QQQ, SPXW | 2020-03 → 2026-12 | 1.8G |
| `leaps/`, `chain_evt/` | 151, 57 names | | 0.3G |
| `open_interest/` | 37 large caps + SPY QQQ IWM GLD | 2020 → | 0.2G |
| `earnings/`, `dividends/`, `splits/` | 6,334 / 1,426 tickers | | small |
| `fred/` | 64 series (VIXCLS, VXNCLS, BAA10Y, DTB3, CPIAUCSL, WALCL, DEXCAUS, OVXCLS, GVZCLS, DEXKOUS, DEXTAUS, DEXSZUS, IHLIDXUS / IHLIDXUSTPSOFTDEVE Indeed postings, PCU483111483111 / PCU4841214841212 freight PPI, ...) | | small |
| `eod_daily/<TK>.parquet` | EODHD daily OHLCV + adjusted close, 2005 → (HYG LQD IEF XRT ITA XLE USO SPY IGV QQQ ZIM MATX XOP); use when `bars/` (2016-12 →) is too short | `engine/experiments/ideas100b/fetch_eoddaily.py` | small |
| `eod5m/<TK>.parquet` | EODHD 5-minute bars, UTC index, 2020 → (40 large Nasdaq names, IBIT 2024-01 →, BTC-USD from BTC-USD.CC) | `engine/experiments/ideas100b/fetch_eod5m.py` | ~150 MB |
| `vol_idx5m/` | EODHD 5-minute VIX and VXN index bars | `engine/experiments/ideas100b/fetch_volidx5m.py` | small |
| `edgar/rule10b51/hits.parquet` | EDGAR full-text search hits for Item 408 Rule 10b5-1 adopt / terminate phrases in 10-Q/10-K, 2023 → (cik, accession, file_date, phrase) | `engine/experiments/ideas100b/fetch_10b51.py` | small |
| `finra/` | weekly OTC / ATS volume, daily short volume | 2018 → | 0.8G |
| `iborrowdesk/` | 45.8M daily rows, 39k tickers; 09:30 snapshot only before 2021-02-01 and 2024-01-12..02-16, 2024-03-29..10-04; ticker = latest symbol | 2015-07-13 → 2026-12-22 | 0.36G |
| `gdelt/` | `day/`, `actors/`, `gkg/` | 2016-09 → 2026-12 | 1.6G |

Missing: 15:50 chains for other names (fetch them, then `publish`), any option data before 2020.

### Sharing the cache between worktrees

Each session works in its own worktree, so each used to refetch the same data (110 worktrees held 140G for 25G of
unique files; the first `dedupe`, 2026-12-23, freed 97G in 13 min). `engine/cache_share.sh` keeps one copy through hard links in a store beside the worktrees
(`.claude-deck/vwt/.rotation-cache`), run from the session container at the worktree root:

```sh
engine/cache_share.sh seed      # first thing in a new worktree: links all cached fetches in, instantly, no disk
engine/cache_share.sh publish   # after fetching new data: makes it available to the next worktree
engine/cache_share.sh dedupe    # occasional cleanup: gathers every worktree's fetches, links identical files
```

Only the write-once dirs above are linked. `engine/data.py` writes tmp + rename, so a refetch replaces the link and
never alters the shared copy. Never write into a cached file in place (`open(..., "w")`, `to_csv` on an existing path)
in those dirs. Deleting the store or a worktree loses nothing another worktree still links.

Second pass, 2026-12-23: parquet files whose table equals the store copy but whose bytes differ (schema metadata only)
were linked too: 19,487 files, 244G -> 232G used on the vwt volume (~12G; other sessions were writing meanwhile).
13,355 files hold different data and were left alone: bars 6,756, chain_1550 3,636, chain5m 816, m15 594, bars5m 520,
earnings 348, chain_eod 270, bars1m 208 (rest < 70). ext4 caps an inode at 65,000 links: 4,723 tiny identical `splits/`
files already sit at that cap from `hardlink`, so they stay separate copies (~2KB each).

## .data (project folder, legacy scripts)

| Path | Content | Written / read by |
|---|---|---|
| `1y/`, `5y/` | daily candles, one JSON per ticker (`{TICKER}.json`); one folder per fetch period (overlapping, not duplicates to merge) | `data_store.py`, `backend/core/management/commands/import_json.py` |
| `intraday/4h`, `8h`, `12h` | intraday bars per ticker | `intraday_data.py`, `backend/fetch_intraday_expand.py` |
| `dividends/`, `fundamentals/` | dividend history, fundamentals snapshot | `_dividend_analysis.py`, `_by_category.py`, `backend/fair_value_scan.py` |
| `news_batches/`, `analyst_ratings.jsonl` | news for LLM classification, analyst rating history | `classify_news.py`, `backend/analyst_*.py` |
| `tradingview/smc`, `squeeze`, `tvfeed/` | TradingView indicator exports | `backend/smc_*.py`, `backend/_pine_fidelity.py` |
| `studies/` | study result JSONs (`studies/<name>.json`), `scenarios/`, `wheel_opra/` (OPRA wheel quotes) | `studies.py`, `backend/*` studies, `backend/wheel_data.py` |
| `served/` | generated HTML pages | `backend/build_served_page.py`, `backend/sortino_*.py` |
| `results/` | old backtest results | - |
| top-level `*.json`, `*.pkl`, `*.csv` | caches and results named in code by exact path (`grep -r ".data/<name>"`) | various root scripts |
| `logs/` | run logs of past studies (`<study>.log`); write new ones here | shell redirects |
| `archive/` | superseded copies (old `splits_cache.json` backups) | - |

## Rules

- Option fills: 15:50 quotes (`chain_1550`), not the 16:15 EOD chains, except where a study says otherwise.
- ThetaData: at most 4 concurrent sessions across all worktrees (count other live fetches first), `THREADS=1` per
  job (parallel streams return corrupt data and false gaps that get cached); wrap long `deck-stack exec` jobs in an
  in-container `timeout`, killing the exec leaves the container running. The key is options Standard only: no flat
  files, no intraday stock bars.
- Before fetching, look for the data: `engine/cache_share.sh seed`, then
  `ls -d ../rotation-*/engine/.cache/<dir>/<TK>` for anything the store lacks (fetched in
  another worktree but not yet published).
- `.data/` is mounted read-only for the `deck-stack exec` user; scripts run through exec write to `engine/.cache`.
- Findings go to `engine/reports/<name>.md` + `engine/RESEARCH_LOG.md`, not to data folders.
