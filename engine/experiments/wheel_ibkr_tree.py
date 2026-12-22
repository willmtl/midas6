"""Final wheel with IBKR's option model: 100-step American binomial tree with discrete dividends for IV and delta
(IV_MODEL=tree) vs the European Black-Scholes default. Same strikes rule (0.20-delta 7d puts, 0.50-delta calls).
  deck-stack exec backend -- env PYTHONPATH=/app IV_MODEL=tree python engine/experiments/wheel_ibkr_tree.py"""
import dataclasses, os, time, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623
t0 = time.time()
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); blk = earnings_block(sess); call = rules(bt, 'QQQ')['down+intra']
e = wheel(bt, 'QQQ', call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~blk)
e = e[0] if isinstance(e, tuple) else e
print(os.environ.get('IV_MODEL', 'bs'), {k: round(v * (1 if k == 'sharpe' else 100), 2) for k, v in stats(e).items()},
      f'{time.time() - t0:.0f}s')
# chosen strikes, for a per-trade comparison between the two runs
t = bt.t['QQQ']
rows = [(d, r, g.loc[(g.delta.abs() - (0.2 if r == 'P' else 0.5)).abs().idxmin(), ['strike', 'iv', 'delta']].tolist())
        for (d, r), g in t._surf.items() if g is not None and not g.empty for g in [g[(g.dte >= 5) & (g.dte <= 9)]] if not g.empty]
_dst = f"engine/.cache/ibkr_tree_{os.environ.get('IV_MODEL', 'bs')}.parquet"
_tmp = str(_dst) + ".tmp"
pd.DataFrame([(d, r, *x) for d, r, x in rows], columns=['date', 'right', 'strike', 'iv', 'delta']).to_parquet(
    _tmp)
os.replace(_tmp, _dst)
