"""Jade lizard on the final wheel: next to the wheel's 7d 0.20-delta put, sell an OTM QQQ bear call spread (short call
at delta `sd`, long call at `ld`, ~7d, back to back, `k` spreads per 100 shares of notional) on cash days (no shares
held), or on every day. P&L cash-settled at intrinsic and compounded into the final wheel's equity (frame and
equal-DD leverage frontier from wheel_held_spread). IS <= 2023, OOS 2024+."""
import numpy as np
from engine.backtest import pick
from engine.experiments.wheel_held_spread import bt, sess, t, S, held, overlay, lev, stats, IS, OOS, pd


def calls(mask, sd, ld, dte=7):
    out, busy = [], None
    for d in sess[mask.values]:
        if busy is not None and d <= busy:
            continue
        surf = t.surface(d, 'C', bt.rate.get(d, 0))
        o = pick(surf, sd, dte, (sd - 0.04, sd + 0.04), bt.cfg.costs)
        w = pick(surf, ld, dte, (max(ld - 0.03, 0.01), ld + 0.03), bt.cfg.costs)
        if o is None or w is None or w.expiration != o.expiration or w.strike <= o.strike:
            continue
        xd = pd.Timestamp(o.expiration)
        if xd > sess[-1]:
            continue
        xs = sess[sess.searchsorted(xd)]; busy = xs; sx = S[xs]
        out.append((d, xs, o.bid - max(sx - o.strike, 0) - (w.ask - max(sx - w.strike, 0))))
    return out


fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
grid = {L: stats(lev(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(1.0, 2.01, 0.1), 2)}
dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
print('[all | IS | OOS] cagr / sharpe / max dd | spreads | frontier CAGR at equal DD | edge')
print(f"  final wheel  {fs(overlay([], 1))}")
for gate, m in (('cash days', ~held), ('every day', held | ~held)):
    for sd, ld in ((0.10, 0.05), (0.15, 0.05), (0.20, 0.10), (0.30, 0.15)):
        sp = calls(m, sd, ld)
        for k in (1, 2):
            g = overlay(sp, k); s = stats(g)
            L = np.interp(-s['max_dd'], dds, cg)
            print(f"  {gate:9s} {sd:.2f}/{ld:.2f} x{k} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | {len(sp):3d} | "
                  f"{L * 100:6.2f} | {(s['cagr'] - L) * 100:+.2f}", flush=True)
