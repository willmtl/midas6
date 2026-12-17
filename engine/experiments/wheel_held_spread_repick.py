"""Held-shares bull put 0.10/0.02 x2: strikes re-picked by delta on the 15:30 / 15:45 / 15:55 NBBO (ThetaData chain_5m,
QQQ 5-min spot, BS delta from mid IV) instead of keeping the close-picked strikes. Same expiry, held to expiry and settled
at intrinsic on the expiry close; slip 0.25 of each leg's spread. P&L per share and per year of equity vs the close pick."""
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.wheel_gated_put_check import path, quote, t, bt, sess, S, E0, fs, LOG
from engine.experiments.wheel_overlay_grid import SIT

slip, SL = 0.25, ('15:30', '15:45', '15:55')
g, _ = path(SIT['held no call'] | SIT['call open'], k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=slip)
print(f"backtest (closing quotes): {fs(g)}, {len(LOG)} spreads", flush=True)
pay = lambda ks, kl, sx: -max(ks - sx, 0) + max(kl - sx, 0)
rows = []
for d, xs, ks, kl, size in list(LOG):
    s = t.surface(d, 'P', bt.rate.get(d, 0))
    ex = s[(s.strike == ks) & (s.expiration <= xs)].expiration.max()
    eod = quote(d, 'P', ks, ex, lambda q: q.bid - slip * (q.ask - q.bid)) - quote(d, 'P', kl, ex, lambda q: q.ask + slip * (q.ask - q.bid))
    r = dict(d=d, w=size / E0[d], close=eod + pay(ks, kl, S[xs]), same=0)
    try:
        q, b = data.chain_5m('QQQ', d.date(), pd.Timestamp(ex).date()), data.bars_5m('QQQ', d.date())
    except Exception:
        continue
    px = b.close.copy(); px.index = (px.index + pd.Timedelta(minutes=5)).strftime('%H:%M')
    q = q[(q.right == 'P') & (q.bid > 0) & (q.ask >= q.bid)].assign(slot=lambda z: z.timestamp.dt.strftime('%H:%M'))
    for slot in SL:
        z = q[q.slot == slot]
        if z.empty or slot not in px.index:
            continue
        sp = float(px[slot]); T = ((pd.Timestamp(ex).tz_localize('America/New_York') + pd.Timedelta(hours=16) - z.timestamp).dt.total_seconds() / vol.YEAR_SECONDS).to_numpy()
        rr = bt.rate.get(d, 0)
        z = z.assign(ad=np.abs(vol.bs_delta(sp, z.strike, T, vol.implied_vol((z.bid + z.ask) / 2, sp, z.strike, T, 'P', rr), 'P', rr))).dropna(subset=['ad'])
        if z.empty:
            continue
        a, w = z.loc[(z.ad - 0.10).abs().idxmin()], z.loc[(z.ad - 0.02).abs().idxmin()]
        if w.strike >= a.strike:
            continue
        cr = a.bid - slip * (a.ask - a.bid) - w.ask - slip * (w.ask - w.bid)
        r[slot] = cr + pay(a.strike, w.strike, S[xs]); r[slot + 'k'] = (a.strike == ks) and (w.strike == kl)
    rows.append(r)
r = pd.DataFrame(rows)
yrs = (sess[-1] - sess[0]).days / 365.25
print(f"{len(r)} spreads; close pick P&L mean ${r.close.mean():+.3f}/share, equity {(r.close * r.w).sum() / yrs:+.2%}/yr")
for slot in SL:
    x = r.dropna(subset=[slot])
    dl = x[slot] - x.close
    print(f"{slot}: n {len(x)} same strikes {x[slot + 'k'].astype(bool).mean():.0%} | P&L mean ${x[slot].mean():+.3f} vs close ${x.close.mean():+.3f} "
          f"diff ${dl.mean():+.3f} median ${dl.median():+.3f} | equity {(x[slot] * x.w).sum() / yrs:+.2%}/yr vs {(x.close * x.w).sum() / yrs:+.2%}/yr")
