"""Best combo CAGR (no liquidation risk) S5+D = live wheel + held-shares 0.20/0.05 put spread + 1% double calendar, plus hold QQQ while RSI(14) < 30.
shortcut: splices daily returns (whole account in QQQ on signal days, overlays paused); ignores the switch and buying back open options; mid fills. 2026-12-20."""
import numpy as np, pandas as pd
DOC = __doc__                                        # exec below overwrites __doc__
src = open('engine/experiments/wheel_combo_full.py').read()
exec(src.split('q = bt.t')[0])                       # e (live wheel), pS['S5'], pD
C = bt.t['QQQ'].close
d = C.diff(); RSI = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())
q = C.pct_change().reindex(e.index).fillna(0)
def st(x):
    r = x.pct_change().dropna(); f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
out = [DOC, "CAGR / Sharpe / max DD (%)  [all | IS 2020-23 | OOS 2024+]"]
for name, x in (('live wheel', e), ('S5+D', e + pS['S5'] + pD)):
    out.append(f"{name:28s} {st(x)}")
    for t in (30, 32):
        on = (RSI < t).shift(1, fill_value=False).reindex(e.index, fill_value=False)
        out.append(f"{name + f' + hold RSI < {t}':28s} {st(x.iloc[0] * (1 + x.pct_change().fillna(0).where(~on, q)).cumprod())}")
open('engine/reports/wheel_combo_rsi30.txt', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[1:]))
