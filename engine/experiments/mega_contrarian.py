"""Is the contrarian lead real? Mega caps down >= 20% from the 52-week high that report falling revenue reached +30%
in 60 sessions in 16% of cases (mega_news, ex-2020) vs about 7% on any day. Checks:
1. placebo: the same stocks on any day while down >= 20% (no earnings needed); and earnings while down with revenue
   growing. If those match, falling revenue adds nothing and the lead is just "beaten-down stocks are volatile".
2. touch30 against stop20 (the -20% odds rise with them if it is only volatility), and against the stock's own average.
3. stability: other drawdown depths (15/25/30%), by year, by ticker (a few names doing it all?).
4. a book: buy at the reaction-day close, hold 60 sessions, at most 5 at a time (20% each, cash otherwise).
Subsets: the 10 biggest by cap on the year's first session, and the 10 most volatile (252-session vol at the event)
among each year's members. Reads engine/reports/mega_news/earnings.csv (run mega_news first).
  deck-stack exec backend -- python -m engine.experiments.mega_contrarian"""
import datetime as dt
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.run import OUT
from engine.experiments.auditor_scan import prices
from engine.experiments.mega_news import universe, outcomes, H

COLS = ["touch30", "stop20", "ret_60"]


def main(start=2017):
    uni = pd.concat([universe(y) for y in range(start, dt.date.today().year + 1)])
    ev = pd.read_csv(OUT / "mega_news" / "earnings.csv", parse_dates=["date"])
    base, rets = [], {}
    for tk, g in uni.groupby("ticker"):
        try:
            b = prices(tk, start - 1)
        except Exception:
            continue
        if len(b) < 300:
            continue
        o = outcomes(b)
        hi = b.adj_close.shift().rolling(252, min_periods=126).max()
        o["dd"] = b.adj_close.shift() / hi - 1
        o["vol"] = b.adj_close.pct_change().rolling(252).std() * np.sqrt(252)
        base.append(o[o.index.year.isin(g.year) & (o.index.year != 2020)].assign(ticker=tk).dropna(subset=["ret_60"]))
        rets[tk] = b.adj_close.pct_change()
    base = pd.concat(base).reset_index(names="date")
    ev = ev.merge(base[["date", "ticker", "dd", "vol"]], on=["date", "ticker"])
    own = base.groupby("ticker")[COLS].apply(lambda x: x.astype(float).mean())

    def row(label, x):
        r = x[COLS].astype(float)
        rel = r - own.reindex(x.ticker).to_numpy()
        return dict(group=label, n=len(x), tickers=x.ticker.nunique(), **r.mean().to_dict(),
                    **rel.mean().add_prefix("vs_own_").to_dict())

    fall, grow = ev.growth < 0, ev.growth >= 0
    g = [("any day, all", base), ("any day, down >= 20%", base[base.dd <= -.2]), ("all earnings", ev)]
    for d in (.15, .2, .25, .3):
        dn = ev.dd <= -d
        g += [(f"earnings, down >= {d:.0%}, revenue falling", ev[dn & fall]),
              (f"earnings, down >= {d:.0%}, revenue growing", ev[dn & grow])]
    g += [("earnings, not down, revenue falling", ev[(ev.dd > -.2) & fall])]
    # vol-matched placebo: any day down >= 20% with vol in the same range as the signal events
    sig = ev[(ev.dd <= -.2) & fall]
    lo, hi_ = sig.vol.quantile([.1, .9])
    g += [("any day, down >= 20%, vol matched", base[(base.dd <= -.2) & base.vol.between(lo, hi_)])]
    fmt = lambda v: f"{v:+.1%}" if abs(v) < 10 else f"{v:.0f}"
    print("touch30 = +30% within 60 sessions, stop20 = -20% within 60, ret_60 = close to close; ex-2020")
    print(pd.DataFrame([row(*x) for x in g]).set_index("group").to_string(float_format=fmt))

    print(f"\nsignal (down >= 20%, revenue falling) n={len(sig)}, {sig.ticker.nunique()} tickers, by year")
    print(sig.groupby(sig.date.dt.year)[COLS].agg(lambda s: s.astype(float).mean()).assign(n=sig.groupby(sig.date.dt.year).size())
          .to_string(float_format=fmt))
    print("\ntickers with most signals:", sig.ticker.value_counts().head(10).to_dict())
    hits = sig[sig.touch30 == True]
    print(f"+30% hits: {len(hits)} from {hits.ticker.nunique()} tickers; top:", hits.ticker.value_counts().head(8).to_dict())

    # subsets: 10 biggest by cap at year start, 10 most volatile of the year's members at the event
    big = {(y, t) for y, x in uni.groupby("year") for t in x.nlargest(10, "cap").ticker}
    ev["big10"] = [(d.year, t) in big for d, t in zip(ev.date, ev.ticker)]
    R = pd.DataFrame(rets)
    yv = R.groupby(R.index.year).std().shift()          # previous calendar year's daily vol, known on Jan 1
    hot = {(y, t) for y, x in uni.groupby("year") if y in yv.index for t in yv.loc[y, list(set(x.ticker) & set(R))].nlargest(10).index}
    ev["vol10"] = [(d.year, t) in hot for d, t in zip(ev.date, ev.ticker)]
    rows = []
    for name, m in (("10 biggest", ev.big10), ("10 most volatile", ev.vol10)):
        x = ev[m]
        rows += [row(f"{name}: all earnings", x), row(f"{name}: down >= 20%", x[x.dd <= -.2]),
                 row(f"{name}: down >= 20%, revenue falling", x[(x.dd <= -.2) & (x.growth < 0)])]
    print("\n" + pd.DataFrame(rows).set_index("group").to_string(float_format=fmt))

    # book: 5 slots, 60 sessions each, entered at the reaction-day close
    idx = R.index[R.index >= sig.date.min()]
    w = pd.DataFrame(0.0, idx, R.columns)
    busy = []
    for e in sig.sort_values("date").itertuples():
        busy = [b for b in busy if b > e.date]
        if len(busy) >= 5 or e.date not in idx or e.date >= idx[-1]:
            continue
        span = idx[idx > e.date][:H]
        w.loc[span, e.ticker] += 0.2
        busy.append(span[-1])
    book = (w * R.reindex(idx).fillna(0)).sum(axis=1)
    eq = pd.DataFrame({"book": (1 + book).cumprod(), "SPY": (1 + R.reindex(idx).get("SPY", data.bars("SPY", "2016-01-01")
                       .adj_close.pct_change().reindex(idx)).fillna(0)).cumprod()})
    eq["QQQ"] = (1 + data.bars("QQQ", "2016-01-01").adj_close.pct_change().reindex(idx).fillna(0)).cumprod()
    print(f"\nbook (5 slots x 20%, 60 sessions), {idx[0].date()} to {idx[-1].date()}, avg invested {w.sum(axis=1).mean():.0%}"
          " (2020 events excluded, not 2020 returns)")
    print(pd.DataFrame({k: stats(eq[k], eq.SPY) for k in eq}).T[["cagr", "vol", "max_dd", "sharpe", "beta", "alpha"]]
          .to_string(float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    main()
