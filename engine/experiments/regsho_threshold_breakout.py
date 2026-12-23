# Reg SHO threshold list as a squeeze signal. Nasdaq's daily threshold file (nasdaqtrader.com, published after the close)
# marks Nasdaq stocks with persistent fails to deliver. Treated: a 20-session closing-high breakout within 5 sessions before
# (or on) the day the stock joins the list (not on it the 10 sessions before); entry at the next open after both happened.
# Control: Nasdaq breakouts with no list membership in the 10 sessions up to the breakout, entry at the next open.
# Matched on days to cover from FINRA consolidated short interest (latest settlement >= 12 days before the breakout,
# so it was published) and calendar month. Price >= $2, 20-day dollar volume >= $1M; windows with a one-day close ratio
# outside [0.4, 2.5] dropped (splits in the grouped files). Returns open -> close after h sessions.
# Output: engine/reports/regsho_threshold_breakout.txt
import json, sys, urllib.request, numpy as np, pandas as pd
import engine.data as D
from pathlib import Path
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet') if '2019-09-01' <= p.stem <= '2026-11-30')
def thr(d):
    def build():
        try: txt = D._get(f'https://www.nasdaqtrader.com/dynamic/symdir/regsho/nasdaqth{d.replace("-", "")}.txt').decode()
        except Exception: return pd.DataFrame({'t': pd.Series(dtype=str)})
        rows = [l.split('|') for l in txt.splitlines()[1:] if l.count('|') >= 3]
        return pd.DataFrame({'t': [r[0] for r in rows if r[3] == 'Y']})
    return D._cached(f'regsho/{d}', build)
def si_month(ym):
    def build():
        out, off = [], 0
        a = pd.Period(ym).start_time.strftime('%Y-%m-%d'); b = pd.Period(ym).end_time.strftime('%Y-%m-%d')
        while True:
            body = {'limit': 5000, 'offset': off, 'fields': ['symbolCode', 'daysToCoverQuantity', 'settlementDate'],
                    'domainFilters': [{'fieldName': 'marketClassCode', 'values': ['NNM', 'SC', 'NGS', 'NCM']}],
                    'dateRangeFilters': [{'fieldName': 'settlementDate', 'startDate': a, 'endDate': b}]}
            rq = urllib.request.Request('https://api.finra.org/data/group/otcMarket/name/consolidatedShortInterest',
                                        json.dumps(body).encode(), {'Content-Type': 'application/json', 'Accept': 'application/json'})
            x = json.loads(urllib.request.urlopen(rq, timeout=120).read() or b'[]'); out += x
            if len(x) < 5000: break
            off += 5000
        return pd.DataFrame(out, columns=['symbolCode', 'daysToCoverQuantity', 'settlementDate'])
    return D._cached(f'finra_si/{ym}', build)
on = pd.DataFrame({d: pd.Series(True, index=thr(d).t.unique()) for d in G}).T.fillna(False).astype(bool)
on.index = pd.to_datetime(on.index)
print('threshold days with a file', (on.sum(1) > 0).sum(), 'of', len(on), 'symbols ever', on.shape[1], flush=True)
SI = pd.concat([si_month(str(p)) for p in pd.period_range('2019-09', '2026-11', freq='M')])
SI['settlementDate'] = pd.to_datetime(SI.settlementDate); nas = set(SI.symbolCode)
px = {k: [] for k in ('open', 'close', 'volume')}
for d in G:
    g = pd.read_parquet(f'engine/.cache/grouped/{d}.parquet'); g = g[g.ticker.isin(nas)].set_index('ticker')
    for k in px: px[k].append(g[k].rename(pd.Timestamp(d)))
O, C, V = (pd.DataFrame(px[k]) for k in ('open', 'close', 'volume'))
on = on.reindex(index=C.index, columns=C.columns, fill_value=False)
bo = (C >= C.shift(1).rolling(20, 20).max()) & (C >= 2) & ((C * V).rolling(20).mean() >= 1e6)
was = on.shift(1).rolling(10, 1).max().fillna(0).astype(bool)
join = on & ~was                                            # first day on the list after 10 sessions off it
bo_recent = bo.rolling(6, 1).max().fillna(0).astype(bool)   # a breakout within the last 6 sessions (5 before + today)
treat = join & bo_recent
ctrl = bo & ~on.rolling(10, 1).max().fillna(0).astype(bool)
dtc = SI.pivot_table(index='settlementDate', columns='symbolCode', values='daysToCoverQuantity', aggfunc='last').sort_index()
R = np.log(C / C.shift(1)); bad = (C / C.shift(1)).pipe(lambda x: (x < .4) | (x > 2.5))
rows, n = [], len(C)
for kind, M in (('treated', treat), ('control', ctrl)):
    ii, jj = np.nonzero(M.values)
    for i, j in zip(ii, jj):
        if i + 21 >= n: continue
        t, d = C.columns[j], C.index[i]
        if bad.iloc[i + 1:i + 22, j].any() or not np.isfinite(O.iat[i + 1, j]): continue
        s = dtc[t].loc[:d - pd.Timedelta(days=12)].dropna() if t in dtc else pd.Series(dtype=float)
        rows.append(dict(kind=kind, t=t, d=d, dtc=s.iloc[-1] if len(s) else np.nan, px=C.iat[i, j],
                         **{f'r{h}': C.iat[i + h, j] / O.iat[i + 1, j] - 1 for h in (1, 5, 10, 20)}))
E = pd.DataFrame(rows).dropna(subset=['dtc', 'r20'])
E['b'] = pd.cut(E.dtc, [-1, 1, 3, 7, 1e9], labels=['<=1', '1-3', '3-7', '>7']); E['m'] = E.d.dt.to_period('M')
E['oos'] = E.d >= '2024-01-01'
cm = E[E.kind == 'control'].groupby(['b', 'm'], observed=True)[['r1', 'r5', 'r10', 'r20']].median()
T = E[E.kind == 'treated'].join(cm, on=['b', 'm'], rsuffix='_c').dropna(subset=['r20_c'])
E.to_csv('engine/reports/regsho_threshold_breakout_rows.csv', index=False)
out = [f'treated events {(E.kind == "treated").sum()} (matched {len(T)}, {T.t.nunique()} names), controls {(E.kind == "control").sum()}',
       'excess = treated return - median control return (same days-to-cover bucket, same month); open after signal -> close h sessions later']
for h in (1, 5, 10, 20):
    x = (T[f'r{h}'] - T[f'r{h}_c']) * 100; top = x.abs().nlargest(max(1, len(x) // 20)).index
    out.append(f'h {h:2d}: excess mean {x.mean():+6.2f} median {x.median():+6.2f} win {(x > 0).mean():.0%} t {x.mean() / x.std() * len(x) ** .5:+5.2f} | '
               f'IS n{(~T.oos).sum()} median {x[~T.oos].median():+6.2f} OOS n{T.oos.sum()} median {x[T.oos].median():+6.2f} | '
               f'ex top5% |x| mean {x.drop(top).mean():+6.2f} | treated median {T[f"r{h}"].median() * 100:+6.2f} control-match median {T[f"r{h}_c"].median() * 100:+6.2f}')
for b, g in T.groupby('b', observed=True):
    x = (g.r20 - g.r20_c) * 100; out.append(f'  dtc {b:>4s} n {len(g):4d} 20d excess median {x.median():+6.2f} mean {x.mean():+6.2f}')
print('\n'.join(out)); open('engine/reports/regsho_threshold_breakout.txt', 'w').write('\n'.join(out) + '\n')
