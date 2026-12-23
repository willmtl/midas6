# On-chain BTC indicators (CryptoQuant dashboard 660c262f9c77df1a3a45412d, tested 2026-12-23)
Free data only (raw files not committed; rerun the fetchers into a work folder):
- fetch_a.py: Coin Metrics community API (price, market cap, MVRV -> NUPL / realized price, exchange supply and flows, miner revenue, hash rate; USDT market cap), Binance spot klines (taker buy volume, 2017+), Binance USD-M funding (2019-09+).
- fetch_b.py: BGeometrics (bitcoin-data.com) holder metrics (SOPR, STH/LTH, CDD, VDD...): free tier 10 requests/hour, history from 2022-12 only.
- test_a.py: every full-history indicator alone and with the BTC 20d trend (AND for states, OR for buy zones), Sharpe in 2014-19 / 2020-23 / 2024+, signals lagged 1 day, 10 bp per switch.
- robust_a.py: NUPL SMA lookback 90-365, yearly returns, price-SMA controls.
