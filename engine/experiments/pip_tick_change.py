# Penny Interval Program (PIP) changes: does a class moving between penny and nickel ticks change executable option
# spreads enough to flip a near-miss strategy rejected on fill costs? PIP status per ticker per half-year is read from
# the quotes themselves (cached ThetaData EOD NBBO, no new fetch): a class is penny when quotes under $3 use non-nickel
# prices. Effect: median relative spread (ask - bid) / mid of options with mid $0.50-3.00 and 7-45 DTE, the 40 sessions
# before vs after each Jan/Jul boundary, status changers against same-boundary controls whose status did not change.
# Output: engine/reports/pip_tick_change.txt
import glob, os, numpy as np, pandas as pd
ROOT = 'engine/.cache/chain_eod'
NEAR_MISS = ['QQQ', 'SPY', 'IWM', 'GLD', 'TLT', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'META', 'GOOGL', 'TSLA', 'AVGO', 'NFLX']   # underlyings of fill-killed tests (calendar, straddles, weekend theta, condors)
def load(tk):
    fs = [f for f in sorted(glob.glob(f'{ROOT}/{tk}/*.parquet')) if 'dte' not in os.path.basename(f)]
    if not fs: return None
    q = pd.concat([pd.read_parquet(f, columns=['date', 'expiration', 'strike', 'bid', 'ask']) for f in fs])
    q = q[(q.bid > 0) & (q.ask > q.bid)].astype({'date': 'datetime64[ns]', 'expiration': 'datetime64[ns]'})
    q['half'] = q.date.dt.year.astype(str) + np.where(q.date.dt.month <= 6, 'H1', 'H2')
    return q
rows, spreads = [], {}
for tk in sorted(os.listdir(ROOT)):
    q = load(tk)
    if q is None or not len(q): continue
    lo = q[q.ask < 3]
    c = lambda s: (np.round(s * 100).astype(int) % 5 != 0)
    st = (c(lo.bid) | c(lo.ask)).groupby(lo.half).mean()
    n = lo.groupby('half').size()
    for h in st.index:
        if n[h] >= 200: rows.append(dict(t=tk, half=h, frac=st[h], n=n[h]))
    dte = (q.expiration - q.date).dt.days; mid = (q.bid + q.ask) / 2
    k = q[(dte >= 7) & (dte <= 45) & (mid >= .5) & (mid <= 3)]
    spreads[tk] = ((k.ask - k.bid) / ((k.ask + k.bid) / 2)).groupby(k.date).median()
S = pd.DataFrame(rows)
S['status'] = np.select([S.frac > .2, S.frac < .02], ['penny', 'nickel'], 'mixed')
P = S.pivot(index='t', columns='half', values='status')
out = [f'tickers {P.shape[0]}, ticker-halves {len(S)}; status counts {S.status.value_counts().to_dict()}']
ev = []
halves = list(P.columns)
for a, b in zip(halves, halves[1:]):
    bd = pd.Timestamp(b[:4] + ('-01-01' if b.endswith('H1') else '-07-01'))
    for tk in P.index:
        sa, sb = P.at[tk, a], P.at[tk, b]
        if pd.isna(sa) or pd.isna(sb) or 'mixed' in (sa, sb) or tk not in spreads: continue
        s = spreads[tk]; pre, post = s[(s.index < bd)].tail(40), s[s.index >= bd].head(40)
        if len(pre) < 20 or len(post) < 20: continue
        ev.append(dict(t=tk, boundary=b, change=f'{sa}->{sb}', pre=pre.median(), post=post.median()))
E = pd.DataFrame(ev); E['d'] = E.post - E.pre
ctrl = E[E.change.isin(['penny->penny', 'nickel->nickel'])].groupby('boundary').d.median().rename('ctrl')
E = E.join(ctrl, on='boundary'); E['dd'] = E.d - E.ctrl
for ch, g in E.groupby('change'):
    out.append(f'{ch:15s} n {len(g):4d}  spread pre median {g.pre.median():.1%} post {g.post.median():.1%}  '
               f'change vs same-boundary controls median {g.dd.median():+.1%} (IQR {g.dd.quantile(.25):+.1%}..{g.dd.quantile(.75):+.1%})')
chg = E[~E.change.isin(['penny->penny', 'nickel->nickel'])]
out.append('\nstatus changers: ' + ', '.join(f'{r.t} {r.boundary} {r.change} {r.pre:.1%}->{r.post:.1%}' for r in chg.itertuples()))
nm = P.reindex([t for t in NEAR_MISS if t in P.index])
out.append('\nnear-miss underlyings, status by half-year (any change?):')
for tk, r in nm.iterrows():
    v = r.dropna()
    out.append(f'  {tk:6s} {sorted(set(v))} over {len(v)} halves')
missing = [t for t in NEAR_MISS if t not in P.index]
if missing: out.append(f'  not in chain_eod cache: {missing}')
print('\n'.join(out))
open('engine/reports/pip_tick_change.txt', 'w').write('\n'.join(out) + '\n')
