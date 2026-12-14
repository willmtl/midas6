"""Mega-cap news jumps: after a $50B+ stock jumps on news, does it keep going to +30-40% within 60 sessions?
Universe per year = common stocks with market cap >= $50B on the first session of the year (Polygon, point in time:
names that later fell or were acquired stay in). Event = a session whose close-to-close return beats SPY by >= JUMP.
News type from the company's own 8-Ks filed the day before or the day of the jump (EDGAR submissions):
earnings = Item 2.02 (guidance and order-book news ride on it); deal = Item 1.01 / 2.01 / 3.02 (contract, partnership,
acquisition, stake sold to a partner); other 8-K; none = no filing (outside news: court ruling, regulator, a partner's
announcement, analyst call). Entry = close of the jump day; touch = adj high within 60 sessions >= entry * (1 + x);
"total" = from the close before the news. Baseline = every universe day, same entry rule.
  deck-stack exec backend -- python -m engine.experiments.mega_news [--start 2015] [--jump 0.05]"""
import argparse, json, time, datetime as dt
import pandas as pd
from engine import data
from engine.run import OUT
from engine.experiments.auditor_scan import UA, prices
import urllib.request

H, MIN_CAP = 60, 50e9
DEAL = {"1.01", "2.01", "3.02"}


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


def eightk(cik):
    """filed, items of every 8-K the company filed (EDGAR submissions, all pages)."""
    def get(name):
        with urllib.request.urlopen(urllib.request.Request(f"https://data.sec.gov/submissions/{name}", headers=UA),
                                    timeout=60) as r:
            time.sleep(0.15)
            return json.load(r)
    def build():
        j = get(f"CIK{int(cik):010d}.json")
        pages = [j["filings"]["recent"]] + [get(f["name"]) for f in j["filings"].get("files", [])]
        rows = [(f, i) for p in pages for f, i, form in zip(p["filingDate"], p["items"], p["form"]) if form == "8-K"]
        return pd.DataFrame(rows, columns=["filed", "items"])
    return data._cached(f"mega/8k_{int(cik)}", build) if cik else pd.DataFrame(columns=["filed", "items"])


def kind(k8, d, prev):
    """News type from 8-Ks filed on prev..d (prev = the session before the jump: after-close news)."""
    items = {i for s in k8["items"][(k8.filed >= str(prev.date())) & (k8.filed <= str(d.date()))] for i in s.split(",")}
    return ("earnings" if "2.02" in items else "deal" if items & DEAL else "other 8-K" if items else "none")


def outcomes(b):
    """Per session: entry = that close; touch30/40, stop20 and ret_60 over the next H sessions."""
    hi = b.adj_high[::-1].rolling(H, min_periods=H).max()[::-1].shift(-1)
    lo = b.adj_low[::-1].rolling(H, min_periods=H).min()[::-1].shift(-1)
    c = b.adj_close
    return pd.DataFrame({"touch30": hi / c >= 1.3, "touch40": hi / c >= 1.4, "stop20": lo / c <= 0.8,
                         "ret_60": c.shift(-H) / c - 1, "jump": c.pct_change(),
                         "down20": c.shift() <= 0.8 * c.shift().rolling(252, min_periods=126).max()}).where(hi.notna())


def summary(label, x):
    f = lambda c: x[c].astype(float).mean()
    r = x.ret_60.astype(float)
    return dict(kind=label, n=len(x), touch30=f("touch30"), touch40=f("touch40"), stop20=f("stop20"),
                mean60=r.mean(), median60=r.median(), win60=(r > 0).mean())


def main(start, jump):
    uni = pd.concat([universe(y) for y in range(start, dt.date.today().year + 1)])
    spy = data.bars("SPY", f"{start - 1}-01-01").adj_close.pct_change()
    ev, base = [], []
    for tk, g in uni.groupby("ticker"):
        try:
            b = prices(tk, start - 1)
            k8 = eightk(g.cik.dropna().iloc[0] if g.cik.notna().any() else None)
        except Exception as ex:
            print(tk, "skipped:", type(ex).__name__, ex)
            continue
        if len(b) < 300:
            continue
        o = outcomes(b)
        o = o[o.index.year.isin(g.year)].assign(ticker=tk)
        base.append(o)
        ex_ = o.jump.astype(float) - spy.reindex(o.index)
        for d in o.index[ex_ >= jump]:
            prev = b.index[b.index.get_loc(d) - 1]
            ev.append({**o.loc[d].to_dict(), "date": d, "excess": ex_[d], "kind": kind(k8, d, prev),
                       "total60": (1 + o.loc[d].jump) * (1 + o.loc[d].ret_60) - 1 if pd.notna(o.loc[d].ret_60) else None})
    ev, base = pd.DataFrame(ev).dropna(subset=["ret_60"]), pd.concat(base).dropna(subset=["ret_60"])
    ev = ev[ev.groupby("date").ticker.transform("size") <= 3]   # own news only: market-wide days (2020 rebound) out
    (OUT / "mega_news").mkdir(parents=True, exist_ok=True)
    ev.to_csv(OUT / "mega_news" / "events.csv", index=False)
    print(f"{uni.ticker.nunique()} tickers ever $50B+, {len(ev)} stock-specific jumps (>= {jump:.0%} over SPY, <= 3 names that day) with 60 sessions after")
    fmt = lambda v: f"{v:.1%}" if abs(v) < 10 else f"{v:.0f}"
    for title, f in (("all", lambda x: x), ("down >= 20% from 52w high before the news", lambda x: x[x.down20 == True])):
        out = [summary("baseline (any day)", f(base)), summary("all jumps", f(ev))]
        out += [summary(k, g) for k, g in f(ev).groupby("kind")]
        print(f"\n{title}  (entry = jump-day close, 60 sessions)")
        print(pd.DataFrame(out).set_index("kind").to_string(float_format=fmt))
    # same-stock control: each event minus its own ticker's any-day average (jumps cluster in high-vol names)
    cols = ["touch30", "touch40", "stop20", "ret_60"]
    own = base.groupby("ticker")[cols].apply(lambda x: x.astype(float).mean())
    for title, x in (("all", ev), ("down >= 20%", ev[ev.down20 == True])):
        d = x[cols].astype(float) - own.reindex(x.ticker).to_numpy()
        print(f"\nminus the same stock's any-day average, {title}")
        print(d.assign(kind=x.kind, n=1).groupby("kind").agg({"n": "size", **{c: "mean" for c in cols}})
              .to_string(float_format=lambda v: f"{v:+.1%}"))
    big = ev[ev.touch30 == True].sort_values("date")
    print(f"\njumps followed by +30% within 60 sessions ({len(big)})")
    print(big[["date", "ticker", "kind", "excess", "ret_60", "total60", "down20"]].to_string(index=False, float_format=lambda v: f"{v:+.0%}"))
    return ev


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2015)
    ap.add_argument("--jump", type=float, default=0.05)
    a = ap.parse_args()
    main(a.start, a.jump)
