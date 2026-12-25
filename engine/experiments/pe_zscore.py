"""Each company's P/E against its own past: z = (log P/E now - mean of its last 60 months) / sd, min 36 months. Does cheap-vs-self
beat expensive-vs-self? S&P 500 members as of each month that still have a Yahoo ticker. TTM GAAP diluted EPS from SEC filings, used
only from the filing date, split-adjusted. Signal at month-end, returns from the next month, dividend-adjusted.
  python -I engine/experiments/pe_zscore.py engine/.cache/pe_z [out.csv]"""
import csv, glob, json, os, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; ME = pd.offsets.MonthEnd(0)
cur = {r['Symbol'].replace('.', '-'): r for r in csv.DictReader(open(f'{P}/constituents.csv', encoding='utf-8'))}
mem = {}
for r in csv.DictReader(open(f'{P}/sp500_intervals.csv', encoding='utf-8')): mem.setdefault(r['ticker'].replace('.', '-'), []).append((pd.Timestamp(r['start_date']), pd.Timestamp(r['end_date'] or '2030-01-01')))


def prices(t):
    r = json.load(open(f'{P}/px/{t}.json')); q = r['indicators']
    ix = pd.to_datetime(r['timestamp'], unit='s', utc=True).tz_convert(r['meta']['exchangeTimezoneName']).tz_localize(None).normalize() + ME
    d = pd.DataFrame({'c': q['quote'][0]['close'], 'a': q['adjclose'][0]['adjclose']}, ix).dropna(); d = d[~d.index.duplicated(keep='last')]
    s = [(pd.Timestamp(v['date'], unit='s').normalize(), v['numerator'] / v['denominator']) for v in r.get('events', {}).get('splits', {}).values()]
    return d, s


def ttm(t, splits):
    fx = json.load(open(f'{P}/eps/{t}.json'))['facts']; best = {}
    if os.path.exists(f'{P}/eps/{t}.prev.json'): fx['EarningsPerShareDiluted'] = json.load(open(f'{P}/eps/{t}.prev.json')) + fx.get('EarningsPerShareDiluted', [])
    for tag in ('EarningsPerShareDiluted', 'EarningsPerShareBasicAndDiluted', 'EarningsPerShareBasic'):
        for f in fx.get(tag, []):
            if 'start' not in f: continue
            k = (f['start'], f['end'])
            if k not in best or (best[k][2] == tag and f['filed'] < best[k][1]): best[k] = (f['val'], f['filed'], tag)
    Q, Y = {}, {}
    for (s, e), (v, fd, _) in best.items():
        s, e, fd = pd.Timestamp(s), pd.Timestamp(e), pd.Timestamp(fd); n = (e - s).days
        for d, k in splits:
            if d > fd: v /= k
        if 75 <= n <= 105: Q[e] = (v, fd)
        elif 345 <= n <= 380: Y[e] = (v, fd)
    for e, (v, fd) in Y.items():
        if e not in Q:
            p = [Q[x] for x in Q if 60 < (e - x).days < 300]
            if len(p) == 3: Q[e] = (v - sum(x[0] for x in p), max([fd] + [x[1] for x in p]))
    o = []
    for e in sorted(set(Q) | set(Y)):
        p = [Q[x] for x in Q if -1 < (e - x).days < 300]; md = 4 * float(np.median([x[0] for x in p])) if len(p) == 4 else np.nan   # 4 x median quarter: ignores a one-off
        if e in Y: o.append((e, *Y[e], md)); continue
        if len(p) == 4: o.append((e, sum(x[0] for x in p), max(x[1] for x in p), md))
    return o


PX, EPS, C, NRM = {}, {}, {}, {}
for f in glob.glob(f'{P}/px/*.json'):
    t = os.path.basename(f)[:-5]
    if not os.path.exists(f'{P}/eps/{t}.json'): continue
    d, sp = prices(t); q = ttm(t, sp)
    if len(q) < 8 or len(d) < 48: continue
    s = pd.Series(np.nan, d.index); u = s.copy()
    for m in d.index:
        k = [x for x in q if x[2] <= m and (m - x[0]).days < 230]
        if k: s[m] = max(k)[1]; u[m] = max(k)[3]
    PX[t], EPS[t], C[t], NRM[t] = d.a, s, d.c, u
A, T, C, N = (pd.DataFrame(x).loc['2009':'2026-12'] for x in (PX, EPS, C, NRM))
A, T, C = A[A.index <= '2026-12-31'], T, C
print('AAPL TTM check', T.AAPL.dropna().iloc[[0, 40, 80, 120, -1]].round(2).to_dict(), '| NVDA', T.NVDA.dropna().iloc[[40, 120, -1]].round(3).to_dict(), '| P/E now', {k: round(float(C[k].iloc[-1] / T[k].iloc[-1]), 1) for k in ('AAPL', 'MSFT', 'NVDA', 'JPM', 'KO', 'XOM')})
M = pd.DataFrame({t: np.logical_or.reduce([(A.index >= a) & (A.index <= b) for a, b in mem.get(t, [])]) if t in mem else np.zeros(len(A), bool) for t in A}, index=A.index)
tot = pd.Series({m: sum(any(a <= m <= b for a, b in v) for v in mem.values()) for m in A.index})
lpe = np.log((C / T).where(T > 0).where(lambda x: x < 1000)); ey = T / C
z_ = lambda x, n=60, mn=36: (x - x.rolling(n, min_periods=mn).mean()) / x.rolling(n, min_periods=mn).std()
lpn = np.log((C / N).where(N > 0).where(lambda x: x < 1000)); ZN = z_(lpn); Z = z_(lpe); R = A.pct_change(fill_method=None); full = A.index[:-1]   # last month (Dec 2026) is partial: excluded from returns
S0 = '2013-01'
print('universe by year: members / with z', {y: (int(tot[f'{y}'].mean()), int((Z.notna() & M).loc[f'{y}'].sum(axis=1).mean())) for y in range(2013, 2027)})


def nw(x, l=6):
    x = x.dropna().values; e = x - x.mean(); v = e @ e / len(x)
    for i in range(1, l + 1): v += 2 * (1 - i / (l + 1)) * (e[i:] @ e[:-i]) / len(x)
    return x.mean() / (v / len(x)) ** .5


def books(sig, hold=1, n=5, mask=None):   # returns monthly return of each quantile book (1 = lowest signal), cohorts held `hold` months, and universe
    s = sig.where(M & A.notna())
    if mask is not None: s = s.where(mask)
    rk = s.rank(axis=1, pct=True); u = s.notna(); o = {}
    for k in list(range(1, n + 1)) + ['all']:
        w = (u if k == 'all' else (rk > (k - 1) / n) & (rk <= k / n)).astype(float); w = w.div(w.sum(axis=1).replace(0, np.nan), axis=0)
        w = sum(w.shift(i) for i in range(1, hold + 1)) / hold; w = w.where(R.notna()); o[k] = ((w * R).sum(axis=1) / w.sum(axis=1))
    return pd.DataFrame(o).loc[S0:].reindex(full).loc[S0:]


def line(lab, x):
    o = []
    for a, b in ((None, None), (None, '2019'), ('2020', None)): y = x[a:b].dropna(); o.append(f'{y.mean() * 1200:+5.1f}%/yr t{nw(y):+4.1f}')
    print(f'{lab:46s}', ' | '.join(o))


mom = A.shift(1) / A.shift(12) - 1; r12 = A / A.shift(12) - 1; g12 = (T / T.shift(12) - 1).where((T > 0) & (T.shift(12) > 0))
sec = pd.Series({t: cur[t]['GICS Sector'] if t in cur else 'left index' for t in A})
print('\n=== quintile excess over the equal-weight universe [all 2013+ | to 2019 | 2020+]; Q1 = cheapest vs own past')
for h in (1, 3, 6, 12):
    b = books(Z, h)
    for k in (1, 2, 3, 4, 5): line(f'hold {h}m Q{k}', b[k] - b['all'])
    line(f'hold {h}m Q1 - Q5', b[1] - b[5])
print('\n=== other definitions, Q1 - Q5, hold 3m')
V = {'z log P/E 5y (main)': Z, 'z log P/E 3y': z_(lpe, 36, 24), 'z log P/E 8y': z_(lpe, 96, 60), 'z earnings yield 5y (losses kept)': -z_(ey), 'z without one-off quarters': ZN, 'average of both z': (Z + ZN) / 2, 'plain P/E level': lpe, 'z within sector': Z.sub(Z.T.groupby(sec).transform('median').T), 'past 12m return alone (low first)': r12, 'momentum 12-1 (low first)': mom}
for k, v in V.items(): b = books(v, 3); line(k, b[1] - b[5])
print('\n=== why it is cheap: Q1 and Q5 split, hold 3m, excess over universe')
q = Z.where(M).rank(axis=1, pct=True)
cases = {'cheap, earnings up 12m': (q <= .2) & (g12 > 0), 'cheap, earnings down 12m': (q <= .2) & (g12 <= 0), 'cheap, price up 12m': (q <= .2) & (r12 > 0), 'cheap, price down 12m': (q <= .2) & (r12 <= 0), 'cheap, earnings up AND price up': (q <= .2) & (g12 > 0) & (r12 > 0),
         'expensive, earnings up': (q > .8) & (g12 > 0), 'expensive, earnings down': (q > .8) & (g12 <= 0), 'cheap on both (z < -1.5)': (Z < -1.5) & (ZN < -1.5), 'expensive on both (z > 1.5)': (Z > 1.5) & (ZN > 1.5), 'z < -2': Z < -2, 'z > +2': Z > 2, 'z < -1.5': Z < -1.5, 'z > +1.5': Z > 1.5}
ua = books(Z, 3)['all']
for k, m in cases.items(): b = books(Z.where(m), 3); line(f'{k} (n {(m & M)[S0:].sum(axis=1).mean():.0f})', b['all'] - ua)
ic = []
for h in (1, 3, 12):
    f = A.shift(-h) / A - 1; f = f.where(M & Z.notna()); f = f[f.index <= A.index[-2 - h]]; c = f.corrwith(Z, axis=1, method='spearman')[S0:]; print(f'rank corr z vs next {h}m return {c.mean():+.3f} t{nw(c, max(6, h)):+.1f}', end='  ')
b = books(Z, 3); d = lambda x: f"{((1 + x).prod() ** (12 / len(x)) - 1) * 100:+.1f}%/yr Sharpe {x.mean() / x.std() * 12 ** .5:.2f} DD {((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100:.0f}%"
print('\n\nlong-only hold 3m: Q1', d(b[1].dropna()), '| Q5', d(b[5].dropna()), '| universe', d(b['all'].dropna())); y = (b[1] - b[5]); print('Q1 - Q5 by year', {int(k): round(float(v) * 100, 1) for k, v in y.groupby(y.index.year).sum().items()})
print('\n=== now', A.index[-1].date(), '(December to date)')
last = pd.DataFrame({'pe': (C / T).iloc[-1], 'avg5y': np.exp(lpe.rolling(60, min_periods=36).mean().iloc[-1]), 'z': Z.iloc[-1], 'pe_n': (C / N).iloc[-1], 'z_n': ZN.iloc[-1], 'eps_g12': g12.iloc[-1] * 100, 'ret12': r12.iloc[-1] * 100, 'sector': sec, 'name': pd.Series({t: cur[t]['Security'] for t in A if t in cur})})
last = last[[t in cur for t in last.index]].dropna(subset=['z']).sort_values('z'); pd.set_option('display.width', 220)
print(len(last), 'names; median z', round(last.z.median(), 2)); both = last[(last.z < -1.5) & (last.z_n < -1.5)]; print(len(both), 'cheap on both'); print(both.round(1).to_string()); hi = last[(last.z > 1.5) & (last.z_n > 1.5)]; print(len(hi), 'expensive on both'); print(hi.round(1).to_string()); print('median z by sector', last.groupby('sector').z.median().round(2).sort_values().to_dict()); print('mega caps', last.loc[[t for t in ('AAPL', 'MSFT', 'NVDA', 'GOOGL', 'AMZN', 'META', 'TSLA', 'AVGO', 'JPM', 'LLY', 'WMT') if t in last.index], ['pe', 'avg5y', 'z', 'z_n']].round(1).T.to_string())
if len(sys.argv) > 2: last.round(3).to_csv(sys.argv[2])
if len(sys.argv) > 2: pd.to_pickle({'Z': Z, 'ZN': ZN, 'M': M, 'T': T, 'N': N, 'sec': sec}, f'{P}/z_panel.pkl')   # used by pe_reversal.py
