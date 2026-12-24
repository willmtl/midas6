"""Sharpe-3 round 32: volatility-managed p4 (Moreira-Muir 2017). Weight = 1 / trailing realized vol (or variance) of p4, known the day before,
scaled to p4's IS vol and capped; no costs beyond p4's own (the scaling changes gross exposure only). Lookbacks 10/21/63 days."""
import pandas as pd
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
I, O = slice("2020-03-03", "2022"), slice("2023", None)
nb = lambda x: sr(x.drop(x.nlargest(10).index))
print(f"p4            IS {sr(p4[I]):.2f} OOS {sr(p4[O]):.2f} no-10-best {nb(p4[O]):.2f}")
for n in (10, 21, 63):
    v = p4.rolling(n).std().shift(1)
    for name, w in (("1/vol", 1 / v), ("1/var", 1 / v ** 2)):
        w = (w / w[I].median()).clip(upper=3)
        x = (p4 * w).dropna()
        print(f"{name:5} {n:2}d cap3 IS {sr(x[I]):.2f} OOS {sr(x[O]):.2f} no-10-best {nb(x[O]):.2f} by year {dict((y, round(sr(g), 2)) for y, g in x.groupby(x.index.year))}")
