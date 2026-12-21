# Live wheel EOD vs 15:50 QQQ chains: yearly returns, sales per year, 2026 trade paths side by side (2026-12-20).
import dataclasses, os, sys, pandas as pd, engine.data as D
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block
_c = D.chain_eod
def ce(tk, year, max_dte=60):
    os.environ["QUOTE"] = "15:50" if tk == "QQQ" and MODE == "1550" else ""
    try: return _c(tk, year, max_dte)
    finally: os.environ.pop("QUOTE")
D.chain_eod = ce
out = {}
for MODE in ("eod", "1550"):
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    eq, log = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
    L = pd.DataFrame([r[:4] for r in log if len(r) >= 4 and str(r[1]).startswith("sold")], columns=["d", "a", "k", "prem"])
    L["y"] = pd.DatetimeIndex(L.d).year
    out[MODE] = (eq.resample("YE").last().pct_change().fillna(eq.resample("YE").last().iloc[0] / eq.iloc[0] - 1) * 100, L.groupby(["y", "a"]).agg(n=("k", "size"), prem=("prem", "mean")))
print(pd.concat({m: o[0] for m, o in out.items()}, axis=1).round(2).to_string())
print(pd.concat({m: o[1] for m, o in out.items()}, axis=1).round(2).to_string())
LG = {}
for MODE in ("eod", "1550"):
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    eq, log = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
    LG[MODE] = ([tuple(r[:4]) for r in log if pd.Timestamp(r[0]) >= pd.Timestamp("2025-12-01")], eq["2025-12-31":].resample("ME").last().pct_change() * 100)
print(pd.concat({m: v[1] for m, v in LG.items()}, axis=1).round(2).to_string())
for a, b in zip(*[v[0] for v in LG.values()]):
    print(str(a)[:70].ljust(72), str(b)[:70], "" if a == b else "<<")
