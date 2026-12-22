import numpy as np, pandas as pd
from engine import data, indicators as ind
from engine.config import UNIVERSE, FIRST
spy = data.bars("SPY")["adj_close"]; reg = ind.market_regime(spy)
rows, byreg = [], []
for tk in UNIVERSE:
    b = data.bars(tk)
    b = b[b.index >= max("2020-03-02", FIRST.get(tk, ""))]   # GE: spin-offs would show as overnight crashes (split-only adj)
    dv = data.dividends(tk); dv = pd.Series(dv.cash_amount.values, pd.to_datetime(dv.ex_dividend_date)).groupby(level=0).sum().reindex(b.index).fillna(0)
    on = (np.log(b.adj_open / b.adj_close.shift()) + np.log1p(dv / b.open)).dropna()   # adj prices are split-only: add the ex-date dividend back to the gap
    da = np.log(b.adj_close / b.adj_open).loc[on.index]
    rows.append(dict(tk=tk, overnight=np.expm1(on.sum()), intraday=np.expm1(da.sum()), on_win=(on > 0).mean(),
                     day_win=(da > 0).mean(), on_vol=on.std() * 15.87, day_vol=da.std() * 15.87))
    r = reg.reindex(on.index, method="ffill").shift()          # regime known at the prior close
    byreg.append(pd.DataFrame({"reg": r, "on": on, "day": da}))
df = pd.DataFrame(rows).set_index("tk")
print(df.round(3).to_string()); print("\nmedian", df.median().round(3).to_dict())
print("names where overnight > intraday:", (df.overnight > df.intraday).sum(), "/", len(df))
g = pd.concat(byreg).groupby("reg")[["on", "day"]].agg(["mean", "count"])
print("\nmean log return per session, bp, pooled, by SPY regime\n", (g.xs("mean", 1, 1) * 1e4).round(1).to_string())
