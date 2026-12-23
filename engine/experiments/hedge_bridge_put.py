# Temporary bridge put when the monthly QQQ hedge (H: 2%/8% OTM put spread) can't fill. On each historical H open day d,
# suppose the spread order doesn't fill for k sessions. Missed = what the spread bought at d (ask long / bid short, 15:50)
# would have gained by d+k (marked at mid). Bridge = a put at the H long strike, first expiration >= d+k, bought at the
# ask on d and sold at the bid on d+k, same contracts. Both as % of the hedge notional (contracts x 100 x spot).
# The real fill-failure days are unknown (no live order log): every H day is used, so this is the bridge's cost and
# cover conditional on a failure, not how often it happens. Cached 15:50 chains only (no fetch).
# Output: engine/reports/hedge_bridge_put.txt
import glob, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l4.common import line
def year(y):
    f = sorted(glob.glob(f'engine/.cache/chain_1550/QQQ/{y}*.parquet'))[-1]
    q = pd.read_parquet(f); q = q[q.right == 'P']
    return {d: g.set_index(['expiration', 'strike']) for d, g in q.groupby('date')}
Q = {}
for y in range(2020, 2027): Q.update(year(y))
Q = {pd.Timestamp(k): v for k, v in Q.items()}
S = D.bars('QQQ').close
CAL = pd.DatetimeIndex(sorted(Q))
O = pd.read_parquet('engine/.cache/studies/stack_orders.parquet')
H = O[(O.sleeve == 'H') & (O.kind == 'open')]
rows = []
for d, g in H.groupby('d'):
    d = pd.Timestamp(d); lo, sh = g[g.side == 1].iloc[0], g[g.side == -1].iloc[0]
    if d not in CAL: continue
    i = CAL.get_loc(d); q0 = Q[d]; X = pd.Timestamp(lo.X)
    try: cost = q0.ask[(X, lo.K)] - q0.bid[(X, sh.K)]
    except KeyError: continue
    for k in (1, 2, 3, 5):
        if i + k >= len(CAL): continue
        d2 = CAL[i + k]
        if d2 >= X: continue
        q2 = Q[d2]; mid = lambda K: (q2.bid[(X, K)] + q2.ask[(X, K)]) / 2
        try: missed = mid(lo.K) - mid(sh.K) - cost
        except KeyError: continue
        ex = sorted(e for e in {e for e, _ in q0.index} if pd.Timestamp(e) >= d2)
        br = np.nan
        for e in ex[:3]:
            try: br = q2.bid[(e, lo.K)] - q0.ask[(e, lo.K)]; bc = q0.ask[(e, lo.K)]; break
            except KeyError: continue
        if not np.isfinite(br): continue
        s0 = S.asof(d)
        rows.append(dict(d=d, k=k, qqq=S.asof(d2) / s0 - 1, missed=missed / s0 * 1e4, bridge=br / s0 * 1e4,
                         bcost=bc / s0 * 1e4, hcost=cost / s0 * 1e4))
R = pd.DataFrame(rows)
out = [f'H open days {H.d.nunique()}, priced {R.d.nunique()}; bp of hedge notional (contracts x 100 x spot)']
for k, g in R.groupby('k'):
    g = g.set_index('d')
    out.append(f'\n== fill delayed {k} session(s): bridge put cost avg {g.bcost.mean():.0f} bp, H spread cost avg {g.hcost.mean():.0f} bp')
    out.append(line('missed H gain (fill at d)', g.missed))
    out.append(line('bridge put P&L', g.bridge))
    out.append(line('bridge - missed (tracking)', g.bridge - g.missed))
    dn = g[g.qqq <= -.02]
    out.append(line(f'QQQ <= -2% in window (n{len(dn)}): missed', dn.missed))
    out.append(line(f'QQQ <= -2% in window: bridge', dn.bridge))
    out.append(f'  worst QQQ window {g.qqq.min():+.1%}: missed {g.missed[g.qqq.idxmin()]:+.0f} bridge {g.bridge[g.qqq.idxmin()]:+.0f} bp')
print('\n'.join(out)); open('engine/reports/hedge_bridge_put.txt', 'w').write('\n'.join(out) + '\n')
