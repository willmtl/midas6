# Idea 98: score hedges by when the money arrives relative to the live stack's drawdown troughs.
# Stack: live variant (stack_iter_check "A+3D take 4x, wait") daily all-in equity from stack_wf dumps (2020-03 -> 2026-12).
# Hedges, each sized to the same monthly budget (0.3% of stack equity at the roll), rolled on the first session of each month:
#   QQQ 95% put ~35 DTE, QQQ 95/85 put spread ~35 DTE (real 15:50 chains, buy at ask, mark at mid, sell at bid),
#   and as unfunded references GLD and TLT longs sized at 10% of equity.
# Episodes: stack drawdowns deeper than 5%. For each: hedge P&L peak -> trough (paid in time), at the trough as cash you
# could raise (bid), and trough -> recovery (late). Compare with what each hedge adds to calendar-month P&L.
import glob, numpy as np, pandas as pd
STORE = '/workspace/C--workspace-rotation/.claude-deck/vwt/.rotation-cache/chain_1550/QQQ'
E = pd.read_csv('stack_iter_check.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
fs = sorted(glob.glob(f'{STORE}/20??.parquet')) + [sorted(glob.glob(f'{STORE}/2026_*.parquet'))[-1]]
C = pd.concat([pd.read_parquet(f) for f in fs])
C = C[C.right.astype(str).str.upper().str[0] == 'P'].copy()
C['date'] = pd.to_datetime(C.date); C['expiration'] = pd.to_datetime(C.expiration)
C[['strike', 'bid', 'ask']] = C[['strike', 'bid', 'ask']].astype(float)
C = C[(C.bid > 0) & (C.ask > C.bid)]
C = C.set_index(['date', 'expiration', 'strike']).sort_index()
Y = pd.read_parquet('yf.parquet'); px = pd.DataFrame({k: Y[k]['Close'] for k in ('QQQ', 'GLD', 'TLT')})
days = E.index.intersection(C.index.get_level_values(0).unique())
E = E.reindex(days); S = px.QQQ.reindex(days)
first = pd.Series(days, days).groupby(days.to_period('M')).first().values

def quote(d, x, k):
    try:
        r = C.loc[(d, x, k)]; return float(r.bid), float(r.ask)
    except KeyError:
        return None

def run(spread):
    pnl = pd.Series(0.0, days); mark = pd.Series(0.0, days); pos = None; held = 0.0
    for d in days:
        if pos is not None:
            q = [quote(d, pos['x'], k) for k in pos['k']]
            if d in first or d >= pos['x'] or any(v is None for v in q):
                if d >= pos['x'] or any(v is None for v in q):   # expiry or missing quote: settle at intrinsic
                    val = sum(s * max(k - S[d], 0) for s, k in zip(pos['s'], pos['k'])) * 100 * pos['n']
                else:   # roll: sell long at bid, buy back short at ask
                    val = sum((v[0] if s > 0 else v[1]) * s for s, v in zip(pos['s'], q)) * 100 * pos['n']
                pnl[d] += val - held; held = 0.0; pos = None
            else:
                val = sum(s * (v[0] + v[1]) / 2 for s, v in zip(pos['s'], q)) * 100 * pos['n']
                pnl[d] += val - held; held = val
        if d in first and pos is None:
            ch = C.loc[d]; xs = ch.index.get_level_values(0).unique()
            x = xs[np.argmin(np.abs((xs - d).days - 35))]
            ks = ch.loc[x].index.values
            k1 = ks[np.argmin(np.abs(ks - .95 * S[d]))]; k2 = ks[np.argmin(np.abs(ks - .85 * S[d]))]
            legs = ([k1, k2], [1, -1]) if spread else ([k1], [1])
            q = [quote(d, x, k) for k in legs[0]]
            if any(v is None for v in q): continue
            cost = sum((v[1] if s > 0 else v[0]) * s for s, v in zip(legs[1], q)) * 100
            if cost <= 0: continue
            n = .003 * E[d] / cost
            mid = sum(s * (v[0] + v[1]) / 2 for s, v in zip(legs[1], q)) * 100 * n
            pnl[d] -= cost * n; pnl[d] += mid; held = mid   # pay the ask, mark at mid
            pos = dict(x=x, k=legs[0], s=legs[1], n=n)
    return pnl

H = {'QQQ 95% put': run(False), 'QQQ 95/85 put spread': run(True)}
for k in ('GLD', 'TLT'):
    r = px[k].reindex(days).pct_change().fillna(0); H[f'{k} long 10% (unfunded)'] = .1 * E.shift(1).fillna(E.iloc[0]) * r
# drawdown episodes
peak = E.cummax(); dd = E / peak - 1
eps, i = [], 0
while i < len(days):
    if dd.iloc[i] < -.05:
        p = E.iloc[:i].idxmax() if i else days[0]; j = i
        while j < len(days) and E.iloc[j] < peak.iloc[i]: j += 1
        seg = E.loc[p:days[min(j, len(days) - 1)]]; t = seg.idxmin()
        eps.append((p, t, days[min(j, len(days) - 1)], dd.loc[t])); i = j + 1
    else:
        i += 1
pd.set_option('display.width', 220)
print('episodes (peak, trough, recovered, depth):')
for e in eps: print(f"  {e[0].date()} {e[1].date()} {e[2].date()} {e[3]*100:.1f}%")
rows = []
for name, h in H.items():
    for p, t, r, depth in eps:
        loss = E[t] - E[p]
        before = h.loc[p:t].iloc[1:].sum(); after = h.loc[t:r].iloc[1:].sum()
        rows.append(dict(hedge=name, peak=p.date(), trough=t.date(), depth=round(depth * 100, 1), IS=p < pd.Timestamp('2024-01-01'),
                         to_trough_pct_of_loss=round(-before / loss * 100, 1), after_trough_pct_of_loss=round(-after / loss * 100, 1)))
R = pd.DataFrame(rows)
print(R.to_string(index=False))
print('\nsummary: median share of the drawdown loss paid back by the trough / after the trough; monthly view')
for name, h in H.items():
    g = R[R.hedge == name]; m = h.groupby(days.to_period('M')).sum(); em = E.groupby(days.to_period('M')).last().diff()
    worst = em.nsmallest(8).index
    for lab, gg in (('IS', g[g.IS]), ('OOS', g[~g.IS])):
        print(f"  {name:26s} {lab}: episodes {len(gg)}, by trough median {gg.to_trough_pct_of_loss.median():+.1f}% (worst ep {gg.to_trough_pct_of_loss.min():+.1f}%), after median {gg.after_trough_pct_of_loss.median():+.1f}%")
    print(f"  {name:26s} total P&L {h.sum()/1e3:+.1f}k; in the 8 worst stack months it adds {m.reindex(worst).sum()/-em.reindex(worst).sum()*100:+.1f}% of their loss")
