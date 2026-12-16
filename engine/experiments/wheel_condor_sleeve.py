"""The Reddit lead (15:00 0DTE SPY 0.20-delta iron condor held to the close, zerodte.py rows, return on risk per trade)
as a sleeve next to the final wheel: equity return = wheel return + f x condor return on trade days, f = share of
equity at risk a day. Commission per condor = 4 legs x fee over the risk of a $1-wide SPY condor (~$83 at the ~$0.17
credit, RESEARCH_LOG). Edge vs the wheel's leverage frontier at equal DD, IS <= 2023 / OOS 2024+, and Sharpe."""
import pandas as pd
exec(open('engine/experiments/wheel_extra_put_wing.py').read().split('\nfor name, legs, k in')[0])

c = pd.read_parquet('engine/.cache/zerodte_SPY.parquet')
c = c[(c.te == '15:00') & (c.struct == 'condor') & (c.delta == .20) & (c.mgmt == 'hold')].set_index('d').r
c.index = pd.to_datetime(c.index)
print(f"condor trades {len(c)}, {c.index.min():%Y-%m-%d}..{c.index.max():%Y-%m-%d}, mean {c.mean():+.2%}, "
      f"corr with wheel day return {c.corr(E0.pct_change().reindex(c.index)):+.3f}")
w = E0.pct_change().fillna(0)
for fee in (0.0, 0.065, 0.25, 0.65):   # 0.065 ~ SPX 10-wide, about 10x less commission per $ of risk (untested data)
    for f in (0.005, 0.01, 0.02):
        net = (c - 4 * fee / 83).reindex(sess).fillna(0)   # shortcut: one fixed risk per condor, not the day's credit
        g = E0.iloc[0] * (1 + w + f * net).cumprod()
        print(f"  fee {fee:.3f} f {f:.1%}  {row(g)}", flush=True)
