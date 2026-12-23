# Loaders for the List 8 studies' downloaded series (engine/.cache/list8, fetched with curl: Yahoo chart JSON, Cboe CSV,
# DBnomics ISM JSON). FRED timed out from the container on 2026-12-23, so the 10y yield is Yahoo ^TNX (CBOE 10y, %).
import json, pandas as pd
C = 'engine/.cache/list8/'
def yahoo(name):   # close by session date
    r = json.load(open(C + name + '.json'))['chart']['result'][0]
    return pd.Series(r['indicators']['quote'][0]['close'], pd.to_datetime(r['timestamp'], unit='s').normalize(), name=name).dropna()
def vxtlt():
    x = pd.read_csv(C + 'vxtlt.csv'); return pd.Series(x.VXTLT.values, pd.to_datetime(x.DATE), name='vxtlt')
def ism(ds, code='in'):   # monthly index level by reference month
    s = [d for d in json.load(open(C + f'ism_{ds}.json'))['series']['docs'] if d['series_code'] == code][0]
    return pd.Series(s['value'], pd.PeriodIndex(s['period'], freq='M'), name=ds).astype(float)
def tbills():   # Treasury daily bill rates (coupon equivalent, %), columns = tenor in days
    x = pd.concat([pd.read_csv(C + f'tbill_{y}.csv') for y in range(2011, 2026)])
    x = x.set_index(pd.to_datetime(x.Date)).sort_index()
    return x.filter(like='COUPON').rename(columns=lambda c: int(c.split()[0]) * 7)
def gspc():   # S&P 500 index daily open/close (Yahoo ^GSPC)
    r = json.load(open(C + 'gspc.json'))['chart']['result'][0]; q = r['indicators']['quote'][0]
    return pd.DataFrame({'open': q['open'], 'close': q['close']}, pd.to_datetime(r['timestamp'], unit='s').normalize()).dropna()
