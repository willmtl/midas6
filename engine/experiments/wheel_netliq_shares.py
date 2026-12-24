"""User 2026-12-18: "would it not be better to just buy stocks on those weeks / we need to find a way to switch to shares".
On net-liquidity-up weeks hold shares (QQQ, QLD 2x, TQQQ 3x, half QQQ + half wheel), run the live wheel otherwise; no margin.
Diagnostic first: mean daily return of wheel vs QQQ on up vs down days. 0.10% cost per switch (close puts / sell shares).
shortcut: return splice of two continuously run books, the switch cost is a flat guess.
  deck-stack exec backend -- python -m engine.experiments.wheel_netliq_shares"""
import engine.data as D, engine.backtest as BK
# ThetaData login fails: pin data to the 2026-12-16 cache instead of re-fetching the running year
_k = D._year_key
D._year_key = lambda kind, tk, year: (f"{kind}/{tk}/" + max(p.stem for p in (D.ROOT / kind / tk).glob(f"{year}*.parquet"))
                                      if year == 2026 else _k(kind, tk, year))
_i = BK.Backtest.__init__
BK.Backtest.__init__ = lambda s, *a, **k: _i(s, *a, **{'end': '2026-12-16', **k})
import pandas as pd
from engine.experiments.wheel import stats
from engine.experiments.income_etfs import total_return   # adj_close is split-only: dividends via total_return
from engine.experiments.wheel_leads_combo import run, IS, OOS, sess, liq_up, edge

fs = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
oos = lambda e: e[e.index >= e[IS].index[-1]]   # OOS from the last IS close: keeps the first 2024 session's return
w = run()[0].pct_change().fillna(0)
px = {t: total_return(t, '2019-12-01')[0].reindex(sess).ffill().pct_change().fillna(0) for t in ('QQQ', 'QLD', 'TQQQ')}
on = liq_up.shift(1).fillna(False).astype(bool)                       # yesterday's signal for today's return
sw = on.ne(on.shift(1)) & (on.index != on.index[0])
print(f"up days {on.mean():.0%}, switches/yr {sw.sum() / (len(sw) / 252):.1f}")
for nm, r in (('wheel', w), ('QQQ', px['QQQ'])):
    print(f"mean daily % {nm:5s}: up {r[on].mean() * 100:.3f}  down {r[~on].mean() * 100:.3f}")
books = {"wheel": w, **{f"{t} buy and hold": r for t, r in px.items()}}
for t, r in px.items():
    books[f"{t} on up wks, wheel else"] = r.where(on, w) - sw * 0.001
books["half QQQ + half wheel on up wks"] = (0.5 * px['QQQ'] + 0.5 * w).where(on, w) - sw * 0.0005
books["TQQQ always (control)"] = px['TQQQ']
print("book | cagr / sharpe / dd | edge | IS | OOS")
for k, r in books.items():
    e = (1 + r).cumprod()
    print(f"{k:34s} | {fs(stats(e))} | {edge(stats(e)):+6.2f} | {fs(stats(e[IS]))} | {fs(stats(oos(e)))}")
print("year %:", pd.DataFrame({k: (1 + r).groupby(r.index.year).prod().sub(1).mul(100).round(1) for k, r in books.items()}).T.to_string())
