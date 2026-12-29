"""Rebuild the two BTC position series of the main model from free data: A = SAVED * near, D = nupl_dca (as btc_mix58.py), without the
main-model files. METRICS=<file> swaps the crowd-ratio file. Writes rebuild_pos[_tag].csv. Run from engine/experiments/onchain_btc."""
import contextlib, io, os
import pandas as pd
_rp = pd.read_parquet; ALT = os.environ.get('METRICS')
if ALT: pd.read_parquet = lambda f, *a, **k: _rp(ALT if f == 'bn_metrics.parquet' else f, *a, **k)
src = open('../dca_martingale/dca_btc.py').read()
with contextlib.redirect_stdout(io.StringIO()): exec(src[:src.index("dd = P")])
nupl_dca = pd.Series(0.0, idx); cur = 0.0          # copied from btc_mix58.py
for i, t in enumerate(idx):
    nu = NUPL.iloc[i]
    if nu > .6: cur = 0.0
    elif nu < 0 and t.day_of_week == 0: cur = min(1.0, cur + 1 / 52)
    nupl_dca.iloc[i] = cur
A = SAVED * near; D = nupl_dca; a, d = A['2019-06-01':], D['2019-06-01':]
def segs(s, f):
    c = s[s != s.shift()]; return ' '.join(f"{t.date()},{f(v)}" for t, v in c.items())
print('range', a.index[0].date(), a.index[-1].date(), len(a), 'days; calendar gaps', len(pd.date_range(a.index[0], a.index[-1]).difference(a.index)))
print('A segments', (a != a.shift()).sum(), '\n' + segs(a, lambda v: f'{v:g}'))
print('D segments', (d != d.shift()).sum(), '\n' + segs(d, lambda v: f'{v:.4f}'))
print('D before window', round(D[:'2019-05-31'].iloc[-1], 4))
def rng(n, s):
    s = s.dropna(); g = pd.date_range(s.index[0], s.index[-1]).difference(s.index)
    print(f"{n}: {s.index[0].date()} .. {s.index[-1].date()}, {len(s)} days, missing inside {len(g)}: {[str(x.date()) for x in g]}")
rng('PriceUSD', P); rng('NUPL', NUPL); rng('MVRV', B.CapMVRVCur); rng('USDT cap', U); rng('Binance klines', K.close); rng('funding', F)
rng('Yahoo BTC OHLC', O.dropna(subset=['High', 'Low', 'Close']).Close)
rng('crowd ratio (count_long_short_ratio)', pd.read_parquet('bn_metrics.parquet').count_long_short_ratio)
bad = gls.rolling(90).mean().isna() & (idx >= pd.Timestamp('2022-03-01'))
b = bad[bad].index; print('days from 2022-03-01 with no valid 90d crowd mean (crowd forced False):', len(b), [str(x.date()) for x in b[:3]], '..', [str(x.date()) for x in b[-3:]])
off = b.intersection(ADOPT[ADOPT].index); print('  of these, other conditions ON (A may be wrongly 0):', len(off), [str(x.date()) for x in off])
for t in ('2020-01-02', '2022-06-30', '2024-01-02', str(idx[-1].date())): print('P', t, round(P[t], 2))
pd.DataFrame({'A': A, 'D': D, 'P': P}).to_csv(os.environ.get('OUT', 'rebuild_pos.csv'))
