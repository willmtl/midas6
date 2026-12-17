"""Held-shares bull put 0.10/0.02 x2 (current best candidate, all held days) entered at 15:45 / 15:30 / 15:55 NBBO
(ThetaData chain_5m) instead of the closing quote the backtest uses: same strikes and expiry, credit = short bid - long
ask, each worse by slip 0.25 of its spread. Reports the credit gap per trade and its effect on equity per year."""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.wheel_gated_put_check import path, quote, t, bt, sess, S, E0, fs, LOG
from engine.experiments.wheel_overlay_grid import SIT

slip = 0.25
g, _ = path(SIT['held no call'] | SIT['call open'], k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=slip)
print(f"backtest (closing quotes): {fs(g)}, {len(LOG)} spreads", flush=True)
rows = []
for d, xs, ks, kl, size in list(LOG):
    s = t.surface(d, 'P', bt.rate.get(d, 0))
    ex = s[(s.strike == ks) & (s.expiration <= xs)].expiration.max()
    eod = quote(d, 'P', ks, ex, lambda q: q.bid - slip * (q.ask - q.bid)) - quote(d, 'P', kl, ex, lambda q: q.ask + slip * (q.ask - q.bid))
    try:
        q = data.chain_5m('QQQ', d.date(), pd.Timestamp(ex).date())
    except Exception:
        continue
    q = q[q.right == 'P'].assign(slot=q.timestamp.dt.strftime('%H:%M'))
    r = dict(d=d, eod=eod, w=size / E0[d])
    for slot in ('15:30', '15:45', '15:55'):
        a, b = (q[(q.slot == slot) & (q.strike == k)] for k in (ks, kl))
        r[slot] = (a.bid.iloc[0] - slip * (a.ask.iloc[0] - a.bid.iloc[0]) - b.ask.iloc[0] - slip * (b.ask.iloc[0] - b.bid.iloc[0])
                   if len(a) and len(b) and a.bid.iloc[0] > 0 else np.nan)
    rows.append(r)
r = pd.DataFrame(rows).dropna(subset=["eod"])
yrs = (sess[-1] - sess[0]).days / 365.25
print(f"{len(r)} spreads with 5-min quotes; closing credit mean ${r.eod.mean():.3f}/share median ${r.eod.median():.3f}")
for slot in ('15:30', '15:45', '15:55'):
    x = r.dropna(subset=[slot])
    dlt = x[slot] - x.eod
    print(f"{slot}: n {len(x)} credit mean ${x[slot].mean():.3f} vs close ${x.eod.mean():.3f} | diff mean ${dlt.mean():+.3f} median ${dlt.median():+.3f} "
          f"| credit <= 0 on {(x[slot] <= 0).mean():.0%} | equity effect {(dlt * x.w).sum() / yrs:+.2%}/yr (close credit total {(x.eod * x.w).sum() / yrs:.2%}/yr)")
