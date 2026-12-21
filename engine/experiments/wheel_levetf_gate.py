"""Final QQQ wheel with a leveraged-ETF sentiment put gate (levetf_sentiment.py: after the UVXY share of UVXY + SVXY
dollar volume is unusually low, z < -1 against its trailing 60 days ("greed"), QQQ earned nothing over the next 5 days;
after z > 1 ("fear") it did best). No new puts in the 5 sessions after greed; also puts only after fear, and the
SQQQ / TQQQ version. Read at the close. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_levetf_gate.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine import data
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
t = bt.t['QQQ']
c, v = t.ind.adj, t.bars['volume']
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))


def z(bull, bear):
    dv = {tk: (lambda b: b.close * b.volume)(data.bars(tk, '2016-01-01')) for tk in (bull, bear)}
    sh = (dv[bear] / (dv[bull] + dv[bear])).dropna()
    return ((sh - sh.rolling(60).mean().shift()) / sh.rolling(60).std().shift()).reindex(sess)


print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':40s} {run()}")
for lab, zz in (('UVXY/SVXY', z('SVXY', 'UVXY')), ('SQQQ/TQQQ', z('TQQQ', 'SQQQ'))):
    greed = (zz < -1).astype(float).rolling(5).max().fillna(0).astype(bool)
    fear = (zz > 1).astype(float).rolling(5).max().fillna(0).astype(bool)
    print(f"  {f'{lab}: no puts 5d after greed':40s} {run(puts=~skip & ~greed)}  gated {greed.mean():.0%}")
    print(f"  {f'{lab}: puts only 5d after fear':40s} {run(puts=~skip & fear)}")
