"""The worst bull put 0.10/0.02 x2 spreads in bad masks seeds 5 and 8: entry and expiry dates, strikes vs spot, P&L, the plain
wheel's drawdown at entry (is the wheel-drawdown gate blind there?) and QQQ's 5-day move into entry."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, quote, t, bt, S, E0, LOG
from engine.experiments.wheel_overlay_grid import SIT

H, slip, dd = SIT['held no call'] | SIT['call open'], 0.25, E0 / E0.cummax() - 1
for seed in (5, 8):
    path(H & (np.random.default_rng(seed).random(len(H)) > 0.10), k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=slip)
    rows = []
    for d, xs, ks, kl, size in list(LOG):
        s = t.surface(d, 'P', bt.rate.get(d, 0)); ex = s[(s.strike == ks) & (s.expiration <= xs)].expiration.max()
        cr = quote(d, 'P', ks, ex, lambda q: q.bid - slip * (q.ask - q.bid)) - quote(d, 'P', kl, ex, lambda q: q.ask + slip * (q.ask - q.bid))
        rows.append((size * (cr - max(ks - S[xs], 0) + max(kl - S[xs], 0)) / E0[d], d, xs, ks, kl, cr))
    for pl, d, xs, ks, kl, cr in sorted(rows)[:2]:
        i = S.index.get_loc(d)
        print(f"seed {seed}: {pl:+.2%} entry {d.date()} expiry {xs.date()} spot {S[d]:.2f} short {ks} long {kl} credit {cr:.2f} | "
              f"expiry spot {S[xs]:.2f} | wheel DD at entry {dd[d]:+.2%} | QQQ 5d into entry {S[d] / S.iloc[i - 5] - 1:+.2%}", flush=True)
