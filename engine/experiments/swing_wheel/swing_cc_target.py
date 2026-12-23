# One call per 4% day trade instead of 1-2 session calls: sold at the bid at 15:50 on the entry day, strike nearest listed
# at or above entry x (1 + m), first expiration on or after the 21-session time stop; bought back at the ask at 15:55 on
# the trade's exit day (target hit or time stop). The trade itself is unchanged. ThetaData 5m chains (fetched, serial).
# Output: engine/reports/swing_cc_target.txt
import os
import sys, pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_fetch import G, CAL, expirations
NY = 'America/New_York'
def quote(t, d, e, hm, k=None, m=None, entry=None):
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None: return None
    q = q[(q.right == 'C') & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta(hm))]
    if k is None: q = q[(q.strike >= entry * (1 + m)) & (q.bid > 0)].sort_values('strike').head(1)
    else: q = q[q.strike == k]
    return q.iloc[0] if len(q) else None
rows = []
for i, x in G.iterrows():
    try:
        b = D.bars_5m(x.t, str(x.d_in.date())); entry = b.open.iloc[0]
        ex = pd.to_datetime(expirations(x.t).expiration).drop_duplicates().sort_values()
        e = ex[ex >= CAL[min(CAL.get_loc(x.d_in) + 21, len(CAL) - 1)]]
        if not len(e): continue
        e = e.iloc[0]
        for m in (.10, .15, .20, .25):
            s = quote(x.t, x.d_in, e, '15h50min', m=m, entry=entry)
            if s is None: continue
            c = quote(x.t, x.d_out, e, '15h55min', k=s.strike)
            cost = c.ask if c is not None and c.ask > 0 else max(0, D.bars_5m(x.t, str(x.d_out.date())).close.iloc[-1] - s.strike)
            rows.append(dict(i=i, t=x.t, d_in=x.d_in, m=m, r=x.r, k=s.strike / entry - 1, bid=s.bid / entry, cost=cost / entry,
                             dte=(e - x.d_in).days))
    except Exception as err: print('skip', x.t, x.d_in.date(), err, file=sys.stderr, flush=True)
R = pd.DataFrame(rows); R['pnl'] = R.bid - R.cost; R['new'] = R.r + R.pnl; R['oos'] = R.d_in >= '2024-01-01'
_tmp = str('engine/reports/swing_cc_target_rows.csv') + ".tmp"
R.to_csv(_tmp, index=False)
os.replace(_tmp, 'engine/reports/swing_cc_target_rows.csv')
for m, g in R.groupby('m'):
    for o, h in g.groupby('oos'):
        print(f"strike +{m:.0%} {'OOS' if o else 'IS '} n {len(h):3d} sum {h.pnl.sum() * 100:+6.1f} bid avg {h.bid.mean() * 100:.2f}% "
              f"big {(h.r >= .15).mean() * 100:.0f}%->{(h.new >= .15).mean() * 100:.0f}% worst change {h.pnl.min() * 100:+5.1f} "
              f"win {(h.pnl > 0).mean() * 100:.0f}% | target hit: n {(h.r >= .195).sum()} sum {h.pnl[h.r >= .195].sum() * 100:+.1f} "
              f"| other exits sum {h.pnl[h.r < .195].sum() * 100:+.1f} | ex-2020 sum {h.pnl[h.d_in >= '2021'].sum() * 100:+.1f}", flush=True)
