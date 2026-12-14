from engine import data
a = data.bars("SPY")["adj_close"]
m = a.resample("ME").last().pct_change().dropna() * 100
t = m.groupby(m.index.month).agg(["mean", "count", lambda s: (s > 0).mean()]).round(2)
t.columns = ["avg_pct", "years", "up_share"]
print(t.to_string())
print("December by year:", m[m.index.month == 12].round(1).to_dict())
print("September by year:", m[m.index.month == 9].round(1).to_dict())
