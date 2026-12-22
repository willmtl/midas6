# Where the covered-call rule (0.20, bid >= 0.8%, buyback) loses: every call with its leg, hour, sessions to expiry, bid,
# strike distance and P&L; then the 2-session expiry instead of the nearest. Output: engine/reports/swing_cc_anatomy.txt
import pandas as pd
from engine.experiments.swing_wheel.swing_cc_intraday import combined, CAL
from engine.experiments.swing_wheel.swing_cc_assign import G, FR, oos, go
from engine.experiments.swing_wheel.swing_cc_spread import short_leg
rows = []
for i, (f, dc, en) in FR.items():
    x = G.loc[i]; g = f.set_index('end')
    for z in combined(x, f, dc, en, prem=.008):
        b = g.loc[z[0]]; d = z[0].tz_localize(None).normalize()
        rows.append(dict(t=x.t, ts=z[0], oos=oos[i], leg='rsi' if b.rsi > 78 else 'green', hour=z[0].hour,
                         dte=CAL.get_loc(z[5]) - CAL.get_loc(d), bid=z[3] * 100, otm=z[4] * 100, rsi=b.rsi, day=b.day * 100,
                         up=b.up * 100, pnl=short_leg(x, z, en) * 100))
R = pd.DataFrame(rows); pd.set_option('display.width', 200)
print(R.sort_values('pnl').round(2).to_string(index=False))
for k in ('leg', 'hour', 'dte', 'oos'):
    print(R.groupby(k).pnl.agg(['count', 'sum', 'mean', 'min', lambda s: (s > 0).mean()]).round(2))
print(R.assign(b=pd.cut(R.otm, [0, 2, 3, 4, 6, 99])).groupby('b', observed=True).pnl.agg(['count', 'sum', 'min']).round(2))
print(R.assign(b=pd.cut(R.up, [-99, 0, 5, 10, 15, 99])).groupby('b', observed=True).pnl.agg(['count', 'sum', 'min']).round(2))
go('rule, nearest expiry', physical='buyback', prem=.008)
go('rule, 2-session expiry when listed', physical='buyback', prem=.008, far=True)
