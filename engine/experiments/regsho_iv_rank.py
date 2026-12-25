"""Implied volatility and IV rank on the Reg SHO events of regsho_short_borrow (long puts, call hedge): do the options pay
when IV is low against the name's own history?
Daily ATM IV from the EOD chain (engine.data.chain_eod): expiration nearest 30 days (20-60), strike where |call mid - put mid|
is smallest, spot from put-call parity (K + C - P, so splits and stale stock bars do not matter), IV = mean of the call and
put Black-Scholes IVs. IV at entry = the join day close (known before the next-open entry). IV rank = percentile of that IV
among the prior 252 sessions (>= 60 days of history). IV/RV = entry IV over the 20-day realized vol of the parity spot.
  deck-stack exec backend -- timeout 3h env THETA_DIRECT=1 THREADS=1 python -W ignore -m engine.experiments.regsho_iv_rank"""
import numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol

R30 = pd.read_csv('engine/reports/regsho_short_borrow_rows.csv', parse_dates=['d', 'd0'])
R45 = pd.read_csv('engine/reports/regsho_short_borrow_dte45_rows.csv', parse_dates=['d', 'd0'])
EV = R30.dropna(subset=['put1.00'])[['t', 'd']].drop_duplicates()

def daily_iv(t, years):
    c = pd.concat([D.chain_eod(t, y) for y in years])
    c = c[(c.bid > 0) & (c.ask >= c.bid)].assign(mid=lambda x: (x.bid + x.ask) / 2, dte=lambda x: (x.expiration - x.date).dt.days)
    c = c[c.dte.between(20, 60)]
    c = c[c.expiration == c.date.map(c.assign(g=(c.dte - 30).abs()).sort_values('g').groupby('date').expiration.first())]
    w = c.pivot_table(index=['date', 'strike'], columns='right', values='mid', aggfunc='last').dropna()
    w.columns = [str(x)[0].upper() for x in w.columns]
    w = w.assign(g=(w.C - w.P).abs()).sort_values('g').groupby(level='date').head(1).reset_index().set_index('date').sort_index()
    T = c.groupby('date').dte.first().reindex(w.index) / 365
    S = w.strike + w.C - w.P
    iv = (implied_vol(w.C, S, w.strike, T, 'C', hi=20) + implied_vol(w.P, S, w.strike, T, 'P', hi=20)) / 2
    return pd.DataFrame({'iv': iv, 'S': S}, index=w.index)

rows = []
for x in EV.itertuples():
    try: v = daily_iv(x.t, sorted({x.d.year - 1, x.d.year}))
    except Exception as e: print('skip', x.t, x.d.date(), type(e).__name__, e, flush=True); continue
    v = v[v.index <= x.d].dropna()
    if not len(v) or v.index[-1] < x.d - pd.Timedelta(days=4): print('no iv', x.t, x.d.date(), flush=True); continue
    iv0, hist = v.iv.iloc[-1], v.iv.iloc[-253:-1]
    rv = np.log(v.S).diff().iloc[-20:].std() * np.sqrt(252)
    rows.append(dict(t=x.t, d=x.d, iv=iv0, ivr=(hist < iv0).mean() if len(hist) >= 60 else np.nan, nhist=len(hist), rv=rv))
    print(x.t, x.d.date(), f'iv {iv0:.2f} rank {rows[-1]["ivr"]:.2f} rv {rv:.2f}', flush=True)
V = pd.DataFrame(rows); V['ivrv'] = V.iv / V.rv
V.to_csv('engine/reports/regsho_iv_rank_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 3: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):3d} med {r.median() * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% {r.sort_values().iloc[:-top].mean() * 100:+6.1f} '
            f'worst {r.min() * 100:+5.0f} best {r.max() * 100:+4.0f}')
out = [f'events with long-put quotes {len(EV)}, IV found {len(V)}, IV rank (>= 60 days history) {V.ivr.notna().sum()}',
       f'entry IV median {V.iv.median():.0%} (p10 {V.iv.quantile(.1):.0%}, p90 {V.iv.quantile(.9):.0%}); IV rank median {V.ivr.median():.2f}; '
       f'20-day realized vol median {V.rv.median():.0%}; IV/RV median {V.ivrv.median():.2f} (IV below RV in {(V.ivrv < 1).mean():.0%})']
for name, R, cols in [('30-day', R30, ['plain', 'put1.00', 'put0.90', 'call1.15', 'call1.25', 'call1.40']),
                      ('45-day', R45, ['plain', 'put1.00', 'put0.90', 'call1.10', 'call1.15', 'call1.25'])]:
    M = R.merge(V, on=['t', 'd']); M['oos'] = M.d >= '2024-01-01'
    for f, cut in [('ivr', .5), ('ivrv', 1.0)]:
        out.append(f'\n{name} options, split by {"IV rank" if f == "ivr" else "IV/RV"} at {cut} (low / high):')
        for c in cols:
            if c not in M: continue
            m = M.dropna(subset=[c, f]); lo, hi = m[m[f] < cut], m[m[f] >= cut]
            out += [f'  {c:9s} low  {st(lo[c])}', f'  {"":9s} high {st(hi[c])}',
                    f'  {"":9s} low IS / OOS med {lo[c][~lo.oos].median() * 100:+.1f} (n {(~lo.oos).sum()}) / {lo[c][lo.oos].median() * 100:+.1f} (n {lo.oos.sum()})']
print('\n'.join(out)); open('engine/reports/regsho_iv_rank.txt', 'w').write('\n'.join(out) + '\n')
