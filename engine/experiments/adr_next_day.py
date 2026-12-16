"""Does yesterday's daily range (ADR = (high-low)/prev close) predict the next day?
Signal on day t: range_t / mean range of the 20 days before (expansion ratio), split by day t direction.
Targets on day t+1: close-to-close return (direction), |return|, range (vol clustering).
A. index/sector ETFs time series: quintiles of the ratio, era splits 1993-08 / 09-19 / 20+.
B. stocks: daily cross-section, next-day return minus that day's universe mean (market removed).
C. standalone books on ETFs: long next day only after a wide-range down day / narrow-range day, vs buy & hold.
Run: deck-stack exec backend -- python -u engine/experiments/adr_next_day.py"""
import os, sys, django
sys.path[:0] = ['backend', '.']; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rotation.settings'); django.setup()
import numpy as np, pandas as pd
rc = lambda a, b: a.rank().corr(b.rank())  # Spearman without scipy
from core.models import Candle

ETFS = ['SPY', 'QQQ', 'IWM', 'DIA', 'XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLU', 'XLB']
ERAS = [('1993', '2008'), ('2009', '2019'), ('2020', '2026')]


def ohlc(tickers):
    qs = Candle.objects.filter(ticker__in=list(tickers), interval='1d').values_list('ticker', 'date', 'high', 'low', 'close', 'volume')
    df = pd.DataFrame.from_records(list(qs), columns=['t', 'date', 'h', 'l', 'c', 'v'])
    df['date'] = pd.to_datetime(df['date'])
    return {t: g.sort_values('date').set_index('date') for t, g in df.groupby('t')}


def feats(g):
    g = g[(g.h >= g.l) & (g.c > 0)].copy()
    pc = g.c.shift()
    g['rng'] = (g.h - g.l) / pc
    g['ratio'] = g.rng / g.rng.shift().rolling(20).mean()
    g['ret'] = g.c / pc - 1
    g['n_ret'], g['n_rng'] = g.ret.shift(-1), g.rng.shift(-1)
    g['n_rr'] = g.n_rng / g.rng.shift().rolling(20).mean()  # next range vs same baseline
    return g.dropna(subset=['ratio', 'n_ret']).query('rng > 0 and rng < 0.5')


def t(x):
    x = np.asarray(x, float); return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 else np.nan


def quint_table(d, col='n_ret'):
    d = d.assign(q=pd.qcut(d.ratio, 5, labels=False) + 1, up=np.where(d.ret > 0, 'up', 'dn'))
    rows = []
    for (q, up), x in d.groupby(['q', 'up']):
        rows.append(dict(q=q, day=up, n=len(x), next_bps=x[col].mean() * 1e4, t=t(x[col]), hit=(x[col] > 0).mean(),
                         next_rr=x.n_rr.median()))
    return pd.DataFrame(rows).round(2)


def sharpe(r): return r.mean() / r.std() * np.sqrt(252) if r.std() > 0 else np.nan


def cagr(r): return (1 + r).prod() ** (252 / len(r)) - 1


# ---- A + C: ETFs
E = {k: feats(v) for k, v in ohlc(ETFS).items()}
print('=== A. ETFs pooled: next-day return by ratio quintile x day direction ===')
pool = pd.concat(E.values()).sort_index()
print(quint_table(pool).to_string(index=False))
print('rank corr ratio vs next |ret| %.3f, vs next range %.3f, vs next ret %.3f' % (
    rc(pool.ratio, pool.n_ret.abs()), rc(pool.ratio, pool.n_rng), rc(pool.ratio, pool.n_ret)))
for a, b in ERAS:
    x = pool.loc[a:b]
    if len(x) < 500: continue
    tb = quint_table(x)
    print(f'{a}-{b}: wide(q5) down next {tb.query("q==5 and day==\'dn\'").next_bps.iat[0]:+.1f}bps t {tb.query("q==5 and day==\'dn\'").t.iat[0]:+.2f} | '
          f'wide up {tb.query("q==5 and day==\'up\'").next_bps.iat[0]:+.1f} | narrow(q1) dn {tb.query("q==1 and day==\'dn\'").next_bps.iat[0]:+.1f} '
          f'up {tb.query("q==1 and day==\'up\'").next_bps.iat[0]:+.1f} | rank corr next ret {rc(x.ratio, x.n_ret):+.3f}')

print('\n=== C. standalone books (long next day only on signal, else cash; no fees) ===')
for tk in ['SPY', 'QQQ', 'IWM']:
    g = E[tk]
    q = g.ratio.rolling(252, min_periods=126).rank(pct=True).shift(0)  # point-in-time percentile of today's ratio
    sigs = {'B&H': pd.Series(True, g.index), 'wide down (top20%)': (q > .8) & (g.ret < 0), 'wide up': (q > .8) & (g.ret > 0),
            'narrow (bot20%)': q < .2, 'not wide': q <= .8}
    for name, s in sigs.items():
        r = g.n_ret.where(s, 0.0)
        line = f'{tk} {name:20s} in {s.mean():5.1%} CAGR {cagr(r):+6.1%} Shp {sharpe(r):5.2f}'
        for a, b in ERAS:
            if len(r.loc[a:b]) > 250: line += f' | {a[:4]}-{b[2:]} Shp {sharpe(r.loc[a:b]):5.2f}'
        print(line)

# ---- B: stocks cross-section
print('\n=== B. stocks: next-day excess return (vs universe mean) by ratio quintile x direction ===')
recent = (Candle.objects.filter(interval='1d', date__gte='2025-06-01').values_list('ticker', 'close', 'volume'))
dv = pd.DataFrame.from_records(list(recent), columns=['t', 'c', 'v']).assign(dv=lambda x: x.c * x.v).groupby('t').dv.median()
names = [x for x in dv.sort_values(ascending=False).index if x.isalpha() and x not in ETFS][:400]
S = pd.concat([feats(g).assign(tk=k) for k, g in ohlc(names).items() if len(g) > 500])
S = S[S.c > 5]
S['n_ex'] = S.n_ret - S.groupby(level=0).n_ret.transform('mean')
print(f'{S.tk.nunique()} stocks, {len(S):,} rows, {S.index.min().date()}..{S.index.max().date()}')
print(quint_table(S, 'n_ex').to_string(index=False))
ic = S.groupby(level=0).apply(lambda x: rc(x.ratio, x.n_ex) if len(x) > 30 else np.nan).dropna()
ics = S.assign(sr=S.ratio * np.sign(S.ret)).groupby(level=0).apply(lambda x: rc(x.sr, x.n_ex) if len(x) > 30 else np.nan).dropna()
print(f'daily IC ratio->next excess {ic.mean():+.4f} t {t(ic):+.2f}; signed ratio (x day sign) {ics.mean():+.4f} t {t(ics):+.2f}')
for a, b in ERAS:
    if len(ics.loc[a:b]) > 250: print(f'  {a}-{b}: IC {ic.loc[a:b].mean():+.4f} t {t(ic.loc[a:b]):+.2f} | signed {ics.loc[a:b].mean():+.4f} t {t(ics.loc[a:b]):+.2f}')
