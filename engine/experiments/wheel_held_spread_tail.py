"""Where the held-shares bull put 0.10/0.02 x2 drawdown comes from: per spread, expiry P&L at intrinsic (entry at close
bid/ask, slip 0.25); how often the 0.02 long leg ends ITM; and inside the candidate's max-drawdown window, how much is the
spread's (candidate minus plain wheel) vs the wheel's own fall. All held days and bad mask seed 5 (first run); bad masks 6 and 8 (second run)."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, quote, t, bt, fs, S, E0, LOG
from engine.experiments.wheel_overlay_grid import SIT

H, slip = SIT['held no call'] | SIT['call open'], 0.25
for seed in (6, 8):
    m = H if seed is None else H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    g, _ = path(m, k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=slip)
    pl = []
    for d, xs, ks, kl, size in list(LOG):
        s = t.surface(d, 'P', bt.rate.get(d, 0)); ex = s[(s.strike == ks) & (s.expiration <= xs)].expiration.max()
        cr = quote(d, 'P', ks, ex, lambda q: q.bid - slip * (q.ask - q.bid)) - quote(d, 'P', kl, ex, lambda q: q.ask + slip * (q.ask - q.bid))
        pl.append((d, xs, size * (cr - max(ks - S[xs], 0) + max(kl - S[xs], 0)) / E0[d], S[xs] < ks, S[xs] < kl))
    w = [x[2] for x in pl]
    trough = (g / g.cummax()).idxmin(); peak = g[:trough].idxmax()
    inw = [x for x in pl if peak <= x[1] <= trough]
    print(f"seed {seed}: {fs(g)} | {len(pl)} spreads, short ITM {sum(x[3] for x in pl)}, long ITM {sum(x[4] for x in pl)} | "
          f"worst 3 spreads % equity {sorted(w)[:3]}", flush=True)
    print(f"  max DD window {peak.date()} to {trough.date()}: candidate {g[trough] / g[peak] - 1:+.2%}, plain wheel {E0[trough] / E0[peak] - 1:+.2%}, "
          f"wheel's own max DD {(E0 / E0.cummax()).min() - 1:+.2%}; spreads expiring in window {len(inw)}, their P&L sum {sum(x[2] for x in inw):+.2%} of equity", flush=True)
