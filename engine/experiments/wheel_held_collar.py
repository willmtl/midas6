"""Collar while the final wheel holds shares with no call open: buy a ~7/30-day put at delta pd, sell a call at delta cd,
same expiry, back to back, P&L compounded into the final wheel's equity at expiry (wheel_held_spread.overlay). Compared
with the final wheel at the constant leverage (0.5..1.5) giving the same max drawdown. IS <= 2023, OOS 2024+."""
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments.wheel import stats
from engine.experiments.wheel_held_spread import bt, sess, t, S, idle, overlay, lev, IS, OOS


def collars(pd_, cd, dte):
    out, busy = [], None
    for d in sess[idle.values]:
        if busy is not None and d <= busy:
            continue
        r = bt.rate.get(d, 0)
        p = pick(t.surface(d, 'P', r), pd_, dte, (pd_ - 0.04, pd_ + 0.04), bt.cfg.costs)
        c = pick(t.surface(d, 'C', r), cd, dte, (cd - 0.04, cd + 0.04), bt.cfg.costs) if cd else None
        if p is None or (cd and (c is None or c.expiration != p.expiration)) or pd.Timestamp(p.expiration) > sess[-1]:
            continue
        xs = sess[sess.searchsorted(pd.Timestamp(p.expiration))]; busy = xs; sx = S[xs]
        out.append((d, xs, -p.ask + max(p.strike - sx, 0) + ((c.bid - max(sx - c.strike, 0)) if cd else 0)))
    return out


fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
grid = {L: stats(lev(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(0.5, 1.51, 0.1), 2)}
dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
print("leverage frontier: " + "  ".join(f"{L} {grid[L]['cagr'] * 100:.2f}/{grid[L]['max_dd'] * 100:.2f}" for L in grid))
for dte in (7, 30):
    for pd_, cd in ((0.10, 0.10), (0.20, 0.10), (0.20, 0.20), (0.30, 0.20), (0.10, None), (0.20, None)):
        g = overlay(collars(pd_, cd, dte), 1); s = stats(g)
        L = np.interp(-s['max_dd'], np.sort(dds), cg[np.argsort(dds)])
        print(f"  COLLAR {dte:2d}d put {pd_:.2f} call {cd or 0:.2f} {fs(g)} | OOS {fs(g[OOS])} | lev same DD {L * 100:6.2f} | edge {(s['cagr'] - L) * 100:+.2f}", flush=True)


def vertical(right, buy, sell, dte):
    """Back-to-back verticals (same right and expiry): buy at delta `buy`, sell at delta `sell`, P&L per share."""
    out, busy = [], None
    for d in sess[idle.values]:
        if busy is not None and d <= busy:
            continue
        surf = t.surface(d, right, bt.rate.get(d, 0))
        b = pick(surf, buy, dte, (buy - 0.05, buy + 0.05), bt.cfg.costs)
        s = pick(surf, sell, dte, (max(sell - 0.04, 0.01), sell + 0.04), bt.cfg.costs)
        if b is None or s is None or b.expiration != s.expiration or b.strike == s.strike or pd.Timestamp(b.expiration) > sess[-1]:
            continue
        xs = sess[sess.searchsorted(pd.Timestamp(b.expiration))]; busy = xs; sx = S[xs]
        pay = (lambda k: max(sx - k, 0)) if right == 'C' else (lambda k: max(k - sx, 0))
        out.append((d, xs, -b.ask + pay(b.strike) + s.bid - pay(s.strike)))
    return out


for name, right, buy, sell in (('bull call (debit)', 'C', 0.50, 0.25), ('bull call (debit)', 'C', 0.30, 0.10),
                               ('bear call (credit)', 'C', 0.05, 0.20), ('bear call (credit)', 'C', 0.10, 0.30),
                               ('bear put (debit)', 'P', 0.40, 0.15), ('bear put (debit)', 'P', 0.20, 0.05)):
    for dte in (7, 30):
        g = overlay(vertical(right, buy, sell, dte), 1); s = stats(g)
        L = np.interp(-s['max_dd'], np.sort(dds), cg[np.argsort(dds)])
        print(f"  VERT {name} {dte}d buy {buy:.2f} sell {sell:.2f} {fs(g)} | OOS {fs(g[OOS])} | edge {(s['cagr'] - L) * 100:+.2f}", flush=True)


def calendar(right, delta, near=7, far=30):
    """Sell the ~near-day option at delta, buy the ~far-day option at the same strike; at the near expiry the far one is
    sold at its bid (skipped when not quoted)."""
    out, busy = [], None
    for d in sess[idle.values]:
        if busy is not None and d <= busy:
            continue
        surf = t.surface(d, right, bt.rate.get(d, 0))
        n = pick(surf, delta, near, (delta - 0.05, delta + 0.05), bt.cfg.costs)
        if n is None or pd.Timestamp(n.expiration) > sess[-1]:
            continue
        fe = surf[surf.dte >= far - 10].dte.min() if (surf.dte >= far - 10).any() else None
        f = surf[(surf.dte == fe) & (surf.strike == n.strike)] if fe is not None else surf.iloc[:0]
        if not len(f):
            continue
        f = f.iloc[0]
        xs = sess[sess.searchsorted(pd.Timestamp(n.expiration))]; sx = S[xs]
        later = t.surface(xs, right, bt.rate.get(xs, 0))
        q = later[(later.expiration == f.expiration) & (later.strike == f.strike)] if later is not None else []
        if not len(q):
            continue
        busy = xs
        out.append((d, xs, n.bid - (max(sx - n.strike, 0) if right == 'C' else max(n.strike - sx, 0)) - f.ask + q.bid.iloc[0]))
    return out


def ratio(buy, sell, dte):
    """Buy 1 call at delta `buy`, sell 2 at delta `sell` (same expiry)."""
    out, busy = [], None
    for d in sess[idle.values]:
        if busy is not None and d <= busy:
            continue
        surf = t.surface(d, 'C', bt.rate.get(d, 0))
        b = pick(surf, buy, dte, (buy - 0.05, buy + 0.05), bt.cfg.costs)
        s = pick(surf, sell, dte, (sell - 0.05, sell + 0.05), bt.cfg.costs)
        if b is None or s is None or b.expiration != s.expiration or pd.Timestamp(b.expiration) > sess[-1]:
            continue
        xs = sess[sess.searchsorted(pd.Timestamp(b.expiration))]; busy = xs; sx = S[xs]
        out.append((d, xs, -b.ask + max(sx - b.strike, 0) + 2 * (s.bid - max(sx - s.strike, 0))))
    return out


for name, sp in (('calendar put 0.20 7/30', calendar('P', 0.20)), ('calendar put 0.50 7/30', calendar('P', 0.50)),
                 ('calendar call 0.50 7/30', calendar('C', 0.50)), ('calendar call 0.20 7/30', calendar('C', 0.20)),
                 ('ratio call 1x0.50 / 2x0.25 7d', ratio(0.50, 0.25, 7)), ('ratio call 1x0.50 / 2x0.25 30d', ratio(0.50, 0.25, 30)),
                 ('ratio call 1x0.30 / 2x0.10 7d', ratio(0.30, 0.10, 7))):
    g = overlay(sp, 1); s = stats(g)
    L = np.interp(-s['max_dd'], np.sort(dds), cg[np.argsort(dds)])
    print(f"  CAL {name} n {len(sp)} {fs(g)} | OOS {fs(g[OOS])} | edge {(s['cagr'] - L) * 100:+.2f}", flush=True)
