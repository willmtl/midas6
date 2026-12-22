import pandas as pd
from engine import data
from engine.config import Config, FIRST
from engine.experiments.income_etfs import total_return   # adj_close is split-only: monthly returns need dividends

def monthly(a):
    return a[a.index < a.index[-1].to_period("M").to_timestamp()].resample("ME").last().pct_change().dropna()   # drop the (possibly partial) last month

def table(m):
    df = pd.DataFrame({"prev": m.shift(1), "next": m}).dropna()
    df["prev_b"] = pd.cut(df.prev, [-9, -0.03, 0, 0.03, 9], labels=["prev < -3%", "-3..0%", "0..3%", "prev > 3%"])
    t = df.groupby("prev_b", observed=True).next.agg(["count", "mean", lambda s: (s < 0).mean()])
    t.columns = ["n", "next_avg", "next_down_share"]
    return t.round(3)

spy = data.bars("SPY", start="2015-01-01")
print("SPY daily history from", spy.index[0].date())
m = monthly(total_return("SPY", "2015-01-01")[0])
pm = m.shift(1)
dec = pd.DataFrame({"nov": pm[m.index.month == 12], "dec": m[m.index.month == 12]}).dropna()
dec.index = dec.index.year
print("\nSPY December vs November, by year (%)\n", (dec * 100).round(1).to_string())
print("\nDec down share | Nov down:", (dec[dec.nov < 0].dec < 0).mean().round(2), "n", (dec.nov < 0).sum(),
      "| Nov up:", (dec[dec.nov > 0].dec < 0).mean().round(2), "n", (dec.nov > 0).sum())
print("\nSPY: next month by previous month, all months\n", table(m).to_string())
pooled = pd.concat([table(monthly(total_return(tk, FIRST.get(tk, "2019-01-01"))[0])).assign(tk=tk) for tk in Config().universe])   # GE: spin-offs look like crashes before FIRST
print(f"\n{len(Config().universe)} names pooled (2019+): next month by previous month\n",
      pooled.groupby(level=0, observed=True).apply(lambda g: pd.Series({
          "n": g.n.sum(), "next_avg": (g.next_avg * g.n).sum() / g.n.sum(),
          "next_down_share": (g.next_down_share * g.n).sum() / g.n.sum()})).round(3).to_string())
