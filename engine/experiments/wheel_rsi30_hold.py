"""Investigate 'hold QQQ instead of the wheel when RSI(14) < 30' (wheel_vs_hold screen: 1.90 vs live 1.81 EOD, 1.73 vs 1.63 15:50).
Episodes one by one (QQQ vs wheel return while held) and exit variants. Signal at the close, QQQ return from the next session.
shortcut: splices daily returns (wheel.py has no buy-shares step); ignores buying back the open put and the switch; mid fills. 2026-12-20."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
eq, _ = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
C = bt.t["QQQ"].close
w = eq.pct_change().dropna(); q = C.pct_change().reindex(w.index)
d = C.diff(); RSI = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())).reindex(w.index)
def hold(entry, out):                       # in QQQ from the session after RSI < entry until the session after `out` fires
    on, n, r = [], 0, False
    for i, v in enumerate(RSI):
        on.append(r); n = n + 1 if r else 0
        r = (r and not out(v, n)) or v < entry
    return pd.Series(on, w.index)
def st(r): return "%.2f / %.2f / %.2f" % ((((1 + r).prod() ** (252 / len(r)) - 1) * 100), r.mean() / r.std() * np.sqrt(252), ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
X = {"while RSI < 30": (30, lambda v, n: v >= 30), "until RSI > 40": (30, lambda v, n: v > 40), "until RSI > 50": (30, lambda v, n: v > 50),
     "5 sessions": (30, lambda v, n: n >= 5), "10 sessions": (30, lambda v, n: n >= 10), "20 sessions": (30, lambda v, n: n >= 20),
     "RSI < 25, until RSI > 50": (25, lambda v, n: v > 50), "RSI < 35, until RSI > 50": (35, lambda v, n: v > 50)}
rows, H = [("wheel (live)", 0, 0, st(w), st(w[:"2023"]), st(w["2024":]))], {}
for k, (e, o) in X.items():
    on = H[k] = hold(e, o); r = w.where(~on, q)
    rows.append((f"hold QQQ {k}", int((on & ~on.shift(1, fill_value=False)).sum()), int(on.sum()), st(r), st(r[:"2023"]), st(r["2024":])))
def eps(on):
    g = (on != on.shift(fill_value=False)).cumsum()[on]
    return pd.DataFrame([dict(start=x.index[0].date(), end=x.index[-1].date(), days=len(x), RSI_in=round(RSI.shift(1)[x.index[0]], 1),
                              QQQ=round(((1 + q[x.index]).prod() - 1) * 100, 2), wheel=round(((1 + w[x.index]).prod() - 1) * 100, 2)) for _, x in on.groupby(g[on])]).assign(edge=lambda t: t.QQQ - t.wheel)
txt = (__doc__ + "\n\nCAGR / Sharpe / max DD (%)\n" + pd.DataFrame(rows, columns=["rule", "episodes", "days", "all", "IS 2020-23", "OOS 2024+"]).to_string(index=False))
for k in ("while RSI < 30", "until RSI > 50"):
    E = eps(H[k]); txt += f"\n\nEpisodes, hold QQQ {k} (% over the episode)\n" + E.to_string(index=False) + f"\nedge > 0 in {(E.edge > 0).sum()}/{len(E)}, sum {E.edge.sum():.2f}"
open("engine/reports/wheel_rsi30_hold.txt", "w").write(txt + "\n"); print(txt)
