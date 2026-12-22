# Early assignment and RSI-leg timing for the final covered-call rule (swing_cc_assign.py, bid >= 0.8%).
# Early assignment: an ex-dividend date after the sale and on/before expiry, with the call ITM at the close before it,
# is booked as assigned that close (conservative: any dividend > 0): shares go at the strike, the trade ends there.
# RSI timing: calls of the RSI > 78 leg alone (cash shortcut pnl), by sale hour and by session number in the trade.
import pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_assign import G, FR, base, oos, combined, settle
from engine.experiments.swing_wheel.swing_cc_intraday import CAL, run
def exdiv(t):
    try: return pd.to_datetime(D.dividends(t).ex_dividend_date).sort_values()
    except Exception: return pd.Series(dtype='datetime64[ns]')
r, hit = base.copy(), []
for i, (f, dc, en) in FR.items():
    x = G.loc[i]; c = combined(x, f, dc, en, prem=.008); xd = exdiv(x.t); got = 0
    r[i] = settle(x, c, en, 'buyback')[0]
    for z in c:
        d0 = z[0].tz_localize(None).normalize()
        for e in xd[(xd > d0) & (xd <= min(z[5], x.d_out))]:
            prev = CAL[CAL.get_loc(CAL[CAL >= e][0]) - 1]
            if dc.asof(prev) > z[6]: hit.append((x.t, prev.date(), z[6])); r[i] = got + (z[6] + z[7]) / en - 1
        got += z[1]
print('ex-div inside a call window, ITM the close before:', hit)
for m, lbl in ((~oos, 'IS'), (oos, 'OOS')):
    print(f"{lbl}: sum after early assignment {(r[m] - base[m]).sum() * 100:+.1f} big {(r[m] >= .15).mean() * 100:.0f}%")
rows = []
for i, (f, dc, en) in FR.items():
    x = G.loc[i]
    for z in run(x, f, dc, en, lambda f: f.rsi > 78):
        rows.append((z[0].hour, CAL.get_loc(z[0].tz_localize(None).normalize()) - CAL.get_loc(x.d_in), z[1], z[2]))
z = pd.DataFrame(rows, columns=['hour', 'day', 'pnl', 'worthless'])
for k in ('hour', 'day'):
    g = z.assign(day=z.day.clip(upper=5)).groupby(k).agg(n=('pnl', 'size'), sum=('pnl', 'sum'), worst=('pnl', 'min'), worthless=('worthless', 'mean'))
    print(f"RSI>78 leg by sale {k} (day 5 = 5+):\n" + (g.assign(sum=g['sum'] * 100, worst=g.worst * 100, worthless=g.worthless * 100).round(1)).to_string())
