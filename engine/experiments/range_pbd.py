"""Patrick Nill's 15-minute range ("P / b / D") setups (IQCapital video 2hyqdVF0JVk, 12x Robbins Cup top 5, DAX / oil,
claims 60-75% win rate a year, profit factor ~2, RR 3+), 2026-12-23. His zone-drawing rules are secret, so this is a
mechanical stand-in on regular-session 15-minute bars (QQQ, SPY; USO for oil, from 2020-05 after its 1:8 reverse split):
  range = the last N bars' high H / low L (width W) after an impulse |close[t-N] - close[t-N-M]| >= 2W ("huge move, small
  zone"), with 3+ bars touching an edge (within W/6) and both edges touched ("third confirmation"); live for the next N bars.
  fade:     limit at the edge (filled at the edge, or the open if it opens past it by < W/3), stop W/3 beyond, target the other edge.
  breakout: close beyond the edge, then a pullback to within W/4 of it, then a close beyond the post-breakout extreme;
            stop = the pullback extreme, target = entry + the impulse length (his "copy the initial move").
  reclaim:  a poke beyond the edge, then within 4 bars a close back inside; stop = the poke extreme; target the other edge
            ('reclaim') or 3R ('reclaim3', his "hold, RR 3").
No entry in the session's last hour (he skips setups that finish in the evening); time exit after 5 sessions (130 bars).
Stop checked first when stop and target share a bar (also on the entry bar). 1 bp a side (USO 2 bp). One trade at a time
per ticker x setup. Equity: 1% of equity risked on the stop distance, leverage capped at 4x, P&L booked on the exit day
(shortcut: no mark-to-market of open multi-day trades, Sharpe slightly optimistic).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/range_pbd.py"""
import numpy as np
import pandas as pd
from engine.experiments.vwap_fade import bars1

RISK, LEV, HOLD = .01, 4.0, 130


def bars15(tk):
    b = bars1(tk)
    if tk == 'USO':
        b = b[b.index >= '2020-05-01']
    g = b.groupby(b.index.floor('15min'))
    return pd.DataFrame({'open': g.open.first(), 'high': g.high.max(), 'low': g.low.min(), 'close': g.close.last()})


def ranges(df, N, M=None):
    """Per bar t (range known at its close): (H, L, W, impulse) or None."""
    M = M or N
    h, l, c = df.high.values, df.low.values, df.close.values
    out = [None] * len(df)
    for t in range(N + M, len(df)):
        H, L = h[t - N + 1:t + 1].max(), l[t - N + 1:t + 1].min()
        W = H - L
        imp = c[t - N] - c[t - N - M]
        if W <= 0 or abs(imp) < 2 * W:
            continue
        top, bot = (h[t - N + 1:t + 1] >= H - W / 6).sum(), (l[t - N + 1:t + 1] <= L + W / 6).sum()
        if top >= 1 and bot >= 1 and top + bot >= 3:
            out[t] = (H, L, W, abs(imp))
    return out


def run(df, R, setup, N, cost):
    o, h, l, c = (df[k].values for k in ('open', 'high', 'low', 'close'))
    late = df.index.strftime('%H:%M').values >= '15:00'
    T, t, rng, born, st = [], 0, None, -1, {}
    n = len(df)
    while t < n:
        if R[t - 1] is not None and t >= 1:
            rng, born, st = R[t - 1], t - 1, {}
        if rng is None or t - born > N or late[t]:
            t += 1
            continue
        H, L, W, imp = rng
        e = None                                            # (direction, entry, stop, target)
        if setup == 'fade':
            if l[t] <= L < o[t] or L - W / 3 < o[t] <= L:
                p = min(L, o[t]); e = (1, p, L - W / 3, H)
            elif h[t] >= H > o[t] or H <= o[t] < H + W / 3:
                p = max(H, o[t]); e = (-1, p, H + W / 3, L)
        elif setup == 'breakout':
            for d, edge in ((1, H), (-1, L)):
                s = st.setdefault(d, {})
                if 'bo' not in s:
                    if d * (c[t] - edge) > 0:
                        s['bo'], s['ext'] = t, h[t] if d == 1 else l[t]
                    continue
                if 'pb' not in s:
                    if d * ((l[t] if d == 1 else h[t]) - edge) <= W / 4:
                        s['pb'] = l[t] if d == 1 else h[t]
                    else:
                        s['ext'] = max(s['ext'], h[t]) if d == 1 else min(s['ext'], l[t])
                    continue
                s['pb'] = min(s['pb'], l[t]) if d == 1 else max(s['pb'], h[t])
                if d * (c[t] - s['ext']) > 0:
                    e = (d, c[t], s['pb'], c[t] + d * imp)
                    break
                if d * (c[t] - (L if d == 1 else H)) < 0:      # back through the far edge: dead
                    st[d] = {'dead': 1, 'bo': 0, 'pb': 0, 'ext': np.inf * d}
        else:                                               # reclaim / reclaim3
            for d, edge, far in ((1, L, H), (-1, H, L)):
                s = st.setdefault(d, {})
                if d * ((l[t] if d == 1 else h[t]) - edge) < 0:
                    s['poke'] = min(s.get('poke', np.inf), l[t]) if d == 1 else max(s.get('poke', -np.inf), h[t])
                    s.setdefault('t0', t)
                if 'poke' in s and t - s['t0'] <= 4 and d * (c[t] - edge) > 0:
                    risk = d * (c[t] - s['poke'])
                    e = (d, c[t], s['poke'], far if setup == 'reclaim' else c[t] + 3 * d * risk)
                    break
                if 'poke' in s and t - s['t0'] > 4:
                    st[d] = {}
        if e is None or e[0] * (e[3] - e[1]) <= 0 or e[0] * (e[1] - e[2]) <= 0:
            t += 1
            continue
        d, p, sl, tg = e
        x, xt = c[min(t + HOLD, n - 1)], min(t + HOLD, n - 1)
        for j in range(t, min(t + HOLD, n - 1) + 1):
            if j > t or setup == 'fade':
                if d * ((l[j] if d == 1 else h[j]) - sl) <= 0:
                    x, xt = (min(sl, o[j]) if d == 1 else max(sl, o[j])) if j > t else sl, j
                    break
                if j > t and d * ((h[j] if d == 1 else l[j]) - tg) >= 0:
                    x, xt = (max(tg, o[j]) if d == 1 else min(tg, o[j])), j
                    break
        r = d * (x / p - 1) - 2 * cost
        T.append((df.index[xt], d, r, abs(p - sl) / p))
        t, rng = xt + 1, None
    return pd.DataFrame(T, columns=['t', 'd', 'r', 'risk'])


def stats(T, sess):
    if T.empty:
        return 'n    0'
    pos = np.minimum(RISK / T.risk, LEV)
    eq = (pos * T.r).groupby(T.t.dt.date).sum().reindex(sess, fill_value=0.0)
    c = (1 + eq).prod() ** (252 / len(eq)) - 1
    sh = eq.mean() / eq.std() * np.sqrt(252) if eq.std() > 0 else 0
    dd = ((1 + eq).cumprod() / (1 + eq).cumprod().cummax() - 1).min()
    gp, gl = T.r[T.r > 0].sum(), -T.r[T.r < 0].sum()
    return (f"n {len(T):4d} win {(T.r > 0).mean() * 100:3.0f}% PF {gp / gl if gl else np.inf:4.2f} "
            f"CAGR {c * 100:+5.1f} Sh {sh:+.2f} DD {dd * 100:5.1f}")


if __name__ == '__main__':
    out = []
    for tk in ('QQQ', 'SPY', 'USO'):
        df = bars15(tk)
        sess = sorted(set(df.index.date))
        cost = 2e-4 if tk == 'USO' else 1e-4
        for N in (13, 26):
            R = ranges(df, N)
            for setup in ('fade', 'breakout', 'reclaim', 'reclaim3'):
                T = run(df, R, setup, N, cost)
                if T.empty:
                    continue
                T['t'] = pd.to_datetime(T.t.astype(str).str[:19])
                IS, OOS = T[T.t.dt.year <= 2023], T[T.t.dt.year >= 2024]
                si, so = [d for d in sess if d.year <= 2023], [d for d in sess if d.year >= 2024]
                q = T.r.quantile([.01, .05, .5, .95, .99]) * 100
                pnl = T.r.sort_values(ascending=False)
                top = pnl.iloc[:max(1, len(T) // 20)].sum()
                out.append(f"\n{tk} N{N} {setup}\n  all {stats(T, sess)}\n  IS  {stats(IS, si)}\n  OOS {stats(OOS, so)}\n"
                           f"  long  {stats(T[T.d == 1], sess)}\n  short {stats(T[T.d == -1], sess)}\n"
                           f"  trade % q01/05/50/95/99 " + ' '.join(f"{v:+.2f}" for v in q)
                           + f" | total {T.r.sum() * 100:+.1f}% top 5% trades {top * 100:+.1f}% rest {(pnl.sum() - top) * 100:+.1f}%")
                print(out[-1], flush=True)
    open('engine/reports/range_pbd.txt', 'w').write(__doc__ + '\n'.join(out) + '\n')
