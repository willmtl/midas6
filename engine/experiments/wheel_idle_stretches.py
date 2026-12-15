"""Idle stretches of the final wheel: holding shares with no call open (call signal off) and flat cash with no put open
(earnings skip). For each stretch: what weekly covered calls (0.10/0.20/0.30 delta) or 0.20-delta puts, sold at the close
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


def run(mask, right, delta):
    """Back-to-back hypothetical options on the idle days: P&L per share, by stretch."""
    out, busy = [], None
    for d in sess[mask.values]:
        if busy is not None and d <= busy:
            continue
        o = pick(t.surface(d, right, bt.rate.get(d, 0)), delta, 7, (delta - 0.07, delta + 0.07), bt.cfg.costs)
        if o is None or pd.Timestamp(o.expiration) > sess[-1]:
            continue
        x = pd.Timestamp(o.expiration); busy = x
        sx = S.asof(x)
        out.append((d, o.bid - (max(sx - o.strike, 0) if right == 'C' else max(o.strike - sx, 0))))
    return pd.Series(dict(out), dtype=float)


def stretches(mask):
    g = (mask != mask.shift()).cumsum()[mask]
    return [(v.index[0], v.index[-1]) for _, v in g.groupby(g)]


for name, mask, legs in (('held shares, no call', idle_h, [('C', 0.10), ('C', 0.20), ('C', 0.30)]),
                         ('flat cash, no put', idle_c, [('P', 0.20)])):
    pl = {f"{r}{dl:.2f}": run(mask, r, dl) for r, dl in legs}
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
