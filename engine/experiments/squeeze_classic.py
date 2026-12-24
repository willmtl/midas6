"""Stock selection: stack the classic squeeze conditions instead of one score (logs 187-201 used the alarm score or one condition
at a time). Name-day conditions, all known before the day: SI / free float >= 30% / 50% (squeeze_float), IBorrowDesk fee >= 50% /
100%, shares available < 100k, and the old alarm (top 2%). No $3 floor (classic squeezes are often cheap): close >= $1, 20-session
dollar volume >= $1M, no split in the last 26 sessions.
(a) precision for a squeeze in the next 10 sessions (log 187 label, defined on high-SI names >= $3, so a lower bound below $3);
(b) squeeze_entry3's long entries (first day, early +15/25%, second leg) per pool, same grid, 0.2% round trip, IS-fit, OOS-judged.
Not stacked: float size (no point-in-time float share count) and retail attention.
  deck-stack exec backend -- timeout 3h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_classic"""
import numpy as np, pandas as pd
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_fade as F
import engine.experiments.squeeze_float as SF
OUT = 'engine/reports/squeeze_classic'

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx = Q['idx']
    FE, AV = F.borrow(idx, Q['cols']); SPL = E.splits(Q['C'])
    SIP = np.exp(P['feats']['lsip']).where(P['feats']['lsip_na'] == 0); SIF = (SIP / SF.float_frac(Q, SIP)).values
    ok = (~P['back']).values & (Q['C'].values >= 1) & (Q['DV20'].values >= 1e6)
    fee, av, al = np.nan_to_num(FE), np.nan_to_num(AV, nan=np.inf), (Q['SP'] >= Q['cuts']['q2%']).values
    sif = lambda x: np.nan_to_num(SIF) >= x
    pools = {'sif30': sif(.3), 'fee50': fee >= 50, 'av100k': av < 1e5,
             'sif30+fee50': sif(.3) & (fee >= 50), 'sif30+av100k': sif(.3) & (av < 1e5), 'fee50+av100k': (fee >= 50) & (av < 1e5),
             'sif30+fee50+av100k': sif(.3) & (fee >= 50) & (av < 1e5), 'sif50+fee100+av100k': sif(.5) & (fee >= 100) & (av < 1e5),
             'alarm2%+fee50': al & (fee >= 50), 'alarm2%+sif30+fee50': al & sif(.3) & (fee >= 50)}
    pools = {k: m & ok for k, m in pools.items()}
    Y, oos = P['Y'].reindex(index=idx, columns=Q['cols']).values, np.asarray(idx >= F.IS_END)[:, None]
    out = ['(a) precision for a squeeze in the next 10 sessions, IS | OOS (name-days)']
    def prec(lab, m):
        r = [f'{np.nanmean(Y[m & (oos == o)]):5.1%} (n {int((m & (oos == o)).sum()):6d})' for o in (False, True)]
        out.append(f'  {lab:22s} {r[0]} | {r[1]}  name-days/mo {m.sum() / len(idx) * 21:.0f}')
    prec('all (ok)', ok); prec('old alarm top 0.5%', ok & (Q['SP'] >= Q['cuts']['q0.5%']).values); prec('old alarm top 2%', ok & al)
    for k, m in pools.items(): prec(k, m)
    T = E3.events(Q, FE, pools); T = T[T.univ.isin(list(pools))]
    R = E3.simulate(T, Q, FE, SPL); R['oos'] = R.d >= F.IS_END
    G = R.groupby(E3.K).apply(lambda g: pd.Series(dict(n_is=(~g.oos).sum(), med_is=g.r[~g.oos].median(),
                                                       n_oos=g.oos.sum(), med_oos=g.r[g.oos].median()))).reset_index()
    fit = G[G.n_is >= 30].sort_values('med_is', ascending=False)
    out += [f'\n(b) long entries: events {len(T)}, configs {len(G)} ({len(fit)} with IS n >= 30); positive median IS '
            f'{(fit.med_is > 0).mean():.0%}, OOS {(fit.med_oos > 0).mean():.0%}, both {((fit.med_is > 0) & (fit.med_oos > 0)).sum()}',
            'events per pool: ' + str(T.groupby('univ').size().to_dict())]
    for (u, tr), f in fit.groupby(['univ', 'trig']):
        c = f.iloc[0]; g = R[np.logical_and.reduce([R[k] == c[k] for k in E3.K])]
        out.append(f'\n== IS-best {u} {tr}{f" +{c.g:.0%}" if c.g else ""}, stop -{c.stop:.0%}, target '
                   f'{f"+{c.target:.0%}" if c.target else "none"}, time {int(c.time)}')
        for nm, h in (('IS', g[~g.oos]), ('OOS', g[g.oos])): out.append('  ' + F.line(nm, F.stats(h)))
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
