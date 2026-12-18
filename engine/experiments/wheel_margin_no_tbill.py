"""User 2026-12-18: no T-bill on idle cash, always use margin to sell extra puts. Live final wheel at put leverage 1.0-2.0x,
cash earning the T-bill rate (today) vs nothing (cash_free = all cash); borrowed cash pays T-bill + 1% either way.
  deck-stack exec backend -- python -m engine.experiments.wheel_margin_no_tbill"""
import engine.data as D, engine.backtest as BK
# ThetaData login fails: pin data to the 2026-12-16 cache instead of re-fetching the running year
_k = D._year_key
D._year_key = lambda kind, tk, year: (f"{kind}/{tk}/" + max(p.stem for p in (D.ROOT / kind / tk).glob(f"{year}*.parquet"))
                                      if year == 2026 else _k(kind, tk, year))
_i = BK.Backtest.__init__
BK.Backtest.__init__ = lambda s, *a, **k: _i(s, *a, **{'end': '2026-12-16', **k})
from engine.experiments.wheel import stats
from engine.experiments.wheel_leads_combo import run, IS, OOS

fs = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
print("cagr / sharpe / max dd | IS <=2023 | OOS 2024+")
for L in (1.0, 1.25, 1.5, 1.75, 2.0):
    for tb in (True, False):
        e, _ = run(lev=L, **({} if tb else {"cash_free": 1e12}))
        print(f"  lev {L:4.2f} {'T-bill ' if tb else 'no bill'} {fs(stats(e))} | {fs(stats(e[IS]))} | {fs(stats(e[OOS]))}", flush=True)
