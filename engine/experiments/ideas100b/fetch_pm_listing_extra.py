"""Small free fetches for ideas 12-25 #93 and 12-26 #87 (2026-12-26), both write-once into registered shared dirs:
  binance_listings/klines1h.parquet   Binance spot 1h klines (data-api.binance.vision) for every ticker in a 'Will List' /
                                      'Lists' spot announcement, from 24 h before to 8 days after the announcement (USDT pair,
                                      else BTC pair); delisted pairs return nothing (survivorship noted in the report)
  polymarket_hist/earnings_prices.parquet  12-hour price history (data-api v2, as polymarket_prices.py) of every
                                      'beat quarterly earnings / EPS estimate' market (499 markets, $10k+)
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100b/fetch_pm_listing_extra.py"""
import json, os, re, sys
import pandas as pd
sys.path.insert(0, 'engine/experiments/ideas100/fetch')
from common import get
C = 'engine/.cache/'

f = C + 'polymarket_hist/earnings_prices.parquet'
if not os.path.exists(f):
    m = pd.read_parquet(C + 'polymarket_hist/markets.parquet')
    e = m[m.question.str.contains(r'quarterly earnings|EPS estimate', case=False, regex=True)].copy()
    e['tok'] = e.clob_token_ids.map(lambda s: (json.loads(s) or [None])[0] if s and s != 'null' else None)
    rows = []
    for t in e.tok.dropna().unique():
        try: d = get('https://data-api.polymarket.com/v2/prices-history?interval=max&limit=10000&token_id=' + t, min_gap=0.22)
        except RuntimeError as x: print(x); continue
        rows += [(t, x['timestamp'], x['price']) for x in d.get('data') or []]
    pd.DataFrame(rows, columns=['token', 't', 'p']).to_parquet(f, index=False); print('earnings prices', len(rows), flush=True)

f = C + 'binance_listings/klines1h.parquet'
if not os.path.exists(f):
    b = pd.read_parquet(C + 'binance_listings/listings.parquet')
    b = b[b.title.str.contains(r'Will List|^Binance Lists', regex=True) & ~b.title.str.contains('Futures|Margin|Options|Trading Pair|Perpetual')]
    rows = []
    for _, a in b.iterrows():
        t0 = int(a.releaseDate) - 86400000
        for sym in dict.fromkeys(re.findall(r'\(([A-Z0-9]{2,12})\)', a.title)):
            for q in ('USDT', 'BTC'):
                try: k = get(f'https://data-api.binance.vision/api/v3/klines?symbol={sym}{q}&interval=1h&startTime={t0}&limit=220', min_gap=0.15)
                except RuntimeError: k = []
                if k:
                    rows += [(a.id, sym, q, x[0], float(x[1]), float(x[2]), float(x[3]), float(x[4]), float(x[7])) for x in k]; break
    pd.DataFrame(rows, columns=['ann_id', 'sym', 'quote', 't', 'o', 'h', 'l', 'c', 'qv']).to_parquet(f, index=False)
    print('klines', len(rows), flush=True)
