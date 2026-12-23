"""Mega-cap revenue-growth earnings: after a $50B+ stock reports strong revenue growth, does it reach +30-40% within
60 sessions? (The ORCL-style headline: "revenue rises nearly 30%".)
Universe per year = common stocks with market cap >= $50B on the first session of the year (Polygon, point in time:
names that later fell or were acquired stay in). Event = an earnings release (EODHD Earnings::History report date;
after-market reports react the next session). Revenue = EODHD quarterly totalRevenue of the quarter just reported (the
last period ending before the release); growth = vs the same quarter a year earlier; accel = growth minus the previous
quarter's growth. reaction = the reaction-day return minus SPY's. Entry = close of the reaction day (the news is known);
touch = adj high within 60 sessions >= entry * (1 + x). Control = the same stock's any-day average over its universe
years (strips out that volatile names hit +30% more often anyway). 2020 (crash rebound) is left out of everything. Not in the data: guidance, segment growth (cloud),
order book (RPO), revenue vs estimates.
  deck-stack exec backend -- python -m engine.experiments.mega_news [--start 2017]"""
import argparse, json, datetime as dt, os, urllib.parse
import pandas as pd
from engine import data
from engine.run import OUT
from engine.experiments.auditor_scan import prices

H, MIN_CAP = 60, 50e9
COLS = ["touch30", "touch40", "stop20", "ret_60"]


def universe(year):
    """ticker, cik, market cap of $50B+ common stocks on the year's first session (top 300 by dollar volume checked)."""
    def build():
        for day in range(2, 12):
            d = f"{year}-01-{day:02d}"
            g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{d}", adjusted="false")
            if g:
                break
        top = sorted(g, key=lambda r: -r["c"] * r["v"])[:300]
        rows = []
        for r in top:
            url = f"https://api.polygon.io/v3/reference/tickers/{r['T']}?date={d}&apiKey={data.os.environ['POLYGON_API_KEY']}"
            try:
                x = json.loads(data._get(url)).get("results", {})
            except Exception:
                continue
            if x.get("type") in ("CS", "ADRC") and (x.get("market_cap") or 0) >= MIN_CAP:
                rows.append(dict(ticker=r["T"], cik=x.get("cik"), cap=x["market_cap"]))
        return pd.DataFrame(rows, columns=["ticker", "cik", "cap"])
    return data._cached(f"mega/universe_{year}", build).assign(year=year)


def revenue(tk):
    """period (quarter end), revenue, growth (YoY), accel, from EODHD quarterly income statements, cached."""
    def build():
        q = urllib.parse.urlencode({"api_token": os.environ["EODHD_API_KEY"], "fmt": "json",
                                    "filter": "Financials::Income_Statement::quarterly"})
        j = json.loads(data._get(f"https://eodhd.com/api/fundamentals/{tk.replace('.', '-')}.US?{q}")) or {}
        rows = [(d, float(v["totalRevenue"])) for d, v in j.items() if v.get("totalRevenue")]
        return pd.DataFrame(rows, columns=["period", "revenue"])
    r = data._cached(f"mega/rev_{tk}", build)
    r = r.assign(period=pd.to_datetime(r.period)).sort_values("period").set_index("period").revenue
    r = r[r > 0]
    # same quarter a year earlier = the period 350-380 days back (fiscal quarters drift a few days)
    ago = [r[(r.index >= p - pd.Timedelta(days=380)) & (r.index <= p - pd.Timedelta(days=350))] for p in r.index]
    g = pd.Series([v / a.iloc[-1] - 1 if len(a) else None for v, a in zip(r, ago)], r.index, dtype=float)
    return pd.DataFrame({"revenue": r, "growth": g, "accel": g - g.shift()})


def outcomes(b):
    """Per session: entry = that close; touch30/40, stop20 and ret_60 over the next H sessions."""
    hi = b.adj_high[::-1].rolling(H, min_periods=H).max()[::-1].shift(-1)
    lo = b.adj_low[::-1].rolling(H, min_periods=H).min()[::-1].shift(-1)
    c = b.adj_close
    return pd.DataFrame({"touch30": hi / c >= 1.3, "touch40": hi / c >= 1.4, "stop20": lo / c <= 0.8,
                         "ret_60": c.shift(-H) / c - 1, "day": c.pct_change(),
                         "down20": c.shift() <= 0.8 * c.shift().rolling(252, min_periods=126).max()}).where(hi.notna())


def table(own, groups):
    """Raw rates and the same rates minus each stock's any-day average, per group."""
    out = []
    for label, x in groups:
        raw = x[COLS].astype(float)
        rel = raw - own.reindex(x.ticker).to_numpy()
        out.append(dict(group=label, n=len(x), **raw.mean().to_dict(), **rel.mean().add_prefix("vs_own_").to_dict()))
    return pd.DataFrame(out).set_index("group")


def main(start):
    uni = pd.concat([universe(y) for y in range(start, dt.date.today().year + 1)])
    spy = data.bars("SPY", f"{start - 1}-01-01").adj_close.pct_change()
    ev, base = [], []
    for tk, g in uni.groupby("ticker"):
        try:
            b, rev, er = prices(tk, start - 1), revenue(tk), data.earnings(tk)
        except Exception as ex:
            print(tk, "skipped:", type(ex).__name__, ex)
            continue
        if len(b) < 300 or rev.empty:
            continue
        o = outcomes(b)
        o = o[o.index.year.isin(g.year) & (o.index.year != 2020)].assign(ticker=tk)   # 2020 crash rebound out
        base.append(o)
        for e in er.dropna(subset=["report_date"]).itertuples():
            rd = pd.Timestamp(e.report_date)
            if e.when not in ("BeforeMarket", "AfterMarket"):   # unknown timing: the reaction day is unknown
                continue
            after = b.index[b.index > rd] if e.when == "AfterMarket" else b.index[b.index >= rd]
            q = rev[(rev.index < rd) & (rev.index >= rd - pd.Timedelta(days=100))]
            if after.empty or q.empty or (after[0] - rd).days > 5 or after[0] not in o.index:
                continue
            d = after[0]
            ev.append({**o.loc[d].to_dict(), "date": d, **q.iloc[-1].to_dict(), "reaction": o.loc[d].day - spy.get(d)})
    ev = pd.DataFrame(ev).dropna(subset=["ret_60", "growth", "reaction"])
    base = pd.concat(base).dropna(subset=["ret_60"])
    own = base.groupby("ticker")[COLS].apply(lambda x: x.astype(float).mean())
    (OUT / "mega_news").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "mega_news" / "earnings.csv"
    _tmp = str(_dst) + ".tmp"
    ev.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    print(f"{uni.ticker.nunique()} tickers ever $50B+, {len(ev)} earnings releases with revenue and 60 sessions after")
    fmt = lambda v: f"{v:+.1%}" if abs(v) < 10 else f"{v:.0f}"
    print("\nbaseline any day: " + "  ".join(f"{c} {base[c].astype(float).mean():.1%}" for c in COLS))
    bins = [-9, 0, .1, .2, .3, 9]
    ev["gbin"] = pd.cut(ev.growth, bins, labels=["< 0%", "0-10%", "10-20%", "20-30%", ">= 30%"])
    for title, x in (("all releases", ev), ("down >= 20% from 52w high before the release", ev[ev.down20 == True])):
        g20, up = x[x.growth >= .2], x.reaction >= .05
        groups = [("all releases", x)] + [(f"growth {k}", s) for k, s in x.groupby("gbin", observed=True)] + [
            ("growth >= 20%, accelerating 5pp+", g20[g20.accel >= .05]),
            ("growth >= 20%, reaction >= +5%", g20[up]),
            ("growth >= 20%, accel 5pp+, reaction >= +5%", g20[(g20.accel >= .05) & up]),
            ("growth < 20%, reaction >= +5%", x[(x.growth < .2) & up])]
        print(f"\n{title}  (entry = reaction-day close, 60 sessions; vs_own = minus the stock's any-day average)")
        print(table(own, groups).to_string(float_format=fmt))
    hits = ev[(ev.growth >= .2) & (ev.reaction >= .05)].sort_values("date")
    print(f"\ngrowth >= 20% with reaction >= +5% ({len(hits)})")
    print(hits[["date", "ticker", "growth", "accel", "reaction", "ret_60", "touch30", "down20"]]
          .to_string(index=False, float_format=lambda v: f"{v:+.0%}"))
    return ev


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2017)
    main(ap.parse_args().start)
