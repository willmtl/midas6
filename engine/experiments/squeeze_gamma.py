"""Gamma squeeze: dealers short calls must buy shares as the price rises, so heavy near-the-money call open interest vs the stock's
volume is the fuel (log 207 used option volume and skew, not open interest). Same 1,993 events as squeeze_combo (first day in the
top-2% alarm, 2020+). Per event, ThetaData open interest (DTE <= 60) on d-5 and d (OI as of the prior close: known on d):
  coi   - call OI with strike spot..1.5x spot, DTE <= 45, x 100 shares / 20-session average share volume (log1p);
  coich - log change of that call OI d-5 -> d;  cp - log call / put OI (all strikes).
(a) AUC and top-third precision for the log-187 label (+50% run in 10 sessions), IS 2020-23 | OOS 2024+, each and with the alarm
score (L2 logistic, IS-fit); (b) squeeze_entry3 long entries for all events vs the IS-cut top third of coi and of the combined score.
  deck-stack exec backend -- timeout 4h env THREADS=1 python -u -W ignore -m engine.experiments.squeeze_gamma"""
import numpy as np, pandas as pd
import engine.data as D
import engine.experiments.short_squeeze_warn as W
import engine.experiments.squeeze_entry as E
import engine.experiments.squeeze_entry3 as E3
import engine.experiments.squeeze_fade as F
OUT = 'engine/reports/squeeze_gamma'
COLS = ['score', 'coi', 'coich', 'cp']

def oi(t, a, b):
    def build():
        df = D._theta_call(lambda c: D._chain_frame(c.option_history_open_interest(symbol=t.replace('.', ''), expiration='*', max_dte=60,
                           start_date=a.date(), end_date=b.date())), f'oi {t} {a.date()}')
        if df is None or not len(df): return pd.DataFrame(columns=['date', 'expiration', 'strike', 'right', 'open_interest'])
        if 'date' not in df: df['date'] = pd.to_datetime(df['timestamp']).dt.normalize()
        return df[['date', 'expiration', 'strike', 'right', 'open_interest']]
    q = D._cached(f'studies/squeeze_oi/{t}/{a:%Y%m%d}_{b:%Y%m%d}', build)
    for k in ('date', 'expiration'):   # ThetaData timestamps are tz-aware: keep the exchange wall date
        q[k] = pd.to_datetime(q[k]); q[k] = (q[k].dt.tz_localize(None) if q[k].dt.tz else q[k]).dt.normalize()
    return q.astype({'strike': float, 'open_interest': float})

def feats(q, day, spot, vol):
    g = q[q.date == day]
    if not len(g): return {}
    c = g[(g.right == 'C') & (g.strike >= spot) & (g.strike <= 1.5 * spot) & ((g.expiration - day).dt.days <= 45)].open_interest.sum()
    return dict(coi=np.log1p(c * 100 / vol), craw=c, cp=np.log((g[g.right == 'C'].open_interest.sum() + 1) / (g[g.right == 'P'].open_interest.sum() + 1)))

if __name__ == '__main__':
    Q = E.panels(); Q['DV20'] = E.dv20(Q); P = Q['P']; idx, cols, n = Q['idx'], Q['cols'], len(Q['idx'])
    FE, _ = F.borrow(idx, cols); SPL = E.splits(Q['C']); C = Q['C']
    T = E3.events(Q, FE); T = T[(T.univ == 'q2%') & (T.trig == 'first') & (T.i >= 5) & (T.i + 12 < n)].reset_index(drop=True)
    rows = []
    for k, x in enumerate(T.itertuples()):
        i, j, t = x.i, x.j, cols[x.j]; d = idx[i]; r = dict(i=i, j=j, t=t, d=d, y=P['Y'].iat[i, j], score=float(Q['SP'].iat[i, j]))
        try:
            q = oi(t, idx[i - 5], d); vol = Q['DV20'].iat[i - 1, j] / C.iat[i - 1, j]
            a, b = feats(q, d, C.iat[i - 1, j], vol), feats(q, idx[i - 5], C.iat[i - 6, j], vol)
            if a: r.update(coi=a['coi'], cp=a['cp'], coich=np.log((a['craw'] + 1) / (b['craw'] + 1)) if b else np.nan)
        except Exception as e: F.say('oi fail', t, d.date(), e)
        rows.append(r)
        if k % 200 == 0: F.say(k, len(T))
    R = pd.DataFrame(rows); R['oos'] = R.d >= F.IS_END; R = R[R.y.notna()]
    out = [f'events {len(R)} (IS {(~R.oos).sum()}, OOS {R.oos.sum()}), with open interest {R.coi.notna().mean():.0%}, '
           f'base rate IS {R.y[~R.oos].mean():.1%} OOS {R.y[R.oos].mean():.1%}', '\n(a) detection, IS | OOS (events with open interest)']
    R = R[R.coi.notna()].copy(); R['coich'] = R.coich.fillna(0)
    isr = ~R.oos.values
    W.FEATS = COLS; M = W.fit(R, isr); R['combo'] = W.score_long(R, M)   # same fit as squeeze_combo
    for k in COLS + (['combo'] if 'combo' in R else []):
        cut = R.loc[isr, k].quantile(2 / 3)
        a = [f'AUC {W.auc(g[k].values, g.y.values):.3f} top-third precision {g.y[g[k] >= cut].mean():5.1%} (n {(g[k] >= cut).sum()})'
             for _, g in R.groupby('oos')]
        out.append(f'  {k:6s} ' + ' | '.join(a))
    out.append('  hit / miss medians coi (IS | OOS): ' + ' | '.join(f'{g.coi[g.y == 1].median():.2f} vs {g.coi[g.y == 0].median():.2f}' for _, g in R.groupby('oos')))
    out.append('\n(b) buy the next open (squeeze_entry3 grid), median IS | OOS (n)')
    pools = [T.loc[R.index].assign(univ='all')]
    for k in ('coi', 'combo'):
        if k in R: pools.append(T.loc[R.index[(R[k] >= R.loc[isr, k].quantile(2 / 3)).values]].assign(univ=f'{k} top third'))
    S = E3.simulate(pd.concat(pools), Q, FE, SPL); S['oos'] = S.d >= F.IS_END
    for key, g in S.groupby(['time', 'stop', 'target']):
        out.append(f'  time {key[0]:2d} stop -{key[1]:.0%} target {f"+{key[2]:.0%}" if key[2] else "none":5s} ' + '  '.join(
            f'{u}: {h.r[~h.oos].median():+6.1%} | {h.r[h.oos].median():+6.1%} (n {(~h.oos).sum()}/{h.oos.sum()})' for u, h in g.groupby('univ')))
    for u, h in S[(S.time == 10) & (S.stop == .25) & (S.target == .3)].groupby('univ'):
        for nm, z in (('IS', h[~h.oos]), ('OOS', h[h.oos])): out.append(f'  {u} time 10 stop -25% target +30% ' + F.line(nm, F.stats(z)))
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
