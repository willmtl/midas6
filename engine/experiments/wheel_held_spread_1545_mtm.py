"""Held-shares bull put 0.10/0.02 x2, strikes re-picked by delta on the 15:45 NBBO (as wheel_held_spread_repick), marked
daily at the closing mid through expiry instead of only entry vs expiry. Same loop rebuilt with the close-picked strikes as
the reference. Expiry at intrinsic; fee 0.65/contract per leg at entry and per ITM leg at expiry; slip 0.25; no loan
interest on losses (both versions alike). CAGR / Sharpe / DD and edge over the leverage frontier, IS / OOS."""
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.wheel_gated_put_check import path, quote, t, bt, sess, S, E0, fs, edge, IS, OOS, LOG
from engine.experiments.wheel_overlay_grid import SIT

slip, fee = 0.25, 0.65
g, _ = path(SIT['held no call'] | SIT['call open'], k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=fee, slip=slip)
print(f"path() closing quotes: {fs(g)} edge {edge(g, 'all'):+.2f}, {len(LOG)} spreads", flush=True)
mid = lambda q: (q.bid + q.ask) / 2


def pick1545(d, ex):
    try:
        q, b = data.chain_5m('QQQ', d.date(), pd.Timestamp(ex).date()), data.bars_5m('QQQ', d.date())
    except Exception:
        return None
    px = b.close.copy(); px.index = (px.index + pd.Timedelta(minutes=5)).strftime('%H:%M')
    z = q[(q.right == 'P') & (q.bid > 0) & (q.ask >= q.bid) & (q.timestamp.dt.strftime('%H:%M') == '15:45')]
    if z.empty or '15:45' not in px.index:
        return None
    sp, rr = float(px['15:45']), bt.rate.get(d, 0)
    T = ((pd.Timestamp(ex).tz_localize('America/New_York') + pd.Timedelta(hours=16) - z.timestamp).dt.total_seconds() / vol.YEAR_SECONDS).to_numpy()
    z = z.assign(ad=np.abs(vol.bs_delta(sp, z.strike, T, vol.implied_vol(mid(z), sp, z.strike, T, 'P', rr), 'P', rr))).dropna(subset=['ad'])
    if z.empty:
        return None
    a, w = z.loc[(z.ad - 0.10).abs().idxmin()], z.loc[(z.ad - 0.02).abs().idxmin()]
    return None if w.strike >= a.strike else (a.strike, w.strike, a.bid - slip * (a.ask - a.bid) - w.ask - slip * (w.ask - w.bid))


ret = {k: E0.pct_change().fillna(0) for k in ('close', '15:45')}
miss = 0
for d, xs, ks, kl, size in list(LOG):
    s = t.surface(d, 'P', bt.rate.get(d, 0))
    ex = s[(s.strike == ks) & (s.expiration <= xs)].expiration.max()
    cl = (ks, kl, quote(d, 'P', ks, ex, lambda q: q.bid - slip * (q.ask - q.bid)) - quote(d, 'P', kl, ex, lambda q: q.ask + slip * (q.ask - q.bid)))
    p = pick1545(d, ex)
    if p is None:
        miss += 1; p = cl   # no 15:45 quote: fall back to the close trade
    for key, (a, w, cr) in (('close', cl), ('15:45', p)):
        r = ret[key]; r[d] -= size * 2 * fee / 100 / E0[d]
        pv, prev, last = -cr, d, [cr, 0.0]
        for day in sess[(sess >= d) & (sess <= xs)]:
            if day < xs:
                ms, ml = quote(day, 'P', a, ex, mid), quote(day, 'P', w, ex, mid)
                last = [ms if np.isfinite(ms) else max(last[0], a - S[day]), ml if np.isfinite(ml) else last[1]]
                v = -last[0] + last[1]
            else:
                v = -max(a - S[day], 0) + max(w - S[day], 0)
                r[day] -= size * ((S[day] < a) + (S[day] < w)) * fee / 100 / E0[prev]
            r[day] += size * (v - pv) / E0[prev]
            pv, prev = v, day
print(f"no 15:45 quote (close trade used): {miss}")
for key, r in ret.items():
    v = E0.iloc[0] * (1 + r).cumprod()
    print(f"{key:6s} {fs(v)} edge {edge(v, 'all'):+.2f} IS {edge(v[IS], 'is'):+.2f} OOS {edge(v[OOS], 'oos'):+.2f}")
print(f"plain wheel {fs(E0)}")
