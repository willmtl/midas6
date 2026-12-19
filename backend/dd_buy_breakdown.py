"""Breakdown of 'buy at -X% from the 252d high, hold H days' on the 70 large caps, 1990+.
Episode: first close >= X% below the 252d high close; next episode only after a new 252d high.
Buy next open, sell at close H days later. Baseline: the same stock bought on any day, same hold.
Run: deck-stack exec backend -- python dd_buy_breakdown.py
"""
import numpy as np
import pandas as pd
import yfinance as yf
from ha_crash_rebound_universe import TICKERS

XS, HS = [10, 15, 20, 25, 30, 40, 50], [21, 63, 126, 252]
ETFS = {"SPY", "QQQ"}
px = yf.download(TICKERS, start="1989-01-01", auto_adjust=True, progress=False, group_by="ticker")

rows = []  # (kind, X, H, ticker, year, ret)
for t in TICKERS:
    d = px[t].dropna()
    if len(d) < 300:
        continue
    o, c = d.Open.values, d.Close.values
    dd = c / pd.Series(c).rolling(252, min_periods=1).max().values - 1
    start = int(np.searchsorted(d.index, pd.Timestamp("1990-01-01")))
    for H in HS:
        for i in range(start, len(d) - H - 1, 5):  # baseline: every 5th day
            rows.append(("any day", 0, H, t, d.index[i].year, c[i + H] / o[i + 1] - 1))
    for X in XS:
        armed = True
        for i in range(start, len(d)):
            if dd[i] == 0:
                armed = True
            elif armed and dd[i] <= -X / 100:
                armed = False
                for H in HS:
                    if i + H < len(d):
                        rows.append(("buy at -X", X, H, t, d.index[i].year, c[i + H] / o[i + 1] - 1))

r = pd.DataFrame(rows, columns=["kind", "X", "H", "t", "yr", "ret"])


def summ(x):
    return pd.Series({"n": len(x), "mean%": x.mean() * 100, "med%": x.median() * 100, "win%": (x > 0).mean() * 100,
                      "p10%": x.quantile(.1) * 100, "worst%": x.min() * 100})


base = r[r.kind == "any day"]
ev = r[r.kind == "buy at -X"]
print("1) by drawdown level X and hold (mean% / win%), vs any day")
tab = ev.groupby(["X", "H"]).ret.agg(lambda x: f"{x.mean()*100:5.1f} / {(x>0).mean()*100:3.0f}").unstack()
tab.loc["any day"] = base.groupby("H").ret.agg(lambda x: f"{x.mean()*100:5.1f} / {(x>0).mean()*100:3.0f}")
tab.columns = [f"{h}d" for h in tab.columns]
print(tab.to_string())
print("\nepisodes per X:", ev[ev.H == 126].groupby("X").size().to_dict())

for X in [15, 25]:
    e = ev[(ev.X == X) & (ev.H == 126)]
    b = base[base.H == 126]
    print(f"\n2) X=-{X}%, 126d hold: distribution")
    print(pd.DataFrame({f"buy at -{X}%": summ(e.ret), "any day": summ(b.ret)}).T.round(1).to_string())

    print(f"\n3) X=-{X}%, 126d hold: by era")
    era = lambda y: "1990-99" if y < 2000 else "2000-09" if y < 2010 else "2010-19" if y < 2020 else "2020+"
    print(pd.concat({"buy": e.groupby(e.yr.map(era)).ret.apply(summ).unstack()[["n", "mean%", "med%", "win%", "p10%"]],
                     "any day": b.groupby(b.yr.map(era)).ret.mean().mul(100).to_frame("mean%")}, axis=1).round(1).to_string())

    print(f"\n4) X=-{X}%, 126d hold: ETFs vs single stocks")
    print(e.groupby(e.t.isin(ETFS).map({True: "SPY/QQQ", False: "stocks"})).ret.apply(summ).unstack().round(1).to_string())

    print(f"\n5) X=-{X}%, 126d hold: worst 10 episodes")
    print(e.nsmallest(10, "ret")[["t", "yr", "ret"]].assign(ret=lambda x: (x.ret * 100).round(1)).to_string(index=False))

e = ev[(ev.X == 15) & (ev.H == 126)]
pt = e.groupby("t").ret.mean() - base[base.H == 126].groupby("t").ret.mean()
print(f"\n6) X=-15%, 126d: beats the stock's own any-day 126d mean in {(pt > 0).mean()*100:.0f}% of {len(pt)} tickers, "
      f"median edge {pt.median()*100:.1f}pp")
