"""Iron condors only when dealer gamma is positive (the X premium-selling rule): the SPXW 0DTE break-even condor book
(zerodte_breakeven_ic.py IV=1m MID=entry, mark stop fills; plus the 1s replay when beic_1s.py has run) split by the
prior session's SPY GEX sign (gex_regime.gex_series, known before the open). Book as there: day P&L / (50 x credit).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/gex_gate.py"""
import dataclasses
from pathlib import Path
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.gex_regime import gex_series

bt = Backtest(dataclasses.replace(Config(), universe=('SPY',)), '2020-03-02')
gex = gex_series(bt, 'SPY').sort_index()
prev = gex.shift(1)  # GEX at the prior close
sh = lambda r: r.mean() / r.std() * np.sqrt(252)
books = {'1m marks': pd.read_parquet('engine/.cache/zerodte_beic_0.12_30_SPXW_1m_midentry.parquet').query("fill == 'mark'")}
if Path('engine/.cache/beic_1s_lat1.parquet').exists():
    books['1s replay'] = pd.read_parquet('engine/.cache/beic_1s_lat1.parquet')
for name, x in books.items():
    dd = x.groupby('d').agg(pnl=('pnl', 'sum'), cr=('credit', 'sum'))
    ret = dd.pnl / (50 * dd.cr)
    g = prev.reindex(ret.index, method='ffill')
    print(f"\n[{name}] {len(ret)} days, prior-day GEX known on {g.notna().sum()}")
    for lab, m in (('every day', g.notna()), ('GEX>0', g > 0), ('GEX<0', g < 0)):
        r = ret[m]
        full = ret.where(m, 0)[g.notna()]  # flat on skipped days
        eq = (1 + full).cumprod()
        yrs = (full.index[-1] - full.index[0]).days / 365.25
        print(f"  {lab:9s} days {len(r):4d} mean {100 * r.mean():+.3f}%/day | book CAGR {100 * (eq.iloc[-1] ** (1 / yrs) - 1):+.1f}% "
              f"Sh {sh(full):.2f} IS {sh(full[full.index.year <= 2023]):.2f} OOS {sh(full[full.index.year >= 2024]):.2f} "
              f"DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():.1f}%")
