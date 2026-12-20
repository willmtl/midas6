"""Live QQQ wheel (put 0.20 / call 0.50, 7 days, +roll, earnings skip; wheel_all_leads.py) priced on the 16:15 closing
NBBO vs the 15:50 NBBO (QUOTE=15:50: data.chain_at, spot = last 5-min bar before 15:50), with hold-to-expiry (no roll)
and take-profit variants. Run once per quote time:
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_1550.py
  deck-stack exec backend -- env PYTHONPATH=/app QUOTE=15:50 THETADATA_API_KEY=... python -u engine/experiments/wheel_1550.py"""
import dataclasses, os
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block, stats

bt = Backtest(dataclasses.replace(Config(), universe=('QQQ',)), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
base = dict(dte=7, exp_same=True, cd=0.5, cap=208_627, puts=~pd.Series(earnings_block(bt.sessions), sess))
print(f"QQQ wheel, options at {os.environ.get('QUOTE', '16:15 (EOD)')}")
for name, roll, kw in (('live (+roll)', True, {}), ('hold to expiry (no roll)', False, {}),
                       ('+roll, take 50% puts+calls', True, dict(take=0.5)), ('+roll, take 50% calls', True, dict(take=0.5, take_rights='C'))):
    e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], roll, 0.20, **base, **kw)[0]
    print(f"  {name:28s} " + " ".join(f"{k} {100 * v:.2f}" if k != 'sharpe' else f"{k} {v:.2f}" for k, v in stats(e.reindex(sess).ffill()).items()), flush=True)
