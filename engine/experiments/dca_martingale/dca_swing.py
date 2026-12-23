# DCA / martingale on the scanner BUY signals (1999+). Buy 1 unit at the next open; add units when the close falls to each step;
# exit when the high reaches average cost * (1 + tp), else at the time limit. Return = P&L / max capital committed.
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd, yfinance as yf
from swing_scanner import ST, scan
px = yf.download(ST, period="max", auto_adjust=True, progress=False, group_by="ticker")
SIG = []
for t in ST:
    b = px[t].dropna(); b = b[b.index >= '1998-01-01']
    if len(b) < 300: continue
    for d, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if pd.Timestamp(d).year >= 1999 and i + 2 < len(b): SIG.append((t, i, b.Open.values, b.High.values, b.Close.values, pd.Timestamp(d)))
print(len(SIG), 'signals (current-member universe: survivor bias, see PIT notes)')
def run(steps, units, tp, H):
    out = []
    for t, i, o, h, c, d in SIG:
        e = o[i + 1]; q = [units[0]]; cost = [e * units[0]]; k = 1; end = min(i + H, len(c) - 1)
        res = None
        for j in range(i + 1, end + 1):
            avg = sum(cost) / sum(q)
            if j > i + 1 and h[j] >= avg * (1 + tp): res = (avg * (1 + tp), j); break
            while k < len(steps) and c[j] <= e * (1 + steps[k]):
                q.append(units[k]); cost.append(c[j] * units[k]); k += 1
        if res is None: res = (c[end], end)
        pnl = res[0] * sum(q) - sum(cost); cap = sum(cost)
        out.append(dict(ret=pnl / (e * sum(units)), ret_used=pnl / cap, used=cap / (e * sum(units)), days=res[1] - i, adds=k - 1, year=d.year))
    return pd.DataFrame(out)
CFG = {
 'one shot (1 unit), +10% / 21d':           ([0], [1], .10, 21),
 'one shot, +10% / 42d':                     ([0], [1], .10, 42),
 'DCA 3 equal: 0/-10/-20%, +10% avg / 42d':  ([0, -.10, -.20], [1, 1, 1], .10, 42),
 'DCA 3 equal: 0/-7/-14%, +7% avg / 42d':    ([0, -.07, -.14], [1, 1, 1], .07, 42),
 'martingale 1/2/4: 0/-10/-20%, +10% / 42d': ([0, -.10, -.20], [1, 2, 4], .10, 42),
 'martingale 1/2/4: 0/-7/-14%, +5% / 42d':   ([0, -.07, -.14], [1, 2, 4], .05, 42),
 'martingale 1/2/4/8: 0/-8/-16/-24%, +5% / 63d': ([0, -.08, -.16, -.24], [1, 2, 4, 8], .05, 63),
}
pd.set_option('display.width', 220)
rows = []
for n, cfg in CFG.items():
    R = run(*cfg); a, b2 = R[R.year < 2013], R[R.year >= 2013]
    rows.append(dict(rule=n, win=f"{(R.ret > 0).mean():.0%}", on_budget=f"{R.ret.mean():+.1%}", per_day=f"{(R.ret / R.days).mean() * 100:.2f}%",
                     worst_budget=f"{R.ret.min():+.0%}", p5=f"{R.ret.quantile(.05):+.0%}", used=f"{R.used.mean():.0%}", days=round(R.days.mean()),
                     halves=f"{a.ret.mean():+.1%} / {b2.ret.mean():+.1%}"))
print(pd.DataFrame(rows).to_string(index=False))
print("\non_budget = P&L / full budget (all units at the entry price); used = average share of the budget actually deployed")
