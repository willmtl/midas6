"""Live QQQ wheel (diary.wheel_equity's configuration) started flat on 2026-10-06 (cash accrues T-bill interest from 2020, so read % not $; x 422,594 USD = 600k CAD) (user: "test the
wheel since october 6"), 2026-12-19. History from 2020-03 only feeds the call rules; no put is sold before the start.
Options at EOD mid (chain_eod); run with _run_1550.py (QUOTE=15:50) for 15:50 quotes once that cache covers the period.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/wheel_since.py"""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

T0, CAP = pd.Timestamp('2026-10-06'), 422_594
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
eq, log = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5,
                cap=CAP, puts=~earnings_block(bt.sessions) & (pd.DatetimeIndex(bt.sessions) >= T0))
eq = eq[eq.index >= T0 - pd.Timedelta(days=1)]
S = bt.t['QQQ'].close[eq.index]
w = pd.DataFrame({'equity': eq, 'QQQ': S}).resample('W-FRI').last()
w['week $'] = w.equity.diff().fillna(w.equity.iloc[0] - eq.iloc[0]); w['week %'] = 100 * w['week $'] / w.equity.shift().fillna(eq.iloc[0])
w['QQQ %'] = 100 * w.QQQ.pct_change().fillna(w.QQQ.iloc[0] / S.iloc[0] - 1)
dd = (eq / eq.cummax() - 1).min()
txt = (__doc__.split('\n  deck')[0] + f"\n\n{eq.index[0]:%Y-%m-%d} -> {eq.index[-1]:%Y-%m-%d}: {eq.iloc[0]:,.0f} -> {eq.iloc[-1]:,.0f} USD "
       f"({100 * (eq.iloc[-1] / eq.iloc[0] - 1):+.2f}%), QQQ {100 * (S.iloc[-1] / S.iloc[0] - 1):+.2f}%, max DD {100 * dd:.2f}%\n\n"
       + w.round(2).to_string() + "\n\nlast trades:\n" + pd.DataFrame(log).tail(25).to_string())
open('engine/reports/wheel_since.txt', 'w').write(txt + '\n'); print(txt)
