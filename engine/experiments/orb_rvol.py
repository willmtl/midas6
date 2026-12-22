"""ORB with the paper's own stock selection (Zarattini, Barbon & Aziz 2024, "A profitable day trading strategy for the
US equity market"): each session the stocks in play are those with prior close > $5, 14-day average volume >= 1M shares,
ATR(14) > $0.50 and opening 5-minute volume >= 100% of its 14-day average (relative volume, known at 09:35); the top 20
by relative volume are traded with orb_news.trade (5-min range, stop 10% ATR, exit at the close, 1-minute execution,
1% risk, 4x total). Opening 5-minute bars come from one Polygon call per ticker-year.
  deck-stack exec backend -- python -m engine.experiments.orb_rvol"""
import concurrent.futures as cf
import pandas as pd
from engine import data
from engine.experiments import orb_news
from engine.experiments.gap_news import panel

TOP = 20


def open_bars(tk, year):
    """09:30 5-minute bar volume per session for one ticker-year."""
    def build():
        rows = data._polygon(f"/v2/aggs/ticker/{tk}/range/5/minute/{year}-01-01/{year}-12-31", adjusted="false", limit=50000)
        if not rows:
            return pd.DataFrame(columns=["date", "ovol"])
        t = pd.to_datetime(pd.Series([r["t"] for r in rows]), unit="ms", utc=True).dt.tz_convert("America/New_York")
        m = (t.dt.hour == 9) & (t.dt.minute == 30)
        return pd.DataFrame({"date": t[m].dt.tz_localize(None).dt.normalize().values, "ovol": [r["v"] for r, k in zip(rows, m) if k]})
    return data._cached(f"openbar/{tk}_{year}", build, final=int(year) < pd.Timestamp.now(tz="America/New_York").year).assign(ticker=tk)   # current year is partial


def candidates():
    def build():
        p = panel("2017-10-01")
        g = p.groupby("ticker")
        p["prev"] = g.close.shift()
        tr = pd.concat([p.high, p.prev], axis=1).max(1) - pd.concat([p.low, p.prev], axis=1).min(1)
        p["atr"] = tr.groupby(p.ticker).transform(lambda v: v.shift().rolling(14).mean())
        p["avol"] = g.volume.transform(lambda v: v.shift().rolling(14).mean())
        p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
        p["gapdays"] = g.date.diff().dt.days
        ok = p[(p.prev > 5) & (p.avol >= 1e6) & (p.atr > .5) & (p.gapdays <= 4) & (p.date >= "2018-01-01")]
        ty = ok.assign(y=ok.date.dt.year)[["ticker", "y"]].drop_duplicates()
        ty = pd.concat([ty, ty.assign(y=ty.y - 1)]).drop_duplicates()      # the prior year feeds the 14-day average
        ty = ty[ty.y >= 2017]
        print(f"fetching opening bars for {len(ty)} ticker-years")
        with cf.ThreadPoolExecutor(8) as ex:
            ob = pd.concat(list(ex.map(lambda a: open_bars(*a), zip(ty.ticker, ty.y))))
        ob = ob.assign(date=ob.date.astype(ok.date.dtype)).sort_values(["ticker", "date"])
        ob["rvol"] = ob.ovol / ob.groupby("ticker").ovol.transform(lambda v: v.shift().rolling(14).mean())
        c = ok.merge(ob[["ticker", "date", "rvol"]], on=["ticker", "date"])
        c = c[c.rvol >= 1].sort_values("rvol", ascending=False).groupby("date").head(TOP)
        return c[["date", "ticker", "prev", "open", "close", "atr", "dvol", "rvol"]].sort_values("date").reset_index(drop=True)
    return data._cached("orb_rvol_candidates", build)


if __name__ == "__main__":
    orb_news.main(candidates(), TOP)
