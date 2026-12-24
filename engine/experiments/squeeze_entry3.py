"""Short-squeeze long entries at other times and in another universe (prior: logs 187-194; buying on the confirmation day, intraday,
and every option structure refuted). Universe on a session in [i-20, i]: squeeze alarm above the IS top-0.5% / top-2% cut, any
high-SI name ('hiSI'), or 'htb' = IBorrowDesk fee >= 20% (hard to borrow, no short-interest data needed).
Entry timing on day i, buy at the next open:
  first   - the first day in the universe after 20 sessions out (alarm day; fee crossing 20% for htb), before any move;
  early   - 3-session close gain >= +15% / +25% (earlier than the +50% confirmations of logs 188-189);
  reclaim - after a run-up (5-session gain >= +40% / +100% on a session in [i-10, i]) and a pullback (a close <= 85% of the
            5-session high in [i-5, i-1]), close > previous high: the second leg.
One trade per name per config per 20 sessions. Daily bars: stop at entry x (1 - s) (fill at min(stop, open) on a gap), optional
target at entry x (1 + tg) (fill at max(target, open)), stop checked first, else the close of session T. 0.2% round trip.
Close >= $1, 20-session dollar volume >= $1M, splits in the window dropped. Grid fit on IS 2020-23 by median (n >= 30), judged OOS.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_entry3"""
import itertools, os, numpy as np, pandas as pd
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_entry3'
UNIV, TIMES, STOPS, TARGETS = ('q0.5%', 'q2%', 'hiSI', 'htb'), (5, 10, 20), (.15, .25), (0, .3, .6)
K = ['univ', 'trig', 'g', 'time', 'stop', 'target']

def events(Q, FE, extra={}):
    C, Hi, SP, P, idx = Q['C'].values, Q['H'].values, Q['SP'], Q['P'], Q['idx']
    elig = ((Q['C'] >= 3) & P['hi'] & ~P['back']).values
    ok = (C >= 1) & (Q['DV20'].values >= 1e6) & np.asarray(idx >= '2020-01-01')[:, None]
    win = lambda A, n: pd.DataFrame(A.astype(float)).rolling(n + 1, 1).max().values > 0
    lag = lambda A: np.vstack([np.zeros_like(A[:1]), A[:-1]])
    raw = {a: ((SP >= Q['cuts'][a]) if a != 'hiSI' else SP.notna()).values & elig for a in UNIV[:3]}
    raw['htb'] = np.nan_to_num(FE) >= 20; raw.update(extra)
    h5 = pd.DataFrame(Hi).rolling(5, 1).max().values
    pulled = win(lag(C <= .85 * h5), 4)
    trig = {('first', 0): None}
    for g in (.15, .25): trig[('early', g)] = (Q['C'] / Q['C'].shift(3) - 1 >= g).values
    for g in (.4, 1.0): trig[('reclaim', g)] = win((Q['C'] / Q['C'].shift(5) - 1 >= g).values, 10) & pulled & (C > lag(Hi))
    out = []
    for a, (tr, g) in itertools.product(raw, trig):
        m = (raw[a] & ~lag(win(raw[a], 20)) if tr == 'first' else win(raw[a], 20) & trig[(tr, g)]) & ok
        ii, jj = np.nonzero(m); T = pd.DataFrame(dict(i=ii, j=jj))
        out.append(T.loc[E.cooldown(T, np.ones(len(T), bool), gap=20)].assign(univ=a, trig=tr, g=g))
    return pd.concat(out, ignore_index=True)

def simulate(T, Q, FE, SPL):
    C, O, Hi, Lo, idx = Q['C'].values, Q['O'].values, Q['H'].values, Q['L'].values, Q['idx']
    n, rows = len(idx), []
    for x in T.itertuples():
        e = x.i + 1
        if e + F.H > n or SPL[max(x.i - 1, 0):e + F.H, x.j].any(): continue
        p0 = O[e, x.j]
        if not p0 > 0: continue
        for tm, s, tg in itertools.product(TIMES, STOPS, TARGETS):
            px, how = np.nan, 'time'
            for k in range(tm):
                d = e + k; o, h, l, c = O[d, x.j], Hi[d, x.j], Lo[d, x.j], C[d, x.j]
                if not np.isfinite(c): continue
                stop = p0 * (1 - s)
                if k and o <= stop: px, how = o, 'stop'
                elif l <= stop: px, how = stop, 'stop'
                elif tg and k and o >= p0 * (1 + tg): px, how = o, 'target'
                elif tg and h >= p0 * (1 + tg): px, how = p0 * (1 + tg), 'target'
                if how != 'time': break
            else:
                px = C[e + tm - 1, x.j]
                if not np.isfinite(px): continue
            rows.append((x.univ, x.trig, x.g, tm, s, tg, idx[x.i], Q['cols'][x.j], p0, px, how, FE[e, x.j], px / p0 - 1 - F.SLIP))
    return pd.DataFrame(rows, columns=K + ['d', 't', 'entry', 'exit', 'how', 'fee', 'r'])

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); F.say('panels', Q['C'].shape)
    FE, _ = F.borrow(Q['idx'], Q['cols']); SPL = E.splits(Q['C'])
    T = events(Q, FE); F.say('events', len(T), T.groupby(['univ', 'trig']).size().to_dict())
    R = simulate(T, Q, FE, SPL); R['oos'] = R.d >= F.IS_END
    tmp = f'{OUT}_rows.csv.tmp'; R.to_csv(tmp, index=False); os.replace(tmp, f'{OUT}_rows.csv')
    G = []
    for key, g in R.groupby(K):
        a, b = g[~g.oos].r, g[g.oos].r
        G.append(dict(zip(K, key), n_is=len(a), med_is=a.median(), n_oos=len(b), med_oos=b.median()))
    G = pd.DataFrame(G); fit = G[G.n_is >= 30].sort_values('med_is', ascending=False)
    lab = lambda c: (f'{c.univ} {c.trig}{f" +{c.g:.0%}" if c.g else ""}, stop -{c.stop:.0%}, '
                     f'target {f"+{c.target:.0%}" if c.target else "none"}, time {c.time}')
    out = [f'events {len(T)}, trade rows {len(R)}, configs {len(G)} ({len(fit)} with IS n >= 30)',
           f'share of configs with positive median: IS {(fit.med_is > 0).mean():.0%}, OOS {(fit.med_oos > 0).mean():.0%}',
           f'configs positive in both halves: {((fit.med_is > 0) & (fit.med_oos > 0)).sum()}']
    def block(title, c):
        g = R[np.logical_and.reduce([R[k] == c[k] for k in K])]
        out.append(f'\n== {title}: {lab(c)}')
        for nm, h in (('IS', g[~g.oos]), ('OOS', g[g.oos])): out.append('  ' + F.line(nm, F.stats(h)))
        h = g[g.oos]; out.append(f'  OOS exits: {h.how.value_counts().to_dict()}; best 5 OOS: ' +
                                 ', '.join(f'{z.t} {z.d.date()} {z.r:+.0%}' for z in h.nlargest(5, 'r').itertuples()))
    block('IS-best config by median', fit.iloc[0])
    for (u, tr), f in fit.groupby(['univ', 'trig']): block(f'IS-best {u} {tr}', f.iloc[0])
    out.append('\n== top 25 configs by IS median')
    for c in fit.head(25).itertuples():
        out.append(f'  {lab(c):60s} IS n {c.n_is:4d} {c.med_is:+6.1%} | OOS n {c.n_oos:4d} {c.med_oos:+6.1%}')
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
