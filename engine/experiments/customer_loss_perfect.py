# Perfecting the confirmed-customer-loss short (engine/reports/customer_loss.md, List 12 #37). Same EDGAR 8-K events
# (company_events.py 'customer_loss' queries, cached), one per ticker per 180 days, close >= $3, 20d median $ volume >= $5M.
# Per event: which query matched, event-day and 2-day reaction, prior 21d, $ volume; short entry at the open 1 or 5
# sessions after the event day, held 21/42/63/126 sessions, raw or hedged with SPY. Short P&L net of 10 bp a side and the
# IBorrowDesk fee at entry (engine.data.borrow(); 0.5%/yr when the name is missing). Filters and holds picked on IS
# (filed < 2024) only by the ex-top-10% mean of the short P&L; OOS 2024+ untouched. Then the picked rule as a daily
# short book (2% of equity per event, overlapping) on the live stack ("A+3D take 4x, wait") at 1x / 2x book weight.
# Options: counts events whose ticker is in the 210-name chain_eod store (no fetch).
# Usage: python -m engine.experiments.customer_loss_perfect   Output: engine/reports/customer_loss_perfect.txt
import itertools, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.list12.company_events import filings
from engine.experiments.list9.ev import bars, spy, dedupe
QS = {'largest notified': '"largest customer" "notified"', 'loss of largest': '"loss of" "largest customer"',
      'significant terminate': '"significant customer" "terminate"', 'major notified us': '"major customer" "notified us"'}
F = pd.concat([filings([q]).assign(q=k) for k, q in QS.items()])
tag = F.groupby(['ticker', 'filed']).q.agg(lambda s: ','.join(sorted(set(s))))
E = dedupe(F.drop_duplicates(['ticker', 'filed']).sort_values('filed'), 180)
B = D.borrow()
fee_col = next(c for c in B.columns if 'fee' in c.lower() and 'low' not in c.lower() and 'high' not in c.lower())
B = B[B.ticker.isin(set(E.ticker))][['ticker', 'date', fee_col]].dropna()
B['date'] = pd.to_datetime(B.date).dt.tz_localize(None).dt.normalize()
S = spy(); S.index = pd.to_datetime(S.index).tz_localize(None).normalize()
H = (21, 42, 63, 126)
rows, paths = [], {}
for tk, g in E.groupby('ticker'):
    b = bars(tk)
    if b is None: continue
    b = b.copy(); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
    c, o = b.close, b.open; r = c.pct_change(); dv = (c * b.volume).rolling(20).median()
    bf = B[B.ticker == tk].set_index('date')[fee_col].sort_index()
    for d in g.filed:
        i = b.index.searchsorted(d)
        if i < 23 or i + 6 >= len(b) or c.iloc[i - 1] < 3 or dv.iloc[i - 1] < 5e6: continue
        f = bf[:b.index[i]]
        row = dict(t=tk, d=b.index[i], q=tag.get((tk, d), ''), day=r.iloc[i], two=c.iloc[i + 1] / c.iloc[i - 1] - 1,
                   pre=c.iloc[i - 1] / c.iloc[i - 22] - 1, dv=dv.iloc[i - 1], px=c.iloc[i - 1],
                   fee=float(f.iloc[-1]) if len(f) and (b.index[i] - f.index[-1]).days < 30 else .5)
        for lag in (1, 5):
            a = i + lag
            for h in H:
                z = a + h - 1
                if z >= len(b): continue
                raw = c.iloc[z] / o.iloc[a] - 1
                sa, sz = S.index.searchsorted(b.index[a]), S.index.searchsorted(b.index[z])
                spx = S.close.iloc[sz] / S.open.iloc[sa] - 1 if sz < len(S) else np.nan
                cost = 20e-4 + row['fee'] / 100 * h / 252
                row[f's{lag}_{h}'] = -raw - cost
                row[f'h{lag}_{h}'] = -(raw - spx) - cost - 2e-4
        rows.append(row)
        # daily short path for the book: entry open a = i+1, then close-to-close; hold up to 126
        a = i + 1; z = min(a + 125, len(b) - 1)
        p = pd.concat([pd.Series([c.iloc[a] / o.iloc[a] - 1], [b.index[a]]), r.iloc[a + 1:z + 1]])
        paths[(tk, b.index[i])] = (p, row['fee'])
R = pd.DataFrame(rows)
IS, OOS = R.d < '2024', R.d >= '2024'
def tl(v):
    v = v.dropna()
    if len(v) < 5: return f'n {len(v)}'
    top = v.nlargest(max(1, len(v) // 10))
    return (f'n {len(v):3d} med {v.median():+.2%} mean {v.mean():+.2%} ex-top10% {v.drop(top.index).mean():+.2%} '
            f'ex-top5 {v.drop(v.nlargest(5).index).mean():+.2%} win {(v > 0).mean():.0%} p10 {v.quantile(.1):+.1%}')
out = [f'Customer-loss short: {len(R)} events ({R.t.nunique()} tickers), IS {IS.sum()} OOS {OOS.sum()}; '
       f'borrow fee at entry median {R.fee.median():.2f}%/yr, > 10%/yr {(R.fee > 10).mean():.0%}',
       'Short P&L per event (positive = the short made money), net of costs:']
for k in (f's1_{h}' for h in H):
    out.append(f'  {k:6s} IS {tl(R[IS][k])} || OOS {tl(R[OOS][k])}')
for k in (f'h1_{h}' for h in H):
    out.append(f'  {k:6s} IS {tl(R[IS][k])} || OOS {tl(R[OOS][k])}')
FILT = {'all': lambda x: x.day == x.day, 'day < 0': lambda x: x.day < 0, 'day >= 0': lambda x: x.day >= 0,
        '2-day < -3%': lambda x: x.two < -.03, '2-day > -3%': lambda x: x.two >= -.03,
        'pre21 < 0': lambda x: x.pre < 0, 'pre21 >= 0': lambda x: x.pre >= 0,
        '$vol >= 20M': lambda x: x.dv >= 2e7, '$vol < 20M': lambda x: x.dv < 2e7, 'fee < 3%': lambda x: x.fee < 3}
for k in QS: FILT[f'q {k}'] = (lambda k: lambda x: x.q.str.contains(k))(k)
out.append('One filter at a time, short 63d hedged (h1_63), IS | OOS:')
for n, f in FILT.items():
    m = f(R); out.append(f'  {n:24s} IS {tl(R[IS & m].h1_63)} || OOS {tl(R[OOS & m].h1_63)}')
grid = []
for (n, f), lag, h, hd in itertools.product(FILT.items(), (1, 5), H, 'sh'):
    m = f(R); v = R[IS & m][f'{hd}{lag}_{h}'].dropna()
    if len(v) < 30: continue
    top = v.nlargest(max(1, len(v) // 10))
    grid.append(dict(f=n, lag=lag, h=h, hd=hd, n=len(v), is_ex=v.drop(top.index).mean(), is_med=v.median(),
                     oos_ex=(lambda w: w.drop(w.nlargest(max(1, len(w) // 10)).index).mean() if len(w) >= 5 else np.nan)(R[OOS & m][f'{hd}{lag}_{h}'].dropna()),
                     oos_med=R[OOS & m][f'{hd}{lag}_{h}'].median(), oos_n=R[OOS & m][f'{hd}{lag}_{h}'].notna().sum()))
G = pd.DataFrame(grid)
out.append(f'Grid: {len(G)} cells with IS n >= 30 (one filter x entry lag 1/5 x hold x raw/hedged). OOS ex-top10% > 0 in '
           f'{(G.oos_ex > 0).mean():.0%} of cells, in {(G.nlargest(15, "is_ex").oos_ex > 0).mean():.0%} of the IS top 15. IS top 15:')
for _, g in G.nlargest(15, 'is_ex').iterrows():
    out.append(f"  {g.f:24s} lag {g.lag} h {g.h:3d} {'hedged' if g.hd == 'h' else 'raw   '} IS n {g.n:3d} ex-top10% {g.is_ex:+.2%} "
               f"med {g.is_med:+.2%} | OOS n {g.oos_n:3d} ex-top10% {g.oos_ex:+.2%} med {g.oos_med:+.2%}")
for dim in ('lag', 'h', 'hd'):
    out.append(f'  median by {dim}: ' + '  '.join(f'{k}: IS {a:+.2%} OOS {b:+.2%}' for k, (a, b) in G.groupby(dim)[['is_ex', 'oos_ex']].median().iterrows()))
# daily short book for a few rules
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
sret = S.close.pct_change()
def daily_book(mask, h, hedged, w=.02):
    bk = pd.Series(0.0, stack.index.union(S.index)); n = pd.Series(0, bk.index)
    for (tk, d), (p, fee) in paths.items():
        if not mask.get((tk, d), False): continue
        p = p.iloc[:h]
        x = -p + (sret.reindex(p.index).fillna(0) if hedged else 0) - fee / 100 / 252
        x.iloc[0] -= 10e-4; x.iloc[-1] -= 10e-4
        bk = bk.add(w * x.reindex(bk.index).fillna(0), fill_value=0); n = n.add((x.reindex(bk.index).notna()).astype(int), fill_value=0)
    return bk, n
def st(x):
    eq = (1 + x).cumprod(); return f'{(eq.iloc[-1] ** (252 / len(x)) - 1) * 100:+.1f} / {x.mean() / x.std() * 252 ** .5:.2f} / {(eq / eq.cummax() - 1).min() * 100:+.1f}'
key = R.set_index(['t', 'd'])
rules = {'all events, 63d hedged': (pd.Series(True, key.index), 63, True),
         'all events, 63d raw': (pd.Series(True, key.index), 63, False)}
for _, g in G.nlargest(3, 'is_ex').iterrows():
    rules[f'IS pick: {g.f}, {g.h}d {"hedged" if g.hd == "h" else "raw"} (lag 1 book)'] = (FILT[g.f](key.reset_index()).set_axis(key.index), int(g.h), g.hd == 'h')
for name, (mask, h, hd) in rules.items():
    bk, n = daily_book(mask.to_dict(), h, hd)
    b2 = bk.reindex(stack.index).fillna(0)
    out.append(f'== book {name}: 2%/event, max open {int(n.max())}, mean open {n[n > 0].mean():.1f}')
    out.append(f'   book alone 2017+: all {st(bk["2017":])}  IS {st(bk["2020":"2023"])}  OOS {st(bk["2024":])}')
    for w in (0, 1, 2):
        m = stack + w * b2
        out.append(f'   stack + {w}x book: all {st(m)}  IS {st(m[:"2023"])}  OOS {st(m["2024":])}')
# options coverage
ce = D.ROOT / 'chain_eod'
names = {p.name for p in ce.iterdir()} if ce.exists() else set()
cov = R[R.t.isin(names)]
out.append(f'Options: {len(cov)} of {len(R)} events in the 210-name chain_eod store (IS {(cov.d < "2024").sum()}, OOS {(cov.d >= "2024").sum()}): '
           + ', '.join(f'{t} {d:%Y-%m-%d}' for t, d in zip(cov.t, cov.d)))
print('\n'.join(out))   # stdout saved as engine/reports/customer_loss_perfect.txt
