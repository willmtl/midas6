from engine.experiments.income_etfs import total_return   # adj_close is split-only: Mar/Jun/Sep/Dec would miss the ex-div drop back
a = total_return("SPY", "2019-01-01")[0]
m = a[a.index < a.index[-1].to_period("M").to_timestamp()].resample("ME").last().pct_change().dropna() * 100   # drop the (possibly partial) last month
t = m.groupby(m.index.month).agg(["mean", "count", lambda s: (s > 0).mean()]).round(2)
t.columns = ["avg_pct", "years", "up_share"]
print(t.to_string())
print("December by year:", m[m.index.month == 12].round(1).to_dict())
print("September by year:", m[m.index.month == 9].round(1).to_dict())
