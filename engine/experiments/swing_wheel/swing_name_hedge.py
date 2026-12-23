# Hedge the biggest single-company exposure. While a 4% day pullback10 slot is open it is the stack's largest single name
# (6% slot vs <= ~9% x QQQ notional look-through of QQQ's top holding), and its losses are idiosyncratic (see the .md).
# Per trade: at 15:50 on d_in buy a 95/85 put spread on the name, one spread per 100 shares of the position (long at the
# ask, short at the bid), first expiration >= d_in + 30 days; sell it at 15:50 on d_out (long at the bid, short at the ask).
# Alternative: the same premium dollars in a QQQ 95/85 put spread, first QQQ expiration >= d_in + 30. P&L in pt of position.
# Scored overall, on name-gap trades (a <= -5% open gap during the hold) and on broad selloffs (QQQ <= -5% over the hold).
# Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.swing_wheel.swing_name_hedge fetch` (serial ThetaData).
# Output: engine/reports/swing_name_hedge.txt, rows in engine/reports/swing_name_hedge_rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_fetch import G, CAL, expirations
NY, LO, HI = 'America/New_York', .95, .85
def exp_after(t, d, days=30):
    ex = pd.to_datetime(expirations(t).expiration).drop_duplicates().sort_values()
    e = ex[(ex >= d + pd.Timedelta(days=days)) & (ex.dt.weekday == 4)]   # Fridays: some listed QQQ Wednesdays have no quotes
    return e.iloc[0] if len(e) else None
def puts(t, d, e):
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    return q[(q.right == 'P') & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min'))].set_index('strike')
def spot(t, d):
    b = D.bars_5m(t, str(d.date()))
    return b.open.iloc[-2] if len(b) >= 2 else np.nan
def plan():
    out = []
    for i, x in G.iterrows():
        if x.d_out <= x.d_in: continue
        out.append((i, x, exp_after(x.t, x.d_in), exp_after('QQQ', x.d_in)))
    return out
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    P = plan(); print('legs', len(P), flush=True)
    for n, (i, x, e, eq) in enumerate(P):
        for t, ee in ((x.t, e), ('QQQ', eq)):
            if ee is None: continue
            for d in (x.d_in, min(x.d_out, CAL[CAL <= ee][-1])):
                try: puts(t, d, ee); spot(t, d)
                except Exception as err: print('skip', t, d.date(), err, flush=True)
        if n % 10 == 0: print(n, x.t, x.d_in.date(), flush=True)
    print('done'); sys.exit()
def spread(t, e, d0, d1):
    """(debit, exit value, spot0) per share of underlying for the 95/85 put spread; None when quotes are missing."""
    d1 = min(d1, CAL[CAL <= e][-1])                       # held past expiry: value at the last session (intrinsic)
    q0, q1, s0 = puts(t, d0, e), puts(t, d1, e), spot(t, d0)
    if q0 is None or q1 is None or not np.isfinite(s0): return None
    q0 = q0[(q0.ask > 0) & (q0.bid >= 0)]
    if not len(q0): return None
    kl = q0.index[np.abs(q0.index - s0 * LO).argmin()]; ks = q0.index[np.abs(q0.index - s0 * HI).argmin()]
    if ks >= kl or kl not in q1.index or ks not in q1.index: return None
    debit = q0.ask[kl] - q0.bid[ks]
    if not debit > 0: return None
    return debit, max(q1.bid[kl] - q1.ask[ks], 0), s0
q = D.bars('QQQ', '2019-01-01')
rows, miss = [], 0
for i, x, e, eq in plan():
    try:
        a, b = spread(x.t, e, x.d_in, x.d_out) if e is not None else None, spread('QQQ', eq, x.d_in, x.d_out) if eq is not None else None
        if a is None or b is None: miss += 1; continue
        (dn, vn, sn), (dq, vq, sq) = a, b
        cost = dn / sn                                     # premium in pt of position (1 spread per 100 shares)
        nq = dn / dq                                       # QQQ spreads bought with the same dollars, per name spread
        bb = D.bars(x.t, '2019-01-01').loc[x.d_in:x.d_out]; qq = q.loc[x.d_in:x.d_out]
        rows.append(dict(t=x.t, d_in=x.d_in, r=x.r, cost=cost, name=(vn - dn) / sn, qqq=nq * (vq - dq) / sn,
                         rq=qq.close.iloc[-1] / qq.open.iloc[0] - 1, gap=(bb.open / bb.close.shift()).iloc[1:].min() - 1))
    except Exception as err: print('skip', x.t, x.d_in.date(), err, file=sys.stderr, flush=True)
R = pd.DataFrame(rows); R['oos'] = R.d_in >= '2024-01-01'
R.to_csv('engine/reports/swing_name_hedge_rows.csv.tmp', index=False); os.replace('engine/reports/swing_name_hedge_rows.csv.tmp', 'engine/reports/swing_name_hedge_rows.csv')
out = [f'trades {len(G)}, priced {len(R)}, missing {miss}; premium avg {R.cost.mean():.2%} of position (median {R.cost.median():.2%}). P&L in pt of position']
for lab, m in (('all', R.index == R.index), ('name gap <= -5%', R.gap <= -.05), ('QQQ hold <= -5%', R.rq <= -.05),
               ('worst 10% trades', R.r <= R.r.quantile(.1)), ('rest', (R.gap > -.05) & (R.rq > -.05))):
    g = R[m]
    if not len(g): out.append(f'{lab}: none'); continue
    out.append(f'\n{lab}: n {len(g)} (IS {(~g.oos).sum()} OOS {g.oos.sum()})  trade r mean {g.r.mean():+.2%}')
    for c in ('name', 'qqq'):
        v = g[c] * 100; top = v.nlargest(max(1, len(v) // 10)).sum()
        out.append(f'  {c:4s} hedge sum {v.sum():+7.2f} IS {v[~g.oos].sum():+7.2f} OOS {v[g.oos].sum():+7.2f} | median {v.median():+.2f} '
                   f'win {(v > 0).mean():.0%} | top10% {top:+.2f} ex-top10% {v.sum() - top:+.2f} | best {v.max():+.2f}')
for c in ('r', 'name', 'qqq'):
    h = R.r + (R[c] if c != 'r' else 0)
    out.append(f'\nhedged with {c:4s}: mean {h.mean():+.2%} worst {h.min():+.2%} 5th pct {h.quantile(.05):+.2%} 10th {h.quantile(.1):+.2%} '
               f'| IS mean {h[~R.oos].mean():+.2%} OOS mean {h[R.oos].mean():+.2%}')
print('\n'.join(out)); open('engine/reports/swing_name_hedge.txt', 'w').write('\n'.join(out) + '\n')
