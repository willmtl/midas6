"""Idle stretches of the final wheel: holding shares with no call open (call signal off) and flat cash with no put open
(earnings skip). For each stretch: what weekly covered calls (0.10/0.20/0.30 delta 7-day; 0.10/0.20 delta 30/60/90-day, held to expiry even past the stretch; 0.10 delta 180/365-day; PS = bull put spread, short 0.20 put, long 0.10 put, same expiry) or 0.20-delta puts, sold at the close
and held to expiry back to back, would have added, per share as % of QQQ at the stretch start. The path after a call-away
or assignment that these options would have caused is not simulated (the shares or cash are assumed kept)."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess, t = pd.DatetimeIndex(bt.sessions), bt.t['QQQ']
S = t.close.reindex(sess)
e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
               puts=~pd.Series(earnings_block(bt.sessions), sess))[:2]
held, opt = pd.Series(False, sess), pd.Series(False, sess)
for l in log:
    if l[1] == 'assigned':
        held[l[0]:] = True
    elif l[1] == 'called away':
        held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = False
    elif l[1] in ('sold P', 'sold C'):
        opt[l[0]:pd.Timestamp(l[4])] = True
rolled = {pd.Timestamp(l[0]) for l in log if l[1] == 'rolled'}
idle_h, idle_c = held & ~opt, ~held & ~opt
idle_c[list(rolled & set(sess))] = False


def run(mask, right, delta, dte=7):
    """Back-to-back hypothetical options on the idle days: P&L per share, by stretch."""
    out, busy = [], None
    for d in sess[mask.values]:
        if busy is not None and d <= busy:
            continue
        surf = t.surface(d, right[0], bt.rate.get(d, 0))
        o = pick(surf, delta, dte, (delta - 0.07, delta + 0.07), bt.cfg.costs)
        w = pick(surf, 0.10, dte, (0.05, 0.14), bt.cfg.costs) if right == 'PS' else None   # bull put spread: long 0.10 put
        if o is None or pd.Timestamp(o.expiration) > sess[-1] or (right == 'PS' and (w is None or w.strike >= o.strike)):
            continue
        x = pd.Timestamp(o.expiration); busy = x
        sx = S.asof(x)
        p = o.bid - (max(sx - o.strike, 0) if right == 'C' else max(o.strike - sx, 0))
        out.append((d, p - w.ask + max(w.strike - sx, 0) if w is not None else p, x))
    s = pd.Series([v for _, v, _ in out], pd.DatetimeIndex([d for d, _, _ in out]), dtype=float)
    s.attrs['exp'] = {d: x for d, _, x in out}
    return s


def stretches(mask):
    g = (mask != mask.shift()).cumsum()[mask]
    return [(v.index[0], v.index[-1]) for _, v in g.groupby(g)]


for name, mask, legs in (('held shares, no call', idle_h, [('C', 0.10, 7), ('C', 0.20, 7), ('C', 0.30, 7)] + [('C', dl, n) for n in (30, 60, 90) for dl in (0.10, 0.20)] + [('C', 0.10, 180), ('C', 0.10, 365), ('PS', 0.20, 7)]),
                         ('flat cash, no put', idle_c, [('P', 0.20, 7), ('PS', 0.20, 7), ('PS', 0.20, 30)])):
    pl = {f"{r}{dl:.2f}/{n}d": run(mask, r, dl, n) for r, dl, n in legs}
    print(f"\n{name}: {mask.sum()} sessions; per stretch: QQQ move %, then P&L per share as % of QQQ at the start")
    tot = {k: 0.0 for k in pl}
    for a, b in stretches(mask):
        if (b - a).days < 5:
            continue
        cells = []
        for k, v in pl.items():
            p = v[a:b].sum() / S[a] * 100; tot[k] += p; cells.append(f"{k} {p:+6.2f} ({len(v[a:b])})")
        print(f"  {a.date()}..{b.date()} QQQ {(S[b] / S[a] - 1) * 100:+6.1f}  " + "  ".join(cells))
    print("  total " + "  ".join(f"{k} {v:+.2f}" for k, v in tot.items()))

# bull put spread on held-without-call stretches, compounded into the final wheel's equity (one spread per 100 shares,
# P&L booked at expiry), vs the final wheel at the constant leverage giving the same max drawdown
from engine.experiments.wheel import stats
sp = run(idle_h, 'PS', 0.20, 7)
e = e.reindex(sess).ffill()
f = pd.Series(1.0, sess)
for d, v in sp.items():
    x = sess[sess.searchsorted(sp.attrs['exp'][d])]    # booked at its expiry (pick's 7d target can land 4..10 days out)
    f[x:] *= 1 + v * (e[d] / S[d]) / e[x]
g = e * f
fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
print(f"\nfinal {fs(e)} | OOS {fs(e['2023-12-29':])}\nfinal + bull put spread while held {fs(g)} | OOS {fs(g['2023-12-29':])}")
lev = lambda L: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
                      puts=~pd.Series(earnings_block(bt.sessions), sess), lev=L)[0].reindex(sess).ffill()
lo, hi = 1.0, 1.6
for _ in range(7):
    m = (lo + hi) / 2; lo, hi = (m, hi) if stats(lev(m))['max_dd'] > stats(g)['max_dd'] else (lo, m)
print(f"final at lev {lo:.2f} (same max DD) {fs(lev(lo))} | OOS {fs(lev(lo)['2023-12-29':])}")
