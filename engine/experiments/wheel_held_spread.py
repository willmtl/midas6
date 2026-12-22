"""Bull put spreads while the final wheel holds shares with no call open (call signal off): short put at delta `sd`, long
put at delta `ld`, same expiry ~`dte` days, `k` spreads per 100 shares, sold at the close back to back, P&L compounded
into the final wheel's equity at expiry (the spreads' own assignment is cash-settled at intrinsic). Each variant is
compared with the final wheel at the constant leverage giving the same max drawdown (interpolated on a 1.0..2.0 grid).
Optional gate: only while QQQ closes above its EMA50. IS <= 2023, OOS 2024+."""
import dataclasses
import numpy as np
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess, t, x = pd.DatetimeIndex(bt.sessions), bt.t['QQQ'], bt.t['QQQ'].ind
S = t.close.reindex(sess)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
lev = lambda L: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
                      puts=~pd.Series(earnings_block(bt.sessions), sess), lev=L)
e, log = lev(1.0)[:2]
e = e.reindex(sess).ffill()
held, opt = pd.Series(False, sess), pd.Series(False, sess)
last = None
for l in log:
    if l[1] == 'assigned':
        held[l[0]:] = True
    elif l[1] == 'called away':
        held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = False
    elif l[1] in ('sold P', 'sold C'):
        last = pd.Timestamp(l[4]); opt[l[0]:last] = True
    elif l[1] in ('rolled', 'rolled C', 'took', 'stopped P', 'stopped') and last is not None:   # closed early: not open to its expiry
        opt[pd.Timestamp(l[0]) + pd.Timedelta(days=1):last] = False
idle = held & ~opt
up = (x.adj > ind.ema(x.adj, 50)).reindex(sess).fillna(False)


def spreads(mask, sd, ld, dte):
    """(sale day, expiry session, P&L per share) of back-to-back bull put spreads on the mask's days."""
    out, busy = [], None
    for d in sess[mask.values]:
        if busy is not None and d <= busy:
            continue
        surf = t.surface(d, 'P', bt.rate.get(d, 0))
        o = pick(surf, sd, dte, (sd - 0.05, sd + 0.05), bt.cfg.costs)
        w = pick(surf, ld, dte, (max(ld - 0.04, 0.01), ld + 0.04), bt.cfg.costs) if ld else None
        if o is None or (ld and (w is None or w.expiration != o.expiration or w.strike >= o.strike)):
            continue
        xd = pd.Timestamp(o.expiration)
        if xd > sess[-1]:
            continue
        xs = sess[sess.searchsorted(xd)]; busy = xs; sx = S[xs]
        p = o.bid - max(o.strike - sx, 0) - ((w.ask - max(w.strike - sx, 0)) if ld else 0)
        out.append((d, xs, p))
    return out


def overlay(sp, k):
    f = pd.Series(1.0, sess)
    for d, xs, p in sp:
        f[xs:] *= 1 + k * p * (e[d] / S[d]) / e[xs]
    return e * f


if __name__ == "__main__":
    fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
    grid = {L: stats(lev(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(1.0, 2.01, 0.1), 2)}
    dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
    o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
    print("leverage frontier: " + "  ".join(f"{L} {grid[L]['cagr'] * 100:.2f}/{grid[L]['max_dd'] * 100:.2f}" for L in grid))
    print("[all | IS | OOS] cagr / sharpe / max dd | n spreads | lev at same DD: cagr | edge cagr pts")
    for gate in ('held', 'held+EMA50 up'):
        m = idle & up if gate != 'held' else idle
        for dte in (7, 14, 30):
            for sd, ld in ((0.20, 0.10), (0.30, 0.10), (0.30, 0.15), (0.40, 0.20), (0.50, 0.30), (0.20, 0.05), (0.30, None)):
                sp = spreads(m, sd, ld, dte)
                for k in (1, 2):
                    g = overlay(sp, k); s = stats(g)
                    L = np.interp(-s['max_dd'], dds, cg)
                    print(f"  {gate:14s} {dte:2d}d {sd:.2f}/{ld or 0:.2f} x{k} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | {len(sp):3d} | "
                          f"{L * 100:6.2f} | {(s['cagr'] - L) * 100:+.2f}", flush=True)
