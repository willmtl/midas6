"""Held-shares bull put 0.10/0.02 x2 (held days with no call open) on top of the live wheel run at 1.1-1.5x put leverage: path() re-pointed
at that wheel's equity and held days. Plain leverage next to it; overlay margin = spread width x size / equity."""
import pandas as pd
import engine.experiments.wheel_gated_put_check as W
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.wheel_overlay_mtm import bt, sess, edge, fs, IS, OOS

earn = ~pd.Series(earnings_block(bt.sessions), sess)
for L in (1.0, 1.1, 1.2, 1.25, 1.3, 1.5):
    e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=earn, lev=L)[:2]
    e = e.reindex(sess).ffill()
    held, opt = pd.Series(False, sess), pd.Series(False, sess)
    for l in log:
        if l[1] == 'assigned':
            held[l[0]:] = True
        elif l[1] == 'called away':
            held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = False
        elif l[1] in ('sold P', 'sold C'):
            opt[l[0]:pd.Timestamp(l[4])] = True
    hn = held & ~opt                                                    # held, no call open: the 36.61 run's mask
    W.E0, W.held, W.HN = e, held, hn
    g, req = W.path(hn, k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
    g, e = g.dropna(), e.dropna()
    print(f"{L:.2f}x wheel {fs(e)} | + spread {fs(g)} edge {edge(g, 'all'):+6.2f} IS {edge(g[IS], 'is'):+6.2f} OOS {edge(g[OOS], 'oos'):+6.2f} | "
          f"overlay margin max {req.max():.0%} of equity, held {held.mean():.0%} of days", flush=True)
