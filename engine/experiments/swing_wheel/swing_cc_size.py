# How big must the 2 green 1h bars be? Calls of "2 green + bid >= 0.7%" (earnings windows skipped) split by the 2-bar
# move (close now / close 2 bars before - 1, overnight gap included) and by minimum move.
import pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_intraday import G, FR_build, run, NY, CAL
FR = FR_build()
green = lambda n: lambda f: f[[f'g{k}' for k in range(n)]].all(axis=1)
EARN = {t: pd.to_datetime(D.earnings(t).report_date) for t in G.t.unique() if t not in ('FISV_old', 'XYZ', 'RTN')}
def earn_in(t, ts):   # as swing_cc_robust.py: report date between the sale session and 2 sessions later
    d = ts.tz_localize(None).normalize(); e = CAL[min(CAL.get_loc(d) + 2, len(CAL) - 1)]
    return t in EARN and ((EARN[t] >= d) & (EARN[t] <= e)).any()
rows = []
for i, (f, dc, en) in FR.items():
    mv = (f.c / f.c.shift(2) - 1).set_axis(f.end)
    for z in run(G.loc[i], f, dc, en, green(2), lambda iv, rv, prem: prem >= .007):
        if not earn_in(G.t[i], z[0]): rows.append((z[0], mv.get(z[0]), z[1], z[2], z[3]))
z = pd.DataFrame(rows, columns=['ts', 'move', 'pnl', 'worthless', 'prem']).dropna()
z['oos'] = pd.to_datetime(z.ts, utc=True).dt.tz_convert(NY) >= pd.Timestamp('2024-01-01', tz=NY)
print('2-bar move of the calls: quantiles', (z.move.quantile([.1, .25, .5, .75, .9]) * 100).round(2).to_dict())
z['b'] = pd.cut(z.move, [-1, .005, .01, .02, .03, 1], labels=['<0.5%', '0.5-1%', '1-2%', '2-3%', '>3%'])
for (b, o), g in z.groupby(['b', 'oos'], observed=True):
    print(f"{b:7s} {'OOS' if o else 'IS '} n {len(g):3d} sum {g.pnl.sum() * 100:+6.1f} mean {g.pnl.mean() * 100:+5.2f}% worst {g.pnl.min() * 100:5.1f} worthless {g.worthless.mean() * 100:3.0f}%")
# big bursts (> 3%): does a richer bid pay for the risk?
for lo, hi in ((.007, .01), (.01, .015), (.015, 1)):
    g = z[(z.move > .03) & (z.prem >= lo) & (z.prem < hi)]
    if len(g): print(f"> 3% move, bid {lo:.1%}-{hi:.1%}: n {len(g)} sum {g.pnl.sum() * 100:+.1f} worst {g.pnl.min() * 100:.1f} worthless {g.worthless.mean() * 100:.0f}% OOS n {g.oos.sum()}")
