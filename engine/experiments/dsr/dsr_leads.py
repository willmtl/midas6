"""Deflated Sharpe of the open leads, after dsr_main.md (noise band has weight 0 in main, so it is added at 0.3, its sleeve size). Mix leads are scored on the daily difference vs the adopted main (is the
improvement itself more than search luck?) and as the full candidate. Buyback MOO->MOC is scored per trade (official open -> close
minus SPY, 10 bp). Borrow-stress dip (n 13-14) is skipped: too few trades for any Sharpe test.
Usage: python -W ignore -m engine.experiments.dsr.dsr_leads > engine/reports/dsr_leads.txt"""
from engine.experiments.dsr.dsr_main import *
cut = lambda f, a, b: (lambda s: s[s.index(a):s.index(b)])(open(f'engine/experiments/swing_wheel/{f}').read())
exec(cut('goal_rotation.py', 'def tr(', 'print(f"\\nphase'))
exec(cut('goal_rotation.py', 'def sleeve', 'print("\\n== 3.'))
M6 = mult
exec(cut('goal_dollar.py', "u = D_.bars('UUP'", 'print("\\n== 1.'))
e1 = evp(W1, Gv, mult)
drow("main (adopted)", e1)

c = {f"GLD {h:.0%} always": e1 + sleeve(np.full(len(ix), h), ret('GLD')) for h in (.1, .2)}
md = legs(c63 > .02, 0); wd, _ = fitw(Gv, md); c["BTC legs off while UUP 63d > +2%"] = evp(wd, Gv, md)
j = list(O.columns).index('noise long'); w = W1.copy(); w[j] = .3; c["main + noise band 0.3"] = evp(w, Gv, mult)
for lbl, e in c.items():
    print(f"\n== {lbl}"); drow("candidate", e); drow("candidate - main", e - e1)

import pandas as pd
b = pd.read_csv('engine/reports/buyback_authsize_exec_rows.csv').dropna(subset=['open', 'close', 'spy_open', 'spy_close'])
b['net'] = b.close / b.open - b.spy_close / b.spy_open - .001
oos = pd.to_datetime(b.day) >= '2021-01-01'
print("\n== buyback auth >= 5% mcap, MOO -> MOC minus SPY, per trade (Sharpe per trade, not annualized)")
for part, x in (("all", b.net), ("IS < 2021", b.net[~oos]), ("OOS 2021+", b.net[oos]),
                ("all ex top 10", b.net.sort_values().iloc[:-10])):
    x = x.to_numpy()
    print(f"{part:14s} n {len(x):3d} mean {x.mean() * 1e4:5.1f} bp Sh/trade {x.mean() / x.std():5.3f} | " +
          " ".join(f"N{N}: hurdle {h:5.3f} DSR {p:.3f}" for N in NS for h, p in [dsr(x, N)]))
