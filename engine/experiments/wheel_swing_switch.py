"""Swing signal vs the live QQQ wheel alone. Signals: the scanner's playbook BUY rules on the PIT top-100 universe
(backend/swing_dump.py -> engine/.cache/swing_trades.csv; next open, +20% / 21 sessions / no stop). Switch: at the
signal close, liquidate the wheel (open option bought back at that session's ask, shares sold), buy that day's signals
equal weight at the next open, hold each to its own exit (cash after), restart the wheel (fresh 0.20 put) at the last
exit's close; signals during a hold are skipped. 0.1% cost per stock trade each way. Plus per signal: trade return vs
the wheel's return over the same sessions. shortcut: stock entry at the open after the 15:50 liquidation (overnight gap
ignored as cash). 2026-12-21."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
DOC = __doc__
CAP, COST = 422_594, 0.001
def run(start, cap):
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), start)
    return WH.wheel(bt, "QQQ", calls=WH.rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5,
                    cap=cap, puts=~WH.earnings_block(bt.sessions), marks=True)[0]
e0 = run("2020-03-02", CAP); sess = e0.index
T = pd.read_csv('engine/.cache/swing_trades.csv', parse_dates=['d_in', 'd_out'])
T = T[(T.d_in > sess[1]) & T.d_in.isin(sess) & T.d_out.isin(sess)]
T['sig'] = [sess[sess.get_loc(d) - 1] for d in T.d_in]
def st(x):
    r = x.pct_change().dropna(); f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
def basket(g, v):                                     # value path from the entry open to the last exit's close
    idx = sess[sess.get_loc(g.d_in.iloc[0]):sess.get_loc(g.d_out.max()) + 1]; val = pd.Series(0.0, idx)
    for _, x in g.iterrows():
        p = np.array(x.path.split(), float); p[-1] = 1 + x.r
        s = pd.Series(p, sess[sess.get_loc(x.d_in):sess.get_loc(x.d_in) + len(p)]).reindex(idx).ffill()
        s[s.index >= x.d_out] = (1 + x.r) * (1 - COST)
        val += v / len(g) * (1 - COST) * s
    return val
def switch(T):
    out, start, cap, n = [], sess[0], CAP, 0
    while True:
        w = run(start, cap); d0 = next((d for d in T.sig if d > start and d < sess[-1]), None)
        if d0 is None: out.append(w); break
        g = T[T.sig == d0]; val = basket(g, w[d0]); n += 1
        out += [w[:d0], val]
        if val.index[-1] >= sess[-1]: break
        start, cap = val.index[-1], val.iloc[-1]
    x = pd.concat(out); return x[~x.index.duplicated(keep='last')], n
out = [DOC, f"{'':44s} full 2020-03..        | IS 2020-23            | OOS 2024+", f"{'live wheel alone, no switch':44s} {st(e0)}"]
for lbl, m in (('switch on 4% day signals (2nd dip rules)', T.rule.str.contains('4%')), ('switch on all playbook signals (+ RSI<25)', T.rule.notna())):
    x, n = switch(T[m]); out.append(f"{lbl:44s} {st(x)}   switches {n}")
    g = T[m]; wr = np.array([e0[d1] / e0[d0] - 1 for d0, d1 in zip(g.sig, g.d_out)])
    out.append(f"  per signal ({len(g)}, {g.t.nunique()} names): trade mean {g.r.mean()*100:.2f}% median {g.r.median()*100:.2f}% win {(g.r>0).mean()*100:.0f}% worst {g.r.min()*100:.1f}%"
               f" | wheel same sessions mean {wr.mean()*100:.2f}% worst {wr.min()*100:.1f}% | trade beats wheel {(g.r.values > wr).mean()*100:.0f}%")
print('\n'.join(out)); open('engine/reports/wheel_swing_switch.txt', 'w').write('\n'.join(out) + '\n')
