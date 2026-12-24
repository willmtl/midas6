"""Put debit spread after an intraday news-halt reopening (halt_resume.py: up reopenings fade, down ones keep falling,
IS and OOS). Events: kind 'news' rows of halt_resume_rows with |reopen move| 5-50%, pre-halt price >= $3.
Entry at the first 5m mark >= 10 minutes after the resumption trade time (the reopen bar is where the move is seen):
long put nearest spot at the ask, short put nearest spot x 0.90 at the bid, first expiration >= 5 calendar days out.
Exit 15:50 the same session: long at the bid, short at the ask. ThetaData 5m chains, serial.
Compared with the share move from the same entry mark to the 15:55 bar close (short stock, no borrow cost).
  deck-stack exec backend -- timeout 3h env THREADS=1 PYTHONPATH=/app python -W ignore engine/experiments/halt_resume_opt.py"""
import sys, numpy as np, pandas as pd
from engine import data as D
NY = 'America/New_York'
X = pd.read_parquet('engine/.cache/halt_resume_rows.parquet')
X = X[(X.kind == 'news') & (X.pre >= 3)].copy()
X['m'] = X.re / X.pre - 1
X = X[X.m.abs().between(.05, .5)]
H = pd.read_parquet('engine/.cache/halts_all.parquet')
H = H[H.code.isin(['T1', 'T2', 'T3', 'T12']) & (H.hd == H.rd) & (H.ht >= '09:35:00')]
H['d'] = pd.to_datetime(H.hd, format='%m/%d/%Y')
X = X.merge(H.sort_values('ht').drop_duplicates(['tk', 'd'])[['tk', 'd', 'rt']], on=['tk', 'd'])
def expirations(t):
    def build():
        x = D._theta_call(lambda c: c.option_list_expirations(symbol=t).to_pandas(), t)
        return pd.DataFrame({'expiration': pd.Series(dtype=str)}) if x is None else x
    return D._cached(f'expirations/{t}', build)
rows, miss = [], []
for x in X.sort_values('d').itertuples():
    try:
        t0 = (pd.Timestamp(f'{x.d:%Y-%m-%d} {x.rt}') + pd.Timedelta('10min')).ceil('5min').tz_localize(NY)
        t1 = pd.Timestamp(x.d).tz_localize(NY) + pd.Timedelta('15h50min')
        if t0 > t1 - pd.Timedelta('30min'): continue
        ex = pd.to_datetime(expirations(x.tk).expiration).drop_duplicates().sort_values()
        ex = ex[ex >= x.d + pd.Timedelta(days=5)]
        if not len(ex): miss.append((x.tk, x.d.date(), 'no expiration')); continue
        b = D.bars_5m(x.tk, f'{x.d:%Y-%m-%d}')
        if t0 not in b.index: miss.append((x.tk, x.d.date(), 'no bar')); continue
        s0 = b.open[t0]
        q = D.chain_5m(x.tk, f'{x.d:%Y-%m-%d}', f'{ex.iloc[0]:%Y-%m-%d}')
        if q is None or not len(q): miss.append((x.tk, x.d.date(), 'no chain')); continue
        q = q[q.right == 'P']
        q0, q1 = q[q.timestamp == t0].set_index('strike'), q[q.timestamp == t1].set_index('strike')
        q0 = q0[(q0.ask > 0) & (q0.bid >= 0)]
        if len(q0) < 2: miss.append((x.tk, x.d.date(), 'no quotes')); continue
        kl = q0.index[np.abs(q0.index - s0).argmin()]; qs = q0[q0.index < kl]
        if not len(qs): miss.append((x.tk, x.d.date(), 'one strike')); continue
        ks = qs.index[np.abs(qs.index - s0 * .9).argmin()]
        debit = q0.ask[kl] - q0.bid[ks]
        if not debit > 0 or kl not in q1.index or ks not in q1.index: miss.append((x.tk, x.d.date(), 'quote gap')); continue
        val = q1.bid[kl] - q1.ask[ks]
        rows.append(dict(tk=x.tk, d=x.d, up=x.m > 0, m=x.m, debit=debit / s0, width=(kl - ks) / s0,
                         mid_spread=((q0.ask[kl] - q0.bid[kl]) + (q0.ask[ks] - q0.bid[ks])) / s0,
                         opt=val / debit - 1, stk=1 - b.close.iloc[-1] / s0))
    except Exception as err: print('skip', x.tk, x.d.date(), str(err)[:80], file=sys.stderr, flush=True)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/halt_resume_opt_rows.csv', index=False)
def st(r):
    if len(r) < 5: return f'n {len(r)}'
    top = r.nlargest(max(1, len(r) // 20)).sum()
    return (f'n {len(r):3d} mean {r.mean() * 100:+6.1f} med {r.median() * 100:+6.1f} win {(r > 0).mean():.0%} '
            f'sum ex-top5% {(r.sum() - top) * 100:+7.1f} worst {r.min() * 100:+.0f} best {r.max() * 100:+.0f}')
out = [f'news-halt events {len(X)}, priced {len(R)}; missing {pd.Series([m[2] for m in miss]).value_counts().to_dict()}',
       'opt = put spread P&L in % of debit; stk = short stock entry mark -> 15:55 close, % of spot. columns: all | IS | OOS']
for up, g in R.groupby('up'):
    out.append(f'\n== reopen move {"up (fade)" if up else "down (continue)"}: debit avg {g.debit.mean() * 100:.1f}% of spot, '
               f'width {g.width.mean() * 100:.1f}%, entry bid-ask both legs {g.mid_spread.mean() * 100:.1f}% of spot')
    for c in ('opt', 'stk'):
        out.append(f'  {c}  {st(g[c])} | {st(g[c][~g.oos])} | {st(g[c][g.oos])}')
print('\n'.join(out))
open('engine/reports/halt_resume_opt.txt', 'w').write('\n'.join(out) + '\n')
