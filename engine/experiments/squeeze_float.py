"""Short interest as a share of free float, not shares outstanding (logs 187-196 used SI / shares outstanding, a lower bound).
Float fraction per company from the 10-K cover page: dei:EntityPublicFloat (USD, non-affiliate market value at the Q2 end)
/ (unadjusted close x dei shares outstanding at that date), clipped to [0.02, 1], usable from its filing date, ffilled <= 15 months.
SI / float = SI / shares outstanding / float fraction. Floats dated before the price panel (2019-08) are missing.
(a) detection: precision of SI / float >= 30% / 50% / 100% for a squeeze in the next 10 sessions (log 187 label), vs SI / shares;
    and inside the squeeze-score alarms.
(b) entry: squeeze_entry3's long entries (first day, early +15/25%, second leg) on universes 'sif50' / 'sif100'.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_float"""
import json, numpy as np, pandas as pd
import engine.data as D
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_float'

def public_float(cik):
    def build():
        try: j = json.loads(W.sec_get(f'https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/dei/EntityPublicFloat.json'))
        except Exception: return pd.DataFrame(columns=['end', 'val', 'filed'])
        return pd.DataFrame([dict(end=u['end'], val=float(u['val']), filed=u['filed']) for v in j['units'].values() for u in v],
                            columns=['end', 'val', 'filed'])
    return D._cached(f'edgar/dei_float/{int(cik)}', build)

def float_frac(Q, SIP):
    C, idx = Q['C'], Q['idx']; cmap = json.load(open('engine/.cache/sec_ticker_cik.json')); FF = {}
    names = SIP.columns[SIP.notna().any()]
    for n, t in enumerate(names):
        cik = W.cik_of(t, cmap)
        if cik is None: continue
        pf, sh = public_float(cik), W.shares_out(cik)
        if not len(pf) or not len(sh): continue
        pf = pf.assign(end=pd.to_datetime(pf.end), filed=pd.to_datetime(pf.filed)).sort_values('filed').drop_duplicates('end', keep='last')
        px = C[t].dropna()
        if not len(px): continue
        f = pf.val.values / (px.reindex(pf.end, method='ffill').values * sh.reindex(pf.end, method='ffill').values)
        s = pd.Series(np.clip(f, .02, 1), index=pf.filed.values).dropna()
        s = s[~s.index.duplicated(keep='last')].sort_index()
        if len(s): FF[t] = s.reindex(s.index.union(idx)).ffill(limit=320).reindex(idx)
        if n % 500 == 0: F.say('float', n, len(names), len(FF))
    return pd.DataFrame(FF, index=idx).reindex(columns=Q['cols'])

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']
    SIP = np.exp(P['feats']['lsip']).where(P['feats']['lsip_na'] == 0)
    FFr = float_frac(Q, SIP); SIF = SIP / FFr
    base = ((Q['C'] >= 3) & ~P['back'] & SIP.notna()).values
    Y, oos = P['Y'].reindex(index=Q['idx'], columns=Q['cols']).values, np.asarray(Q['idx'] >= F.IS_END)[:, None]
    have = base & FFr.notna().values
    out = [f'names with a float fraction: {FFr.notna().any().sum()} of {SIP.notna().any().sum()} with SI; '
           f'eligible name-days covered {have.sum() / base.sum():.0%}; float fraction median {np.nanmedian(FFr.values[have]):.2f}',
           '\n(a) precision for a squeeze in the next 10 sessions (name-days, float covered), IS | OOS']
    def prec(lab, m):
        r = [f'{np.nanmean(Y[m & (oos == o)]):5.1%} (n {int((m & (oos == o)).sum()):7d})' for o in (False, True)]
        out.append(f'  {lab:32s} {r[0]} | {r[1]}')
    prec('all covered', have)
    for x in (.15, .3, .5): prec(f'SI / shares >= {x:.0%}', have & (SIP.values >= x))
    for x in (.3, .5, 1.0): prec(f'SI / float >= {x:.0%}', have & (SIF.values >= x))
    for a in ('q0.5%', 'q2%'):
        al = have & (Q['SP'] >= Q['cuts'][a]).values
        prec(f'alarm {a}', al)
        for x in (.5, 1.0): prec(f'alarm {a} & SI / float >= {x:.0%}', al & (SIF.values >= x))
    FE, _ = F.borrow(Q['idx'], Q['cols']); SPL = E.splits(Q['C'])
    elig = ((Q['C'] >= 3) & ~P['back']).values
    extra = {f'sif{int(x * 100)}': elig & (SIF.values >= x) for x in (.5, 1.0)}
    T = E3.events(Q, FE, extra); T = T[T.univ.isin(list(extra))]
    R = E3.simulate(T, Q, FE, SPL); R['oos'] = R.d >= F.IS_END
    G = R.groupby(E3.K).apply(lambda g: pd.Series(dict(n_is=(~g.oos).sum(), med_is=g.r[~g.oos].median(),
                                                       n_oos=g.oos.sum(), med_oos=g.r[g.oos].median()))).reset_index()
    fit = G[G.n_is >= 30].sort_values('med_is', ascending=False)
    out += [f'\n(b) long entries: events {len(T)}, configs {len(G)} ({len(fit)} with IS n >= 30); positive median IS '
            f'{(fit.med_is > 0).mean():.0%}, OOS {(fit.med_oos > 0).mean():.0%}, both {((fit.med_is > 0) & (fit.med_oos > 0)).sum()}']
    for (u, tr), f in fit.groupby(['univ', 'trig']):
        c = f.iloc[0]; g = R[np.logical_and.reduce([R[k] == c[k] for k in E3.K])]
        out.append(f'\n== IS-best {u} {tr}{f" +{c.g:.0%}" if c.g else ""}, stop -{c.stop:.0%}, target '
                   f'{f"+{c.target:.0%}" if c.target else "none"}, time {int(c.time)}')
        for nm, h in (('IS', g[~g.oos]), ('OOS', g[g.oos])): out.append('  ' + F.line(nm, F.stats(h)))
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
