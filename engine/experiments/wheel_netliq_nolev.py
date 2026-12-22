"""User 2026-12-18: apply the net-liquidity signal (WALCL - TGA - RRP 4w log change > 0) without leverage, put size never above cash.
Levers at 1.0x: put delta up/down weeks, call delta up/down weeks, no new puts (or 0.5x) on liquidity-down weeks.
Edge = CAGR minus constant leverage at the same max DD; placebo = signal shifted 26/52/78 weeks (circular).
  deck-stack exec backend -- python -m engine.experiments.wheel_netliq_nolev"""
import engine.data as D, engine.backtest as BK
# ThetaData login fails: pin data to the 2026-12-16 cache instead of re-fetching the running year
_k = D._year_key
D._year_key = lambda kind, tk, year: (f"{kind}/{tk}/" + max(p.stem for p in (D.ROOT / kind / tk).glob(f"{year}*.parquet"))
                                      if year == 2026 else _k(kind, tk, year))
_i = BK.Backtest.__init__
BK.Backtest.__init__ = lambda s, *a, **k: _i(s, *a, **{'end': '2026-12-16', **k})
import numpy as np
import pandas as pd
from engine.experiments.wheel import stats
from engine.experiments.wheel_leads_combo import run, IS, OOS, sess, liq_up, edge, base

fs = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
oos = lambda e: e[e.index >= e[IS].index[-1]]   # OOS from the last IS close: keeps the first 2024 session's return
sw = lambda sig, a, b: pd.Series(np.where(sig, a, b), sess)
tests = lambda sig: {
    "put delta 0.30/0.20": dict(pd_=sw(sig, 0.30, 0.20)),
    "put delta 0.25/0.15": dict(pd_=sw(sig, 0.25, 0.15)),
    "put delta 0.20/0.10": dict(pd_=sw(sig, 0.20, 0.10)),
    "call delta 0.30/0.50": dict(cd=sw(sig, 0.30, 0.50)),
    "call delta 0.20/0.50": dict(cd=sw(sig, 0.20, 0.50)),
    "puts 1.0/0.5x": dict(lev=sw(sig, 1.0, 0.5)),
    "no puts on down wks": dict(puts=base['puts'] & sig),
    "put 0.30/0.20 + call 0.30/0.50": dict(pd_=sw(sig, 0.30, 0.20), cd=sw(sig, 0.30, 0.50)),
}
print("live 1.0x:", fs(stats(run()[0])))
print("cagr / sharpe / max dd | edge | IS | OOS | placebo edges (26/52/78 wk shift)")
for nm, k in tests(liq_up).items():
    e, _ = run(**k); s = stats(e)
    pl = [edge(stats(run(**tests(pd.Series(np.roll(liq_up.values, 5 * w), sess))[nm])[0])) for w in (26, 52, 78)]
    print(f"  {nm:32s} {fs(s)} | {edge(s):+5.2f} | {fs(stats(e[IS]))} | {fs(stats(oos(e)))} | {' '.join(f'{p:+.2f}' for p in pl)}", flush=True)
