# The combined covered-call rule (swing_cc_intraday.combined): physical settlement instead of the cash shortcut, and
# neighbours of its parameters (bid floor, RSI level, 2 vs 3 green bars). Physical: a call ITM at an expiry before the
# trade's exit day assigns the shares at the strike; the trade ends there (earlier premiums + strike + this bid).
# Buyback: an ITM call is bought back at its 15:50 ask on the expiry day (ThetaData chain fetched for that day).
import pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_intraday import G, FR_build, combined, NY
FR = FR_build()
base = G.r[list(FR)]
oos = G.d_in[list(FR)] >= '2024-01-01'
def ask_1550(t, e, k):
    q = D.chain_5m(t, str(e.date()), str(e.date()))
    q = None if q is None else q[(q.right == 'C') & (q.strike == k) & (q.timestamp == pd.Timestamp(e).tz_localize(NY) + pd.Timedelta('15h50min'))]
    return q.ask.iloc[0] if q is not None and len(q) and q.ask.iloc[0] > 0 else None
def settle(x, calls, en, physical):
    r, got = x.r, 0
    for z in calls:
        itm = not z[2] and z[5] < x.d_out
        if physical == 'assign' and itm: return got + (z[6] + z[7]) / en - 1, True
        if physical == 'buyback' and itm and (a := ask_1550(x.t, z[5], z[6])) is not None: got += (z[7] - a) / en; continue
        got += z[1]
    return r + got, False
def go(lbl, physical=False, **kw):
    r, n, asg = base.copy(), pd.Series(0, index=base.index), 0
    for i, (f, dc, en) in FR.items():
        c = combined(G.loc[i], f, dc, en, **kw); n[i] = len(c)
        r[i], a = settle(G.loc[i], c, en, physical); asg += a
    h = lambda m: f"calls {n[m].sum():3d} sum {(r[m] - base[m]).sum() * 100:+6.1f} big {(base[m] >= .15).mean() * 100:.0f}%->{(r[m] >= .15).mean() * 100:.0f}% worst {r[m].min() * 100:6.1f} worst change {(r[m] - base[m]).min() * 100:+5.1f}"
    print(f"{lbl:42s} IS {h(~oos)} | OOS {h(oos)} | assigned/bought back (n with a quote: see buyback) {asg}", flush=True)
if __name__ == '__main__':
    go('rule, cash shortcut')
    go('rule, physical assignment', physical='assign')
    go('rule, buy back ITM at 15:50 ask on expiry day', physical='buyback')
    for p in (.006, .008): go(f'bid >= {p:.1%}', physical='buyback', prem=p)
    for v in (75, 80, 82, 200): go(f'RSI > {v}' + (' (RSI leg off)' if v == 200 else ''), physical='buyback', rsi=v)
    go('3 green bars', physical='buyback', n=3)
    go('3 green bars, bid >= 0.6%', physical='buyback', n=3, prem=.006)
