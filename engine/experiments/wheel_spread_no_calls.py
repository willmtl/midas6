"""Replace the covered call with the held-day bull put 0.10/0.02 x2: wheel with no calls (shares are then never called away),
spread on every held day. Next to the live wheel and live wheel + spread on held-no-call days."""
import pandas as pd
import engine.experiments.wheel_gated_put_check as W
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.wheel_overlay_mtm import bt, sess, edge, fs, IS, OOS

earn = ~pd.Series(earnings_block(bt.sessions), sess)
for name, calls in (('live calls', rules(bt, 'QQQ')['down+intra']), ('no calls', {})):
    e, log = wheel(bt, 'QQQ', calls, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=earn)[:2]
    e = e.reindex(sess).ffill()
    held, opt = pd.Series(False, sess), pd.Series(False, sess)
    for l in log:
        if l[1] == 'assigned':
            held[l[0]:] = True
        elif l[1] == 'called away':
            held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = False
        elif l[1] in ('sold P', 'sold C'):
            opt[l[0]:pd.Timestamp(l[4])] = True
    hn = held & ~opt
    W.E0, W.held, W.HN = e, held, hn
    g = W.path(hn, k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)[0]
    print(f"{name}: wheel {fs(e)} edge {edge(e, 'all'):+6.2f} | + spread {fs(g)} edge {edge(g, 'all'):+6.2f} IS {edge(g[IS], 'is'):+6.2f} "
          f"OOS {edge(g[OOS], 'oos'):+6.2f} | held {held.mean():.0%}, spread days {hn.mean():.0%}", flush=True)
