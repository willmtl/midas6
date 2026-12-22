"""User 2026-12-18: "sometimes it's better to hold any stock in QQQ". Per year wheel vs QQQ buy and hold, and a no-leverage switch:
hold QQQ shares on net-liquidity-up weeks, run the wheel otherwise (and the reverse as control).
shortcut: return splice of two continuously run books, ignores the cost of closing puts / buying shares at each switch (~25 switches/yr).
  deck-stack exec backend -- python -m engine.experiments.wheel_netliq_hold"""
import engine.data as D, engine.backtest as BK
# ThetaData login fails: pin data to the 2026-12-16 cache instead of re-fetching the running year
_k = D._year_key
D._year_key = lambda kind, tk, year: (f"{kind}/{tk}/" + max(p.stem for p in (D.ROOT / kind / tk).glob(f"{year}*.parquet"))
                                      if year == 2026 else _k(kind, tk, year))
_i = BK.Backtest.__init__
BK.Backtest.__init__ = lambda s, *a, **k: _i(s, *a, **{'end': '2026-12-16', **k})
import pandas as pd
from engine.experiments.wheel import stats
from engine.experiments.income_etfs import total_return
from engine.experiments.wheel_leads_combo import run, IS, OOS, sess, liq_up, edge, bt

fs = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
oos = lambda e: e[e.index >= e[IS].index[-1]]   # OOS from the last IS close: keeps the first 2024 session's return
w = run()[0].pct_change().fillna(0)
q = total_return('QQQ', '2019-12-01')[0].reindex(sess).ffill().pct_change().fillna(0)   # total return: the held shares get dividends
on = liq_up.shift(1).fillna(False).astype(bool)                       # yesterday's signal for today's return
books = {"wheel": w, "QQQ buy and hold": q, "QQQ on up wks, wheel else": q.where(on, w), "wheel on up wks, QQQ else": w.where(on, q),
         "QQQ on up wks, cash else": q.where(on, 0.0)}
eq = {k: (1 + r).cumprod() for k, r in books.items()}
print("cagr / sharpe / max dd | edge vs levered wheel | IS | OOS")
for k, e in eq.items():
    s = stats(e); print(f"  {k:28s} {fs(s)} | {edge(s):+6.2f} | {fs(stats(e[IS]))} | {fs(stats(oos(e)))}")
print("year %:", pd.DataFrame({k: (1 + r).groupby(r.index.year).prod().sub(1).mul(100).round(1) for k, r in books.items()}).to_string())
