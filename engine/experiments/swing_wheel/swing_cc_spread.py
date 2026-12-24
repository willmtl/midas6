# Call spread instead of a bare covered call: the rule's sales (swing_cc_intraday.combined, buyback settlement) plus a long
# call bought at the ask at the same time (strike nearest delta dlong), to cap the loss on a gap through the short strike.
# Can it carry a higher short delta? Long leg exit: intrinsic at expiry (15:50 bid when the expiry-day chain is cached),
# or 15:55 bid on the trade's exit day when that comes first. Output: engine/reports/swing_cc_spread.txt
import pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
from engine.experiments.swing_wheel.swing_cc_intraday import combined, q_at, NY
from engine.experiments.swing_wheel.swing_cc_assign import G, FR, base, oos, ask_1550
def bid_at(t, d, e, ts, k):
    q = q_at(t, d, e, ts); q = None if q is None else q[q.strike == k]
    return q.bid.iloc[0] if q is not None and len(q) else None
def long_leg(x, z, dc, en, dlong):
    ts, e, k = z[0], z[5], z[6]; d = ts.tz_localize(None).normalize()
    q = q_at(x.t, d, e, ts); q = q[(q.strike > k) & (q.ask > q.bid)] if q is not None else None
    if q is None or not len(q): return 0
    s = z[6] / (1 + z[4])   # spot at sale (run: strike / spot - 1)
    T = (e + pd.Timedelta('16h') - ts.tz_localize(None)).total_seconds() / 31_536_000
    iv = implied_vol((q.bid + q.ask) / 2, s, q.strike, T, 'C'); q = q.assign(dl=bs_delta(s, q.strike, T, iv, 'C')).dropna(subset=['dl'])
    if not len(q): return 0
    o = q.loc[(q.dl - dlong).abs().idxmin()]
    if e <= x.d_out:
        b = bid_at(x.t, e, e, pd.Timestamp(e).tz_localize(NY) + pd.Timedelta('15h50min'), o.strike) if e < x.d_out else None
        out = b if b is not None else max(0, dc.asof(e) - o.strike)
    else:
        b = bid_at(x.t, x.d_out, e, pd.Timestamp(x.d_out).tz_localize(NY) + pd.Timedelta('15h55min'), o.strike)
        out = b if b is not None else max(0, dc.asof(x.d_out) - o.strike)
    return (out - o.ask) / en
def short_leg(x, z, en):   # = swing_cc_assign.settle(..., 'buyback') per call
    if not z[2] and z[5] < x.d_out and (a := ask_1550(x.t, z[5], z[6])) is not None: return (z[7] - a) / en
    return z[1]
def go(lbl, dlong=None, **kw):
    r, n = base.copy(), pd.Series(0, index=base.index)
    for i, (f, dc, en) in FR.items():
        x = G.loc[i]; c = combined(x, f, dc, en, **kw); n[i] = len(c)
        r[i] += sum(short_leg(x, z, en) + (long_leg(x, z, dc, en, dlong) if dlong else 0) for z in c)
    h = lambda m: f"calls {n[m].sum():3d} sum {(r[m] - base[m]).sum() * 100:+6.1f} big {(base[m] >= .15).mean() * 100:.0f}%->{(r[m] >= .15).mean() * 100:.0f}% worst change {(r[m] - base[m]).min() * 100:+5.1f} best change {(r[m] - base[m]).max() * 100:+5.1f}"
    print(f"{lbl:40s} IS {h(~oos)} | OOS {h(oos)}", flush=True)
if __name__ == '__main__':
    for dt, p in ((.20, .008), (.25, .008), (.25, .010), (.30, .010), (.30, .012), (.35, .012)):
        go(f'bare {dt:.2f}, bid >= {p:.1%}', prem=p, dt=dt)
        for dl in (.05, .10): go(f'spread {dt:.2f}/{dl:.2f}, bid >= {p:.1%}', dl, prem=p, dt=dt)
