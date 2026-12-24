# Keep some upside after the +20% swing target: on each 4% day pullback10 trade that exits at the target (r >= 19.9%),
# spend f = 10% of the realized gain on a call spread at 15:50 on the exit day (long strike nearest spot at the ask,
# short strike nearest spot x (1 + w) at the bid; w = None is a bare long call), first expiration >= exit day + dte
# calendar days, sold at 15:50 on the last session <= expiration (long at the bid, short at the ask).
# Compared with the current exit (0) and with keeping stock instead: the same dollars (budget) or the spread's entry
# net delta in shares, both held to the same session. P&L in points of the trade's position.
# Fetch: `timeout 3h env THREADS=1 python -m engine.experiments.swing_wheel.swing_target_upside fetch` (serial ThetaData).
# Output: engine/reports/swing_target_upside.txt, rows in engine/reports/swing_target_upside_rows.csv
import os, sys, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_fetch import G, CAL, expirations
NY, F = 'America/New_York', 0.10
TG = G[G.r >= 0.199]
def plan():
    out = []
    for i, x in TG.iterrows():
        ex = pd.to_datetime(expirations(x.t).expiration).drop_duplicates().sort_values()
        for dte in (30, 60):
            e = ex[ex >= x.d_out + pd.Timedelta(days=dte)]
            if not len(e): continue
            e = e.iloc[0]; d2 = CAL[CAL <= e]
            if not len(d2) or d2[-1] <= x.d_out: continue
            out.append((i, x, dte, e, d2[-1]))
    return out
def calls(t, d, e):
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    return q[(q.right == 'C') & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min'))].set_index('strike')
def spot(t, d):
    b = D.bars_5m(t, str(d.date()))
    return b.open.iloc[-2] if len(b) >= 2 else np.nan   # 15:50 bar open
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    P = plan(); print('trades', len(TG), 'legs', len(P), flush=True)
    for n, (i, x, dte, e, d2) in enumerate(P):
        for d in (x.d_out, d2):
            try: calls(x.t, d, e); spot(x.t, d)
            except Exception as err: print('skip', x.t, d.date(), err, flush=True)
        if n % 20 == 0: print(n, x.t, x.d_out.date(), e.date(), flush=True)
    print('done'); sys.exit()
adj = lambda t, d: D.bars(t).close.asof(d)
rows, miss = [], []
for i, x, dte, e, d2 in plan():
    try:
        q0, q1, s0, s1 = calls(x.t, x.d_out, e), calls(x.t, d2, e), spot(x.t, x.d_out), spot(x.t, d2)
        if q0 is None or q1 is None or not np.isfinite(s0 * s1): miss.append((x.t, x.d_out.date(), dte)); continue
        q0 = q0[q0.ask > 0]; kl = q0.index[np.abs(q0.index - s0).argmin()]
        T = (e - x.d_out).days / 365
        dl = lambda k: float(bs_delta(s0, k, T, implied_vol((q0.bid[k] + q0.ask[k]) / 2, s0, k, T, 'C'), 'C'))
        sret = adj(x.t, d2) / adj(x.t, x.d_out) - 1   # adjusted closes: splits inside the hold
        b = F * x.r
        for w in (None, .10, .20):
            if w is None: ks, debit, nd = None, q0.ask[kl], dl(kl)
            else:
                qs = q0[(q0.index > kl) & (q0.bid > 0)]
                if not len(qs): continue
                ks = qs.index[np.abs(qs.index - s0 * (1 + w)).argmin()]
                debit, nd = q0.ask[kl] - q0.bid[ks], dl(kl) - dl(ks)
            if not debit > 0: continue
            if kl not in q1.index or (ks is not None and ks not in q1.index): miss.append((x.t, x.d_out.date(), dte)); continue
            val = q1.bid[kl] - (0 if ks is None else q1.ask[ks])
            n = b / debit   # contracts per unit of position (entry price units)
            rows.append(dict(t=x.t, d_out=x.d_out, dte=dte, w=w, r=x.r, b=b, debit=debit / s0, opt=n * val - b,
                             stk_b=b * sret, stk_d=n * nd * s0 * sret, nd=nd, sret=sret))
    except Exception as err: print('skip', x.t, x.d_out.date(), err, file=sys.stderr, flush=True)
R = pd.DataFrame(rows); R['oos'] = R.d_out >= '2024-01-01'; R['w'] = R.w.fillna(0)
R.to_csv('engine/reports/swing_target_upside_rows.csv.tmp', index=False)
os.replace('engine/reports/swing_target_upside_rows.csv.tmp', 'engine/reports/swing_target_upside_rows.csv')
out = [f'target trades {len(TG)}, missing quote legs {len(set(miss))}, f = {F:.0%} of the realized gain (avg budget {TG.r.mean() * F * 100:.2f} pt)',
       'P&L in pt of position (sum over trades). opt = call spread; stk_b = same dollars in stock; stk_d = entry net delta in shares; current exit = 0']
for (dte, w), g in R.groupby(['dte', 'w']):
    out.append(f'\n== dte {dte} {"long call" if w == 0 else f"spread ATM/+{w:.0%}"}  n {len(g)}, debit avg {g.debit.mean() * 100:.1f}% of spot, net delta {g.nd.mean():.2f}')
    for c in ('opt', 'stk_b', 'stk_d'):
        v = g[c] * 100; top = v.nlargest(max(1, len(v) // 20)).sum()
        h = {o: (g[g.oos == o][c] * 100) for o in (False, True)}
        out.append(f'  {c:6s} sum {v.sum():+6.2f} | IS {h[False].sum():+6.2f} (n{len(h[False])}) OOS {h[True].sum():+6.2f} (n{len(h[True])}) | '
                   f'median {v.median():+.3f} win {(v > 0).mean():.0%} | top5% {top:+.2f} sum ex-top5% {v.sum() - top:+.2f} | worst {v.min():+.2f} best {v.max():+.2f}')
    ex = (g.opt - g.stk_d) * 100
    out.append(f'  opt - stk_d (excess over delta shares) sum {ex.sum():+.2f} IS {ex[~g.oos].sum():+.2f} OOS {ex[g.oos].sum():+.2f} median {ex.median():+.3f}')
out.append(f'\nstock after target exit, held to the 30d leg: median {R[(R.dte == 30) & (R.w == 0)].sret.median():+.2%}, mean {R[(R.dte == 30) & (R.w == 0)].sret.mean():+.2%}')
print('\n'.join(out))
open('engine/reports/swing_target_upside.txt', 'w').write('\n'.join(out) + '\n')
