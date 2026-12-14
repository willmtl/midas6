import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.event_study import samples
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
df = samples(bt, 1)
df = df[df.tk == "QQQ"].set_index("day")
r10 = ind.rsi(bt.t["QQQ"].ind.adj, 10)
df["rsi10"] = r10.reindex(df.index)
df["first"] = (r10 < 30) & (r10.shift() >= 30)
groups = {"all days": df, "RSI10 < 30 (every day)": df[df.rsi10 < 30], "RSI10 first close < 30": df[df["first"].reindex(df.index, fill_value=False)],
          "RSI10 > 70": df[df.rsi10 > 70]}
rows = {k: dict(n=g.put_bp.count(), put_mean_bp=g.put_bp.mean(), win=(g.put_bp > 0).mean(), worst_bp=g.put_bp.min(),
                stock_to_exp_pct=g.stock_pct.mean()) for k, g in groups.items()}
print(pd.DataFrame(rows).T.round(2).to_string())
x = df[df.rsi10 < 30]
print(x.groupby(x.index.year).put_bp.agg(["count", "mean", "min"]).round(0).to_string())
