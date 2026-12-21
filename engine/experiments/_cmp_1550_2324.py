# Live wheel EOD vs 15:50: why 2023-24 trail at 15:50. Monthly returns and log actions per year, side by side (2026-12-20).
import dataclasses, os, pandas as pd, engine.data as D
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block
_c = D.chain_eod
def ce(tk, year, max_dte=60):
    os.environ["QUOTE"] = "15:50" if tk == "QQQ" and MODE == "1550" else ""
    try: return _c(tk, year, max_dte)
    finally: os.environ.pop("QUOTE")
D.chain_eod = ce
R = {}
for MODE in ("eod", "1550"):
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    eq, log = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
    L = pd.DataFrame([r[:4] for r in log if len(r) >= 4], columns=["d", "a", "k", "x"])
    L["y"], L["a"] = pd.DatetimeIndex(L.d).year, L.a.astype(str).str.split().str[0]
    R[MODE] = (eq["2022-12-30":"2024-12-31"].resample("ME").last().pct_change() * 100, L[L.y.isin([2023, 2024])].groupby(["y", "a"]).size(), log, eq)
import numpy as np
X = ['2023-01', '2023-09', '2024-06', '2026-03', '2026-04', '2026-05']   # the assignment-path months
def st(r): return pd.Series({'cagr': ((1 + r).prod() ** (252 / len(r)) - 1) * 100, 'sharpe': r.mean() / r.std() * np.sqrt(252)})
for m, v in R.items():
    r = v[3].pct_change().dropna(); k = ~r.index.strftime('%Y-%m').isin(X)
    for nm, a, b in (('all', None, None), ('IS', None, '2023-12-31'), ('OOS', '2024-01-01', None)):
        print(m, nm, st(r[a:b]).round(2).tolist(), 'ex-path', st(r[k][a:b]).round(2).tolist())
P = {'2023-01': 'eod', '2024-06': '1550', '2026-03': '1550', '2026-04': '1550', '2026-05': '1550'}   # path month -> the version that kept selling puts
rr = {m: v[3].pct_change().dropna() for m, v in R.items()}
for m, r in rr.items():
    r = r.copy(); ym = r.index.strftime('%Y-%m')
    for mo, src in P.items(): r[ym == mo] = rr[src][ym == mo]
    for nm, a, b in (('all', None, None), ('IS', None, '2023-12-31'), ('OOS', '2024-01-01', None)):
        print(m, nm, 'puts-path', st(r[a:b]).round(2).tolist())
print(pd.concat({m: v[0] for m, v in R.items()}, axis=1).assign(gap=lambda t: t["1550"] - t.eod).round(2).to_string())
print(pd.concat({m: v[1] for m, v in R.items()}, axis=1).to_string())
for lo, hi in (("2022-12-28", "2023-01-31"), ("2023-08-20", "2023-10-05"), ("2024-05-25", "2024-07-03")):
    for m, v in R.items():
        print(m, lo, hi)
        for r in v[2]:
            if lo <= str(r[0])[:10] <= hi: print("  ", str(r[0])[:10], *[round(x, 2) if isinstance(x, float) else x for x in r[1:]])
