"""Short-squeeze way in at the market level: squeezes cluster (Jan 2021, Jun 2022, Nov 2023, May 2024), so instead of picking the
name, wait for a squeeze wave. Basket = equal weight of the most-shorted names (top 10% by short interest / shares, close >= $1,
20-session dollar volume >= $1M, no split), refreshed daily from the day before. Wave signal: basket beat the eligible universe by
>= X over the last K sessions. Then hold the basket N sessions: raw, and hedged (minus the equal-weight universe). One position at a
time; cost 0.5% round trip on the basket (+0.2% for the hedge). Always-on basket for reference. IS 2020-23, OOS 2024+; walk-forward
by year over the grid; per-trade tails, ex-top 5%, ex-2021, without the best 3 trades.
  deck-stack exec backend -- timeout 1h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_wave"""
import itertools, numpy as np, pandas as pd
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_wave'
KS, XS, NS = (5, 10, 20), (.03, .05, .1, .15), (5, 10, 20)

def stats(r, d):
    if not len(r): return 'n 0'
    top = r.sort_values().iloc[:max(1, int(len(r) * .95))]
    return (f'n {len(r):3d} median {r.median():+6.1%} win {(r > 0).mean():4.0%} mean {r.mean():+6.1%} ex-top5% {top.mean():+6.1%} '
            f'ex-best3 {r.drop(r.nlargest(3).index).mean():+6.1%} worst {r.min():+6.1%} best {r.max():+6.1%} ex-2021 median '
            f'{r[d.dt.year != 2021].median():+6.1%}')

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx = Q['idx']
    C = Q['C']; R1 = C.pct_change(fill_method=None).where(~E.splits(C)).clip(-.9, 3)   # next-day return, split days dropped
    SIP = np.exp(P['feats']['lsip']).where(P['feats']['lsip_na'] == 0).reindex(index=idx, columns=C.columns)
    ok = (C >= 1) & (Q['DV20'] >= 1e6)
    top = SIP.where(ok).rank(axis=1, pct=True) >= .9
    bk = R1.where(top.shift(1)).mean(axis=1); un = R1.where(ok.shift(1)).mean(axis=1)
    keep = idx >= '2020-01-01'; bk, un = bk[keep].fillna(0), un[keep].fillna(0); d = bk.index
    F.say('basket names/day', int(top[keep].sum(axis=1).median()), 'days', len(d))
    ex = bk - un; cb, cu = (1 + bk).cumprod(), (1 + un).cumprod()
    out = [f'days {len(d)}, basket names/day median {int(top[keep].sum(axis=1).median())}']
    for nm, half in (('IS', d < F.IS_END), ('OOS', d >= F.IS_END)):
        yrs = half.sum() / 252
        out.append(f'  always-on {nm}: basket CAGR {(1 + bk[half]).prod() ** (1 / yrs) - 1:+.1%}, universe {(1 + un[half]).prod() ** (1 / yrs) - 1:+.1%}, '
                   f'hedged {(1 + ex[half]).prod() ** (1 / yrs) - 1:+.1%}')
    rows = []
    for k, x, n in itertools.product(KS, XS, NS):
        sig = (cb / cb.shift(k) - cu / cu.shift(k)).values >= x; i = k
        while i < len(d) - n:
            if sig[i]:
                b, u = (1 + bk.iloc[i + 1:i + 1 + n]).prod() - 1, (1 + un.iloc[i + 1:i + 1 + n]).prod() - 1
                rows.append((k, x, n, d[i], b - .005, b - u - .007)); i += n
            i += 1
    T = pd.DataFrame(rows, columns=['k', 'x', 'n', 'd', 'raw', 'hedged']); T['oos'] = T.d >= F.IS_END; T['y'] = T.d.dt.year
    K = ['k', 'x', 'n']
    for col in ('raw', 'hedged'):
        out.append(f'\n== {col}: per config median IS | OOS (n), sum IS | OOS')
        G = T.groupby(K + ['oos'])[col].agg(['size', 'median', 'sum']).unstack()
        for c, g in G.iterrows():
            out.append(f'  k {c[0]:2d} beat >= {c[1]:3.0%} hold {c[2]:2d}  {g["median"].get(False, np.nan):+6.1%} | {g["median"].get(True, np.nan):+6.1%}  '
                       f'(n {g["size"].get(False, 0):.0f} | {g["size"].get(True, 0):.0f})  sum {g["sum"].get(False, 0):+6.1%} | {g["sum"].get(True, 0):+6.1%}')
        M = G['median']; out.append(f'  positive median IS {(M[False] > 0).mean():.0%}, OOS {(M[True] > 0).mean():.0%}, both {((M[False] > 0) & (M[True] > 0)).mean():.0%}')
        wf, picks = [], []
        for y in range(2021, int(T.y.max()) + 1):
            tr = T[T.y < y].groupby(K)[col].agg(['size', 'median']); tr = tr[tr['size'] >= 10]
            if not len(tr): continue
            c = tr['median'].idxmax(); h = T[(T.y == y) & (T.k == c[0]) & (T.x == c[1]) & (T.n == c[2])]; wf.append(h)
            picks.append(f'{y}: k {c[0]} >= {c[1]:.0%} hold {c[2]} -> {h[col].median():+.1%} (n {len(h)})')
        h = pd.concat(wf); out += ['  walk-forward: ' + '; '.join(picks), '    next-year ' + stats(h[col].reset_index(drop=True), h.d.reset_index(drop=True))]
        tr = T[~T.oos].groupby(K)[col].agg(['size', 'median']); c = tr[tr['size'] >= 10]['median'].idxmax()
        h = T[(T.k == c[0]) & (T.x == c[1]) & (T.n == c[2])].reset_index(drop=True)
        out.append(f'  IS-best k {c[0]} >= {c[1]:.0%} hold {c[2]}')
        for nm, z in (('IS', h[~h.oos]), ('OOS', h[h.oos])): out.append(f'    {nm:3s} ' + stats(z[col], z.d))
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
