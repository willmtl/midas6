"""Short-squeeze way in on the short-interest report itself: logs 187-218 timed entries off price, borrow, news or earnings; squeeze_cover
used falling SI only as a label. Here the event is the day a new Polygon SI report becomes usable (8 sessions after settlement) on a
name that was heavily shorted at the previous report (SI / shares >= 15%). Signals at that report:
  covering - SI fell >= X (log change) and the price rose >= Y over the 10 sessions to the report: shorts are already buying in;
  piling   - SI rose >= X and the price rose >= Y: shorts added into strength (fuel for a squeeze);
  all      - every report on these names (control).
Buy the close of the report day, hold 5 / 10 / 20 sessions (stop none / -25% on daily bars). Close >= $1, 20-session dollar volume
>= $1M, no split. Cost 0.5% round trip >= $5, 1.5% under. IS 2020-23, OOS 2024+; walk-forward over the grid by year; tails.
  deck-stack exec backend -- timeout 1h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_siprint"""
import itertools, numpy as np, pandas as pd
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_siprint'
XS, YS, NS, STOPS = (.1, .2, .4), (0, .1, .25), (5, 10, 20), (0, .25)
K = ['sig', 'x', 'rt', 'hold', 'stop']

def stats(r):
    if not len(r): return 'n 0'
    s = r.sort_values(); top = s.iloc[:max(1, int(len(s) * .95))]
    return (f'n {len(r):5d} median {r.median():+6.1%} win {(r > 0).mean():4.0%} mean {r.mean():+6.1%} ex-top5% {top.mean():+6.1%} '
            f'worst {r.min():+6.1%} best {r.max():+7.1%}')

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx, cols, n = Q['idx'], Q['cols'], len(Q['idx'])
    C, Lo = Q['C'].values, Q['L'].values; SPL = E.splits(Q['C'])
    ft = {k: P['feats'][k].reindex(index=idx, columns=cols) for k in ('sich', 'lsip', 'lsip_na')}
    sich = ft['sich']; new = (sich.ne(sich.shift(1)) & sich.notna()).values
    sip0 = np.exp(ft['lsip'].shift(1)).where(ft['lsip_na'].shift(1) == 0).values   # SI / shares at the previous report
    ok = (C >= 1) & (Q['DV20'].values >= 1e6) & np.asarray(idx >= '2020-01-01')[:, None] & (np.nan_to_num(sip0) >= .15)
    ii, jj = np.nonzero(new & ok)
    keep = (ii >= 10) & (ii + 21 < n); ii, jj = ii[keep], jj[keep]
    keep = np.array([not SPL[i - 10:i + 21, j].any() for i, j in zip(ii, jj)], bool); ii, jj = ii[keep], jj[keep]
    T = pd.DataFrame(dict(i=ii, j=jj, ch=sich.values[ii, jj], ret=C[ii, jj] / C[ii - 10, jj] - 1)); T['d'] = idx[T.i]; T['t'] = cols[T.j]
    T = T[np.isfinite(T.ch) & np.isfinite(T.ret)].reset_index(drop=True)
    F.say('reports', len(T))
    # per event, hold x stop returns once
    path = {}
    for x in T.itertuples():
        px = C[x.i, x.j]; cost = .005 if px >= 5 else .015
        for st, h in itertools.product(STOPS, NS):
            sp, out = px * (1 - st) if st else 0, np.nan
            for d in range(x.i + 1, x.i + h + 1):
                if not np.isfinite(C[d, x.j]): continue
                if Lo[d, x.j] <= sp: out = min(sp, C[d - 1, x.j]) if np.isfinite(C[d - 1, x.j]) else sp; break
                out = C[d, x.j]
            path[(x.Index, st, h)] = out / px - 1 - cost
    rows = []
    for (e, st, h), r in path.items():
        x = T.loc[e]
        rows.append(('all', 0, 0, h, st, x.d, x.t, r))
        for X, Y in itertools.product(XS, YS):
            if x.ret < Y: continue
            if x.ch <= -X: rows.append(('covering', X, Y, h, st, x.d, x.t, r))
            if x.ch >= X: rows.append(('piling', X, Y, h, st, x.d, x.t, r))
    R = pd.DataFrame(rows, columns=K + ['d', 't', 'r']).dropna(); R['oos'] = R.d >= F.IS_END; R['y'] = R.d.dt.year
    out = [f'reports on SI >= 15% names {len(T)}, trades {len(R)}', '\nmedian IS | OOS (n), per config']
    G = R.groupby(K + ['oos']).r.agg(['size', 'median']).unstack()
    for c, g in G.iterrows():
        out.append(f'  {c[0]:8s} |SI ch| >= {c[1]:3.0%} 10d ret >= {c[2]:3.0%} hold {c[3]:2d} stop {c[4]:3.0%}  '
                   f'{g["median"].get(False, np.nan):+6.1%} | {g["median"].get(True, np.nan):+6.1%}  '
                   f'(n {g["size"].get(False, 0):.0f} | {g["size"].get(True, 0):.0f})')
    out.append('\nwalk-forward: best signal config (median, n >= 30) on all earlier years, traded the next year')
    for sig in ('covering', 'piling'):
        wf, picks = [], []
        for y in range(2021, int(R.y.max()) + 1):
            tr = R[(R.sig == sig) & (R.y < y)].groupby(K).r.agg(['size', 'median']); tr = tr[tr['size'] >= 30]
            if not len(tr): continue
            c = tr['median'].idxmax(); h = R[(R.y == y) & np.logical_and.reduce([R[k] == v for k, v in zip(K, c)])]
            wf.append(h); picks.append(f'{y}: ch>={c[1]:.0%} ret>={c[2]:.0%} hold {c[3]} stop {c[4]:.0%} -> {h.r.median():+.1%} (n {len(h)})')
        W = pd.concat(wf) if wf else R[:0]
        out += [f'  {sig}: ' + '; '.join(picks), f'    next-year {stats(W.r)}',
                f'    ex-2021 {stats(W.r[W.y != 2021])}', '    control (all reports), same years and exits: ' +
                stats(pd.concat([R[(R.sig == 'all') & (R.y == int(p[:4])) & (R.hold == int(p.split('hold ')[1].split()[0]))
                                   & (R.stop == float(p.split('stop ')[1].split('%')[0]) / 100)] for p in picks]).r if picks else R.r[:0])]
    out.append('\nIS-best config per signal, both halves')
    for sig in ('covering', 'piling', 'all'):
        g = G.loc[sig]; g = g[g['size'][False] >= 30]
        if not len(g): continue
        c = g['median'][False].idxmax(); h = R[(R.sig == sig) & np.logical_and.reduce([R[k] == v for k, v in zip(K[1:], c)])]
        out.append(f'  {sig} ch>={c[0]:.0%} ret>={c[1]:.0%} hold {c[2]} stop {c[3]:.0%}')
        for nm, z in (('IS', h[~h.oos]), ('OOS', h[h.oos])):
            out.append(f'    {nm:3s} {stats(z.r)} | ex-GME/AMC/BBBY median {z.r[~z.t.isin(["GME", "AMC", "BBBY"])].median():+.1%}')
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
