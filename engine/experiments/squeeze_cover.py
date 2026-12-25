"""A different squeeze definition (logs 187-198 used any +50% run off the 10-session low on a high-SI name, which also counts one-day
pops and runs the shorts never covered). Two stricter labels on the same runs:
  cover - short interest / shares falls >= 20% from the run's base to 25 sessions after the cross (published SI, 8-session lag:
          settlement dates ~2-17 sessions after the cross), i.e. the shorts actually covered;
  coverIB - IBorrowDesk shares available 10 sessions after the cross >= 2x the run's base day (shares returned to lenders, daily);
  hold  - the close 10 sessions after the cross is still >= 1.3 x the base, i.e. the run lasted long enough to be caught.
Per label: refit the squeeze score (same features, L2 logistic, IS 2020-23), IS top-0.5% / top-2% cuts; (a) precision of each alarm
for each label (name-days, next 10 sessions); (b) squeeze_entry3's long entries (first day, early +15/25%, second leg) on the new
alarms, same grid, 0.2% round trip, fit by IS median (n >= 30), judged OOS.
  deck-stack exec backend -- timeout 3h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_cover"""
import numpy as np, pandas as pd
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_cover'

def labels(P, AV):
    """Old label plus the cover / hold labels, as event panels -> Y (event in [d+1, d+10])."""
    C, SIP, idx = P['C'], np.exp(P['feats']['lsip']).where(P['feats']['lsip_na'] == 0), P['idx']
    R = P['runs']; pos = idx.get_indexer(pd.to_datetime(R.d)); kx = idx.get_indexer(pd.to_datetime(R.cross)); jj = P['cols'].get_indexer(R.t)
    at = lambda A, ii: np.array([A.iat[i, j] if 0 <= i < len(idx) else np.nan for i, j in zip(ii, jj)])
    si0, si1, c10 = at(SIP, pos - 1), at(SIP, kx + 25), at(C, kx + 10)
    AV = pd.DataFrame(AV); av0, av1 = at(AV, pos - 1), at(AV, kx + 10)
    keep = dict(old=np.ones(len(R), bool), cover=si1 <= .8 * si0, hold=c10 >= 1.3 * R.base.values, coverIB=av1 >= 2 * av0)
    Y = {}
    for k, m in keep.items():
        EV = np.zeros(C.shape, bool); EV[pos[m], jj[m]] = True
        Y[k] = pd.DataFrame(EV, index=idx, columns=P['cols']).astype(float)[::-1].rolling(10, 1).max()[::-1].shift(-1)
    return Y, {k: int(m.sum()) for k, m in keep.items()}, int(np.isfinite(si0 + si1).sum()), int((np.isfinite(av1) & (av0 > 0)).sum())

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx = Q['idx']
    FE, AV = F.borrow(idx, Q['cols']); SPL = E.splits(Q['C'])
    Y, nev, nsi, nav = labels(P, AV); X = W.long_frame(P); isr = (X.d < F.IS_END).values
    elig = (Q['C'] >= 3) & P['hi'] & ~P['back']; base = elig.values & P['pop'].reindex(index=idx).values
    oos = np.asarray(idx >= F.IS_END)[:, None]
    out = [f'runs {len(P["runs"])}: cover {nev["cover"]} (of {nsi} with SI before and after), hold {nev["hold"]}, coverIB {nev["coverIB"]} (of {nav} with IBorrowDesk available before and after)']
    AL = {'old': (Q['SP'], Q['cuts'])}
    for k in ('cover', 'hold', 'coverIB'):
        X['y'] = Y[k].values[X.i, X.j]; M = W.fit(X, isr & X.y.notna().values); s = W.score_long(X[isr], M)
        AL[k] = (W.score_panel(P, M).where(elig), {'q0.5%': np.quantile(s, .995), 'q2%': np.quantile(s, .98)})
        F.say('fit', k, 'IS AUC', round(W.auc(s, X.y[isr].values), 3))
    out.append('\n(a) precision, name-days in the population (IS | OOS): rows alarm, columns label')
    out.append(f'  {"":16s}' + ''.join(f'{k:>26s}' for k in Y))
    for a, (SP, cuts) in AL.items():
        for q in cuts:
            m = base & (SP >= cuts[q]).values
            cell = lambda y: ' | '.join(f'{np.nanmean(y.values[m & (oos == o)]):5.1%}' for o in (False, True))
            out.append(f'  {a + " " + q:16s}' + ''.join(f'{cell(y):>20s} n{int(m.sum()):5d}' for y in Y.values()))
    for a in ('cover', 'hold', 'coverIB'):
        SP, cuts = AL[a]; T = E3.events(dict(Q, SP=SP, cuts=cuts), FE); T = T[T.univ.isin(['q0.5%', 'q2%'])]
        R = E3.simulate(T, Q, FE, SPL); R['oos'] = R.d >= F.IS_END
        G = R.groupby(E3.K).apply(lambda g: pd.Series(dict(n_is=(~g.oos).sum(), med_is=g.r[~g.oos].median(),
                                                           n_oos=g.oos.sum(), med_oos=g.r[g.oos].median()))).reset_index()
        fit = G[G.n_is >= 30].sort_values('med_is', ascending=False)
        out += [f'\n(b) {a} alarm, long entries: events {len(T)}, configs {len(fit)} with IS n >= 30; positive median IS '
                f'{(fit.med_is > 0).mean():.0%}, OOS {(fit.med_oos > 0).mean():.0%}, both {((fit.med_is > 0) & (fit.med_oos > 0)).sum()}']
        for (u, tr), f in fit.groupby(['univ', 'trig']):
            c = f.iloc[0]; g = R[np.logical_and.reduce([R[k] == c[k] for k in E3.K])]
            out.append(f'== IS-best {a} {u} {tr}{f" +{c.g:.0%}" if c.g else ""}, stop -{c.stop:.0%}, target '
                       f'{f"+{c.target:.0%}" if c.target else "none"}, time {int(c.time)}')
            for nm, h in (('IS', g[~g.oos]), ('OOS', g[g.oos])): out.append('  ' + F.line(nm, F.stats(h)))
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
