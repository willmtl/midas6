"""Short-squeeze way in with a catalyst: earnings. Every entry so far (logs 188-216) was timed off price alone; the classic squeeze trigger
is news the shorts did not expect, and earnings are the scheduled one. High short interest = short_squeeze_warn's 'hi' (SI >= 15% of
shares or days to cover >= 5), the alarm = top 2% squeeze score in the 20 sessions before; control = same names-days without either.
Reaction day e: the report session if before the open, the next session if after the close (reports with no timing skipped). The
surprise is read from prices (EODHD estimates are not point-in-time): gap = open[e] / close[e-1] - 1.
Entries: 'pre' buy close[e-1] (hold through the report); 'gapC' buy close[e] after a gap >= G; 'gapO' buy open[e+1] after a gap >= G.
Exits: stop -15% / -25% / none on daily bars (gap through the stop fills at the open), else close of session e + time (5 / 10 / 20).
Costs 0.5% round trip >= $5, 1.5% under. IS 2020-23, OOS 2024+; walk-forward over the grid by year (honest number).
  deck-stack exec backend -- timeout 2h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_earn"""
import glob, itertools, os, numpy as np, pandas as pd
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_earn'
GAPS, STOPS, TIMES = (0, .05, .1, .2), (0, .15, .25), (5, 10, 20)
K = ['pool', 'entry', 'gap', 'stop', 'time']

def reports(t):
    """Latest cached EODHD earnings file for t (no fetch) -> (date, when)."""
    f = sorted(glob.glob(str(F.D.ROOT / 'earnings' / f'{t}_eps_*.parquet')))
    return pd.read_parquet(f[-1])[['report_date', 'when']].dropna() if f else pd.DataFrame(columns=['report_date', 'when'])

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx, cols, n = Q['idx'], Q['cols'], len(Q['idx'])
    C, O, Hi, Lo = (Q[k].values for k in ('C', 'O', 'H', 'L')); SPL = E.splits(Q['C'])
    hi = P['hi'].reindex(index=idx, columns=cols).fillna(False).values
    al = pd.DataFrame((Q['SP'] >= Q['cuts']['q2%']).values.astype(float)).rolling(20, 1).max().values > 0
    ok = (C >= 1) & (Q['DV20'].values >= 1e6) & np.asarray(idx >= '2020-01-01')[:, None]
    ev = []
    for j, t in enumerate(cols):
        for x in reports(t).itertuples():
            k = idx.searchsorted(pd.Timestamp(x.report_date))
            if k >= n or idx[k] != pd.Timestamp(x.report_date) or x.when not in ('BeforeMarket', 'AfterMarket'): continue
            e = k + (x.when == 'AfterMarket')
            if e < 2 or e + 21 >= n or not ok[e - 1, j] or SPL[e - 2:e + 21, j].any(): continue
            pool = 'alarm' if al[e - 1, j] else 'hiSI' if hi[e - 1, j] else 'control'
            ev.append((j, t, e, pool, O[e, j] / C[e - 1, j] - 1))
    T = pd.DataFrame(ev, columns=['j', 't', 'e', 'pool', 'g']); T['d'] = idx[T.e]
    F.say('events', T.pool.value_counts().to_dict())
    rows = []
    for x, entry, G in itertools.product(T.itertuples(), ('pre', 'gapC', 'gapO'), GAPS):
        if entry == 'pre' and G or entry != 'pre' and (not G or x.g < G): continue
        j = x.j; s0 = {'pre': x.e, 'gapC': x.e + 1, 'gapO': x.e + 1}[entry]   # first session checked for stops
        px = {'pre': C[x.e - 1, j], 'gapC': C[x.e, j], 'gapO': O[x.e + 1, j]}[entry]
        if not px > 0: continue
        cost = .005 if px >= 5 else .015
        for st, tm in itertools.product(STOPS, TIMES):
            sp, out = px * (1 - st) if st else 0, np.nan
            for d in range(s0, x.e + tm + 1):
                o, l, c = O[d, j], Lo[d, j], C[d, j]
                if not np.isfinite(c): continue
                if entry == 'gapO' and d == s0: o = np.inf   # bought at this open
                if o <= sp: out = o; break
                if l <= sp: out = sp; break
                out = c
            rows.append((x.pool, entry, G, st, tm, x.d, x.t, out / px - 1 - cost))
    R = pd.DataFrame(rows, columns=K + ['d', 't', 'r']).dropna(); R['oos'] = R.d >= F.IS_END; R['y'] = R.d.dt.year; R['fee'] = np.nan
    out = [f'events {len(T)} {T.pool.value_counts().to_dict()}, trades {len(R)}', '\nmedian IS | OOS (n), per config']
    G = R.groupby(K + ['oos']).r.agg(['size', 'median']).unstack(); G['size'] = G['size'].fillna(0)
    for c, g in G.iterrows():
        out.append(f'  {c[0]:7s} {c[1]:4s} gap>={c[2]:4.0%} stop {c[3]:4.0%} time {c[4]:2d}  {g["median"][False]:+6.1%} | {g["median"][True]:+6.1%}  '
                   f'(n {int(g["size"][False])} | {int(g["size"][True])})')
    out.append('\nwalk-forward per pool: best config (median, n >= 30) on all earlier years, traded the next year')
    for pool in ('alarm', 'hiSI', 'control'):
        wf, picks = [], []
        for y in range(2021, int(R.y.max()) + 1):
            tr = R[(R.pool == pool) & (R.y < y)].groupby(K).r.agg(['size', 'median']); tr = tr[tr['size'] >= 30]
            if not len(tr): continue
            c = tr['median'].idxmax(); h = R[(R.y == y) & np.logical_and.reduce([R[k] == v for k, v in zip(K, c)])]
            wf.append(h); picks.append(f'{y}: {c[1]} gap>={c[2]:.0%} stop {c[3]:.0%} time {c[4]} -> {h.r.median():+.1%} (n {len(h)})')
        out += [f'  {pool}: ' + '; '.join(picks), '    ' + F.line('next-year', F.stats(pd.concat(wf))) if wf else '    none']
    out.append('\nIS-best config per pool, both halves')
    for pool, g in G.groupby(level=0):
        g = g[g['size'][False] >= 30]
        if not len(g): continue
        c = g['median'][False].idxmax(); h = R[np.logical_and.reduce([R[k] == v for k, v in zip(K, c)])]
        out.append(f'  {pool} {c[1]} gap>={c[2]:.0%} stop {c[3]:.0%} time {c[4]}')
        for nm, z in (('IS', h[~h.oos]), ('OOS', h[h.oos])): out.append('    ' + F.line(nm, F.stats(z)))
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
