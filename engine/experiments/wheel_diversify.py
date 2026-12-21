"""Sharpe-3 search: plain wheels on non-QQQ underlyings (GLD, TLT, XLE, IWM, or env TICKERS / RULES / OUT; 'down' and 'down+intra' call rules, 0.25-delta puts),
daily equity next to the live stack (engine/.cache/stack_equity.csv, 'A+3D take 4x, wait'): Sharpe, correlation, IS-picked overlay.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore -m engine.experiments._run_cached engine/experiments/wheel_diversify.py"""
import dataclasses, os
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules

E = {}
for tk in os.environ.get("TICKERS", "GLD TLT XLE IWM").split():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", tk)), "2020-03-02")
    R = rules(bt, tk)
    for name in os.environ.get("RULES", "down down+intra").split():
        eq, _ = wheel(bt, tk, R[name])
        E[f"{tk} {name}"] = eq
        print(tk, name, eq.index[0], eq.iloc[-1], flush=True)
pd.DataFrame(E).to_csv(os.environ.get("OUT", "engine/reports/wheel_diversify_equity.csv"))
