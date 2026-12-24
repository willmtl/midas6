"""User 2026-12-18 (now CAGR-first): explore the net-liquidity put lever (WALCL - TGA - RRP, 4-week log change > 0) on the live wheel.
1. size grid: puts hi on liquidity-up weeks, lo otherwise, edge = CAGR minus constant leverage at the same max DD
2. year by year vs constant leverage at the same average leverage
3. outside the 2020+ options sample: Nasdaq Composite (FRED NASDAQCOM) next-week return by liquidity regime 2003+, by era
  deck-stack exec backend -- python -m engine.experiments.wheel_netliq_explore"""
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
from engine.experiments.wheel_leads_combo import run, IS, OOS, sess, liq, liq_up, edge, f0

fs = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
yr = lambda e: e.resample('YE').last().pct_change().fillna(e.resample('YE').last().iloc[0] / e.iloc[0] - 1).mul(100).round(1)
print(f"liquidity up {liq_up.mean():.0%} of sessions; cagr / sharpe / max dd | edge | IS | OOS")
cons = {}
for hi, lo in ((1.5, 1.0), (2.0, 1.0), (2.0, 1.5), (2.5, 1.5), (2.5, 1.0), (1.5, 0.5)):
    e, _ = run(lev=pd.Series(np.where(liq_up, hi, lo), sess))
    avg = round(float(np.where(liq_up, hi, lo).mean()), 2)
    c = cons[avg] if avg in cons else cons.setdefault(avg, run(lev=avg)[0])   # a Series has no truth value
    s = stats(e)
    print(f"  {hi}/{lo} (avg {avg}) {fs(s)} | {edge(s):+5.2f} | {fs(stats(e[IS]))} | {fs(stats(e[OOS]))}   const {avg}: {fs(stats(c))}", flush=True)
    print("    year switch:", dict(yr(e)), "\n    year const: ", dict(yr(c)), flush=True)

# out of sample in time: Nasdaq Composite weekly (Fri-Fri) return after liquidity up vs down weeks, 2003+
nq = f0('NASDAQCOM')
w = nq.resample('W-FRI').last()
r = np.log(w).diff().shift(-1) * 100                         # next week's return, signal known at Friday close
sig = (liq.diff(4) > 0).reindex(w.index, method="ffill").fillna(False).astype(bool)
for a, b in (('2003', '2008'), ('2009', '2014'), ('2015', '2019'), ('2020', '2026'), ('2003', '2026')):
    x, s = r[a:b].dropna(), sig[a:b]
    up, dn = x[s[x.index]], x[~s[x.index]]
    t = (up.mean() - dn.mean()) / np.sqrt(up.var() / len(up) + dn.var() / len(dn))
    print(f"  NASDAQ {a}-{b}: up wk {up.mean():+.3f}% n {len(up)} | down wk {dn.mean():+.3f}% n {len(dn)} | t {t:+.2f}", flush=True)
