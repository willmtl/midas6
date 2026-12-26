"""Data for ideas 68-100 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26. Each block is skipped if already cached.
  FRED feed-cost PPIs (idea 80), BLS average prices APU* (idea 81), DGS10 (91)      -> engine/.cache/fred/   (data.fred)
  Wikimedia daily user pageviews: Avian influenza, Bitcoin, Stock market crash      -> engine/.cache/wiki/views/
  Cboe SKEW history (idea 97)                                                       -> engine/.cache/cboe_skew/
  TreasuryDirect auction results, 10- and 30-year (idea 91)                          -> engine/.cache/treasury/auctions_10_30.parquet
  Polygon daily bars for the producer names (81, 74) and dividends (69)             -> bars/, dividends/
  Polygon 1-minute bars SPY, IWM 2020-01..2026-11 (idea 72, vwap_fade.bars1)       -> engine/.cache/bars1m_m/
  ThetaData IBIT open interest 2024-2026, 1 thread (idea 98)                        -> engine/.cache/open_interest/IBIT/
  THREADS=1 deck-stack exec backend -- timeout 5400 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100c/fetch_68_100.py"""
import os, sys, json, time, urllib.request, pathlib
import pandas as pd
from engine import data
os.environ['THREADS'] = '1'
C = pathlib.Path('engine/.cache')
what = sys.argv[1:] or ['fred', 'wiki', 'skew', 'auct', 'bars', 'oi', 'm1']
UA = {'User-Agent': 'rotation research william2@webisoft.com'}


def get(u, h=UA):
    for k in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60).read()
        except Exception as e:
            print('  retry', u[:90], e); time.sleep(3 + 5 * k)
    raise RuntimeError(u)


if 'fred' in what:
    for s in ['WPU012202', 'WPU029', 'WPU0291', 'WPU02910101', 'WPU02910104', 'PCU311119311119', 'WPU06410132', 'WPU0641', 'DGS10',
              'APU0000706111', 'APU0000FF1101', 'APU0000704111', 'APU0000703112', 'APU0000717311', 'APU0000711211',
              'APU0000702111', 'APU0000718311', 'APU0000710212', 'APU0000712112', 'APU0000FJ1101', 'APU0000FC1101', 'APU0000711311',
              'APU0000714233', 'APU0000715211']:
        try:
            d = data.fred(s); print(f'fred {s}: {len(d)} rows {d.index.min()} .. {d.index.max()}')
        except Exception as e:
            print(f'fred {s}: FAILED {e}')

if 'fred2' in what:   # same list via fredgraph.csv with the research UA (data.fred's UA timed out on 2026-12-26), raw csv as P.fred reads
    import re as _re
    src = open(__file__).read(); blk = src[src.index("if 'fred' in what:"):src.index("if 'fred2' in what:")]
    for s in _re.findall(r"'([A-Z0-9]{4,})'", blk):
        f = C / f'fred/{s}.csv'
        if f.exists():
            continue
        try:
            b = get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}'); f.write_bytes(b); n_ = len(b.splitlines()) - 1; print(f"fred2 {s}: {n_} rows")
        except Exception as e:
            print(f'fred2 {s}: FAILED {e}')
        time.sleep(.5)

if 'wiki' in what:
    (C / 'wiki/views').mkdir(parents=True, exist_ok=True)
    for a in ['Avian_influenza', 'Bitcoin', 'Stock_market_crash', 'Influenza_A_virus_subtype_H5N1']:
        f = C / f'wiki/views/{a}.parquet'
        if f.exists():
            continue
        u = (f'https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{a}/daily/'
             f'20150701/20261225')
        j = json.loads(get(u)); time.sleep(1)
        df = pd.DataFrame([(pd.Timestamp(x['timestamp'][:8]), x['views']) for x in j['items']], columns=['date', 'views'])
        df.to_parquet(f); print(f'wiki {a}: {len(df)} days {df.date.min():%Y-%m-%d} .. {df.date.max():%Y-%m-%d}')

if 'skew' in what:
    (C / 'cboe_skew').mkdir(exist_ok=True)
    f = C / 'cboe_skew/SKEW_History.csv'
    if not f.exists():
        f.write_bytes(get('https://cdn.cboe.com/api/global/us_indices/daily_prices/SKEW_History.csv'))
    print('skew', pd.read_csv(f).tail(2).to_string())

if 'auct' in what:
    f = C / 'treasury/auctions_10_30.parquet'
    if not f.exists():
        R = []
        for t in ('Note', 'Bond'):
            j = json.loads(get(f'https://www.treasurydirect.gov/TA_WS/securities/search?type={t}&format=json&startDate=2015-01-01&endDate=2026-12-26'))
            R += j; time.sleep(1)
        df = pd.DataFrame(R)
        keep = [c for c in ['cusip', 'auctionDate', 'securityType', 'securityTerm', 'originalSecurityTerm', 'highYield', 'averageMedianYield',
                            'lowYield', 'bidToCoverRatio', 'reopening', 'offeringAmount', 'primaryDealerAccepted', 'indirectBidderAccepted',
                            'directBidderAccepted', 'type'] if c in df.columns]
        print('auction fields:', list(df.columns)[:80]); df.astype(str).to_parquet(f)          # every field (auctionDate etc.)
    df = pd.read_parquet(f); print('auctions', len(df), df.securityTerm.value_counts().head(8).to_dict())

if 'bars' in what:
    for t in ['CALM', 'VITL', 'PPC', 'SAFM', 'HRL', 'TSN', 'SJM', 'FDP', 'DOLE', 'FLO', 'PEP', 'CAG', 'GIS', 'ITB', 'IBIT', 'MSTR', 'COIN']:
        try:
            b = data.bars(t); print(f'bars {t}: {len(b)} {b.index.min()} .. {b.index.max()}')
        except Exception as e:
            print(f'bars {t}: FAILED {e}')
    for t in ['CALM', 'VITL']:
        try:
            d = data.dividends(t); print(f'dividends {t}: {len(d)}'); print(d.head(12).to_string())
        except Exception as e:
            print(f'dividends {t}: FAILED {e}')

if 'oi' in what:
    for y in (2024, 2025, 2026):
        try:
            d = data.open_interest('IBIT', y); print(f'OI IBIT {y}: {len(d)} rows')
        except Exception as e:
            print(f'OI IBIT {y}: FAILED {e}')

if 'm1' in what:
    from engine.experiments.vwap_fade import bars1
    for t in ['SPY', 'IWM']:
        b = bars1(t); print(f'1m {t}: {len(b)} bars, {b.index.min()} .. {b.index.max()}')
