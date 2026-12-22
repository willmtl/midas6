"""Put ratio spread (1 long put at delta `ld`, 2 short puts at delta `sd`, same ~7-day expiry, bought / sold at the
close back to back) overlaid on the final wheel: k ratio spreads per 100 shares of wheel notional, P&L compounded into
the wheel's equity at expiry (wheel_held_spread.py overlay). Stand-alone on QQQ the 1x0.30 / 2x0.15 ratio had per-trade
Sharpe 1.38 vs the short put's 1.23 (ratio_lizard.py) and pays on moderate drops, when the wheel's put loses.
Compared with the final wheel at the constant leverage giving the same max drawdown. [all | IS <= 2023 | OOS 2024+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_ratio_overlay.py"""
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments.wheel import stats
from engine.experiments.wheel_held_spread import bt, sess, t, S, IS, OOS, lev, e, idle, overlay


def ratios(mask, ld, sd, dte=7, n=2):
    """(sale day, expiry session, P&L per share) of back-to-back 1 x ld long / n x sd short put ratio spreads."""
    out, busy = [], None
    for d in sess[mask.values]:
        if busy is not None and d <= busy:
            continue
        surf = t.surface(d, 'P', bt.rate.get(d, 0))
        w = pick(surf, ld, dte, (ld - 0.05, ld + 0.05), bt.cfg.costs)
        o = pick(surf, sd, dte, (max(sd - 0.05, 0.02), sd + 0.05), bt.cfg.costs)
        if o is None or w is None or w.expiration != o.expiration or w.strike <= o.strike:
            continue
        xd = pd.Timestamp(o.expiration)
        if xd > sess[-1]:
            continue
        xs = sess[sess.searchsorted(xd)]; busy = xs; sx = S[xs]
        out.append((d, xs, n * (o.bid - max(o.strike - sx, 0)) - (w.ask - max(w.strike - sx, 0))))
    return out


fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
grid = {L: stats(lev(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(0.5, 2.51, 0.1), 2)}
dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
print(f"final wheel {fs(e)} | {fs(e[IS])} | {fs(e[OOS])}")
print("[all | IS | OOS] cagr / sharpe / max dd | n | lev at same DD: cagr | edge cagr pts")
for lab, m in (('all days', pd.Series(True, sess)), ('held, no call', idle)):
    for ld, sd in ((0.30, 0.15), (0.40, 0.20), (0.25, 0.10)):
        sp = ratios(m, ld, sd)
        for k in (0.5, 1, 2):
            g = overlay(sp, k); s = stats(g)
            L = np.interp(-s['max_dd'], dds, cg)
            print(f"  {lab:13s} 1x{ld:.2f}/2x{sd:.2f} k{k} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | {len(sp):3d} | {L * 100:6.2f} | {(s['cagr'] - L) * 100:+.2f}", flush=True)
