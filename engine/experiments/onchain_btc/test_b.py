# Holder metrics (BGeometrics, 2022-12+ only): 4 years, split 2023-24 / 2025-26. Descriptive: too short to adopt anything alone.
import pandas as pd, numpy as np, json, glob
S = pd.read_parquet('btc_signals.parquet'); r = S.btc_ret; trend = S.trend; nup = S.nupl_sma180
X = {}
for f in glob.glob('bg_*.json'):
    d = json.load(open(f))
    if not isinstance(d, list) or not d: continue
    k = [c for c in d[0] if c not in ('d', 'unixTs')][0]
    X[k] = pd.Series({pd.Timestamp(x['d']): float(x[k]) for x in d if x[k] is not None})
X = pd.DataFrame(X).sort_index(); P = pd.read_parquet('cm_btc.parquet').PriceUSD.reindex(X.index); print('metrics:', ', '.join(X.columns), '|', X.index.min().date(), '..', X.index.max().date())
def latch(on, off):
    s = pd.Series(np.nan, X.index); s[on.fillna(False)] = 1; s[off.fillna(False)] = 0; return s.ffill().fillna(0).astype(bool)
g = X.get
R = {}
if 'sthSopr' in X: R['STH SOPR 7d > 1'] = (g('sthSopr').rolling(7).mean() > 1, 'state'); R['STH SOPR buy < 0.97 until > 1.02'] = (latch(g('sthSopr').rolling(7).mean() < .97, g('sthSopr').rolling(7).mean() > 1.02), 'zone')
if 'sopr' in X: R['SOPR 7d > 1'] = (g('sopr').rolling(7).mean() > 1, 'state')
if 'lthSopr' in X and 'sthSopr' in X: q = g('lthSopr') / g('sthSopr'); R['LTH/STH SOPR ratio < 90d avg'] = (q.rolling(7).mean() < q.rolling(90).mean(), 'state')
if 'sthRealizedPrice' in X: R['Price > STH realized price'] = (P > g('sthRealizedPrice'), 'state')
if 'sthMvrv' in X: R['STH MVRV buy < 0.9 until > 1.1'] = (latch(g('sthMvrv') < .9, g('sthMvrv') > 1.1), 'zone')
if 'lthRealizedPrice' in X: R['Price > LTH realized price'] = (P > g('lthRealizedPrice'), 'state')
if 'cdd' in X: c = g('cdd'); R['CDD 7d < 90d avg (old coins quiet)'] = (c.rolling(7).mean() < c.rolling(90).mean(), 'state')
if 'vddMultiple' in X: R['VDD multiple < 1'] = (g('vddMultiple') < 1, 'state')
for k in ('supplyProfit', 'lthSupply', 'sthSupply', 'lthMvrv', 'nvts', 'rhodlRatio', 'binaryCdd'):
    if k in X: print('also have', k)
if 'lthSupply' in X: R['LTH supply rising 30d (holders accumulate)'] = (g('lthSupply').diff(30) > 0, 'state')
if 'sthSupply' in X: R['STH supply falling 30d'] = (g('sthSupply').diff(30) < 0, 'state')
if 'supplyProfit' in X: sp = g('supplyProfit'); R['Supply in profit > 90d avg'] = (sp > sp.rolling(90).mean(), 'state')
if 'nvts' in X: R['NVT signal < 90d avg'] = (g('nvts') < g('nvts').rolling(90).mean(), 'state')
if 'binaryCdd' in X: R['Binary CDD 30d share < 0.5'] = (g('binaryCdd').rolling(30).mean() < .5, 'state')
PER = {'2023-24': ('2023', '2024'), '2025-26': ('2025', '2026')}
def run(sig):
    pos = sig.reindex(r.index).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
def line(n, sig):
    x = run(sig); return f"{n:46s} " + '  '.join(f"{k} {sh(x[a:b]):5.2f}" for k, (a, b) in PER.items())
print(line('BTC buy-hold', pd.Series(True, r.index))); print(line('20d trend (current)', trend)); print(line('trend AND NUPL>SMA180 (new)', trend & nup))
for n, (s, kind) in R.items():
    s = s.reindex(r.index).fillna(False).astype(bool)
    print(line(n + ' alone', s)); print(line('   + trend ' + ('AND' if kind == 'state' else 'OR'), (trend & s) if kind == 'state' else (trend | s)))
    print(line('   + trend AND NUPL (on top of new rule)', trend & nup & s) if kind == 'state' else line('   + new rule OR', (trend & nup) | s))
