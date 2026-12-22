"""Flagship picks vs Wikipedia attention: ticker -> English article from Wikidata (ticker symbol P249, direct or as a
stock-exchange qualifier; delisted companies included), daily user views from wiki_views.views. Attention = mean views
in the 30 days up to the formation date / mean of days 31-120 before. Month-relative tercile; the veto (pick holds SPY
in its slot) and 2x tilt terciles are picked on 2016-2020 excess, 2021+ is the check. Picks without an article: neutral.
  deck-stack exec backend -- python -m engine.experiments.flagship_wiki"""
import concurrent.futures as cf, json, urllib.parse, urllib.request
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.wiki_views import H, views

Q = """SELECT DISTINCT ?t ?a WHERE { { ?i wdt:P249 ?t } UNION { ?i p:P414 ?s . ?s pq:P249 ?t }
 ?a schema:about ?i ; schema:isPartOf <https://en.wikipedia.org/> }"""


def articles():
    def build():
        u = "https://query.wikidata.org/sparql?format=json&query=" + urllib.parse.quote(Q)
        j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=300))
        return pd.DataFrame([(b["t"]["value"].upper().strip(), urllib.parse.unquote(b["a"]["value"].rsplit("/wiki/", 1)[1]))
                             for b in j["results"]["bindings"]], columns=["ticker", "article"])
    return data._cached("wiki/wikidata_tickers", build)


def main():
    p, M = picks()
    a = articles()
    a = a[a.ticker.isin(set(p.ticker))].drop_duplicates("ticker", keep=False)        # ambiguous symbols dropped
    with cf.ThreadPoolExecutor(1) as ex:
        v = dict(zip(a.ticker, ex.map(lambda t: views(urllib.parse.quote(t, safe="")), a.article)))
    v = {t: x.set_index(pd.to_datetime(x.d)).v for t, x in v.items() if x is not None and len(x)}
    def att(r):
        x = v.get(r.ticker)
        if x is None:
            return None
        d = pd.Timestamp(r.date)
        new, old = x[d - pd.Timedelta(days=30):d - pd.Timedelta(days=1)].mean(), x[d - pd.Timedelta(days=120):d - pd.Timedelta(days=31)].mean()
        return new / old if old > 10 else None
    p["att"] = [att(r) for r in p.itertuples()]
    print(f"{len(p)} picks, {p.att.notna().sum()} with an article and views; by year:", p.assign(y=p.date.str[:4]).groupby("y").att.count().to_dict())
    judge(p, M)


def picks():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
    p = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
    p["w"] = p.w / p.groupby("date").w.transform("sum") * p.expo
    return p, M


def judge(p, M):
    """terciles of p.att within month; IS (2016-2020) worst tercile vetoed to SPY, best tilted 2x, checked 2021+."""
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    p["q"] = (p.groupby("date").att.rank(pct=True) * 3 - 1e-9).clip(0, 2.99) // 1
    print(p.groupby([p.date >= "2021", "q"]).ex.agg(["mean", "size"]).unstack(0).to_string(float_format=lambda v: f"{v:+.3f}"))
    isx = p[p.date < "2021"].groupby("q").ex.mean()
    spy = {m["date"]: m["spy_ret"] for m in M}
    base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})   # basket_ret is not exposure-scaled; p.w is
    bad, good = p.q == isx.idxmin(), p.q == isx.idxmax()
    veto = base + p[bad].assign(d=lambda x: x.w * (x.date.map(spy) - x.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    w2 = p.w * (1 + good) / (p.w * (1 + good)).groupby(p.date).transform("sum") * p.groupby("date").w.transform("sum")   # same exposure
    tilt = base + ((w2 - p.w) * p.ret).groupby(p.date).sum().reindex(base.index).fillna(0)
    print(f"IS-worst tercile {isx.idxmin()} vetoed, IS-best {isx.idxmax()} tilted 2x")
    for name, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for nm, r in (("baseline", base[sl]), ("veto", veto[sl]), ("tilt", tilt[sl])):
            e = (1 + r).cumprod()   # base 1.0 before the first month (stats() would drop month 1 and its drawdown)
            cagr, dd = e.iloc[-1] ** (12 / len(r)) - 1, (e / e.cummax().clip(lower=1) - 1).min()
            print(f"{name} {nm:8} CAGR {cagr:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} DD {dd:+.1%}")


if __name__ == "__main__":
    main()
