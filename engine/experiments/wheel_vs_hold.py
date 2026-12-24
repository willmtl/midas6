"""Live QQQ wheel vs buy-and-hold QQQ: by year, and a screen of 'hold QQQ instead of wheeling when <signal>' (yesterday's signal
picks today's daily return). User: "any time we should just buy and hold the stock instead", 2026-12-20. Mid, 422,594 USD.
shortcut: splices daily returns, ignores the cost of switching and the wheel's open position; a winner needs a real backtest."""
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.income_etfs import total_return

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
eq, _ = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
C = bt.t["QQQ"].close
w, q = eq.pct_change().dropna(), total_return("QQQ", "2020-01-01")[0].pct_change().reindex(eq.index).dropna()   # C is price-only: B&H gets its dividends
w, q = w.align(q, join="inner")
d = C.diff(); RSI = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())
H = C.rolling(252, min_periods=1).max()
SIG = {"QQQ > SMA50 > SMA200": (C > C.rolling(50).mean()) & (C.rolling(50).mean() > C.rolling(200).mean()),
       "QQQ < SMA200": C < C.rolling(200).mean(), "RSI(14) < 30": RSI < 30, "RSI(14) < 40": RSI < 40,
       ">10% under 52w high": C < 0.9 * H, ">20% under 52w high": C < 0.8 * H, "QQQ +5% in 20d": C > 1.05 * C.shift(20)}
def st(r): return "%.2f / %.2f / %.2f" % ((((1 + r).prod() ** (252 / len(r)) - 1) * 100), r.mean() / r.std() * np.sqrt(252), ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
Y = pd.DataFrame({"wheel %": (1 + w).groupby(w.index.year).prod() - 1, "QQQ %": (1 + q).groupby(q.index.year).prod() - 1}) * 100
rows = [("wheel (live)", 0, st(w), st(w[:"2023"]), st(w["2024":])), ("buy and hold QQQ", 100, st(q), st(q[:"2023"]), st(q["2024":]))]
for k, g in SIG.items():
    on = g.shift(1).reindex(w.index).fillna(False).astype(bool); r = w.where(~on, q)
    rows.append((f"hold QQQ when {k}", round(on.mean() * 100), st(r), st(r[:"2023"]), st(r["2024":])))
txt = (__doc__ + "\n\nBy year (%)\n" + Y.assign(diff=Y["wheel %"] - Y["QQQ %"]).round(2).to_string()
       + "\n\nCAGR / Sharpe / max DD (%)\n" + pd.DataFrame(rows, columns=["rule", "% days in QQQ", "all", "IS 2020-23", "OOS 2024+"]).to_string(index=False))
open("engine/reports/wheel_vs_hold.txt", "w").write(txt + "\n"); print(txt)
