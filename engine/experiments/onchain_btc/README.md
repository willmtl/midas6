# On-chain BTC indicators (CryptoQuant dashboard 660c262f9c77df1a3a45412d, tested 2026-12-23)
Free data only (raw files not committed; rerun the fetchers into a work folder):
- fetch_a.py: Coin Metrics community API (price, market cap, MVRV -> NUPL / realized price, exchange supply and flows, miner revenue, hash rate; USDT market cap), Binance spot klines (taker buy volume, 2017+), Binance USD-M funding (2019-09+).
- fetch_b.py: BGeometrics (bitcoin-data.com) holder metrics (SOPR, STH/LTH, CDD, VDD...): free tier 10 requests/hour, history from 2022-12 only.
- test_a.py: every full-history indicator alone and with the BTC 20d trend (AND for states, OR for buy zones), Sharpe in 2014-19 / 2020-23 / 2024+, signals lagged 1 day, 10 bp per switch.
- robust_a.py: NUPL SMA lookback 90-365, yearly returns, price-SMA controls.

## Data sources for the CryptoQuant dashboard work (2026-12-23)
CryptoQuant itself supplied **no backtest data**. Its dashboards (660c262f9c77df1a3a45412d and 669fdb8d0a078b098fffce8c) were only read in the user's logged-in Chrome to list the charts and their definitions; every chart was rebuilt from the free sources below. Scraping the site or its internal API is off limits (terms of service).

| Source | What we took | History | Endpoint | Script / file |
|---|---|---|---|---|
| Coin Metrics community API (free, no key) | BTC PriceUSD, CapMrktCurUSD, CapMVRVCur (-> MVRV, NUPL = 1 - 1/MVRV, realized price/cap), SplyCur, SplyExNtv, FlowInExNtv, FlowOutExNtv (exchange supply, netflow), IssTotUSD (Puell), FeeTotNtv, HashRate (hash ribbon); USDT CapMrktCurUSD | 2010+ (USDT 2014+) | `https://community-api.coinmetrics.io/v4/timeseries/asset-metrics` (frequency 1d) | `fetch_a.py` -> cm_btc.parquet, cm_usdt.parquet |
| Binance spot klines | BTCUSDT daily OHLCV + taker buy volume (taker buy/sell ratio) | 2017-08+ | `https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d` | `fetch_a.py` -> bn_klines.parquet |
| Binance USD-M funding | BTCUSDT funding rate (8h, summed daily) | 2019-09+ | `https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT` | `fetch_a.py` -> bn_funding.parquet |
| Binance public data archive | BTCUSDT futures metrics: open interest, top-trader and all-account long/short ratios (crowd-short filter), taker long/short vol ratio | 2021-12+ | `https://data.binance.vision/data/futures/um/daily/metrics/BTCUSDT/BTCUSDT-metrics-{date}.zip` | `fetch_bnm.py` -> bn_metrics.parquet |
| Bybit v5 public API | BTCUSDT linear open interest (daily) and klines: OI-reset sleeve | 2020+ | `https://api.bybit.com/v5/market/open-interest`, `/v5/market/kline` | `engine/experiments/swing_wheel/btc_liq_oi.py`, `btc_oi_reset_tradable.py` |
| yfinance | BTC-USD daily OHLC (DMI/ADX, Garman-Klass, drawdown, trend) | 2014-09+ | `yf.download('BTC-USD')` | test_c.py and later |
| BGeometrics (bitcoin-data.com, free tier, 10 requests/hour) | SOPR, STH/LTH SOPR, STH MVRV, STH/LTH realized price, CDD, VDD multiple, MVRV, NUPL, supply in profit; pending: LTH MVRV, NVTS, RHODL, binary CDD; 404 (not free): lth-supply, sth-supply | 2022-12-23+ only | `https://bitcoin-data.com/v1/{metric}` | `fetch_b.py` -> bg_*.json |
| CryptoQuant API (user's own key, kept in `~/.config/cryptoquant/key`, never in the repo) | Only checked access: plan gives daily market data (price, OI, funding, liquidations, taker, Coinbase premium), last 30 days, low rate limit; on-chain (MVRV, flows) and dashboards need Professional+. **Not used in any backtest** (30 days is too short). | 30 days | `https://api.cryptoquant.com/v1/...` | none |

Dashboard chart -> rebuilt from: NUPL / MVRV / investor cap / realized price -> Coin Metrics CapMVRVCur; on-chain trader realized price -> 155d price average (and BGeometrics STH realized price 2022-12+); exchange flows / IFP -> Coin Metrics exchange flows; Puell / miner sustainability -> IssTotUSD; hash ribbon -> HashRate; USDT -> Coin Metrics usdt; taker ratio -> Binance klines and archive; futures sentiment / market power / OI oscillator / long-short -> Binance archive + funding; OI reset -> Bybit; SOPR, STH/LTH, CDD/VDD, supply in profit -> BGeometrics; ADX, Garman-Klass, Sharpe, drawdown, volatility -> yfinance OHLC. Raw data files are not committed (third-party); rerun the fetch scripts to rebuild.
