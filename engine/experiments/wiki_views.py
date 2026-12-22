"""Wikipedia page-view spikes as news attention (Wikimedia pageviews API, daily, user agents, 2015-07+). Universe: the
current S&P 500 list (Wikipedia, linked company articles) - survivorship-biased, so long results flatter. Event: views
>= MULT x the trailing 60-day mean (and >= 1,000), one per ticker per 30 days; next-open entry (views for day d are
complete after midnight UTC), insider_cluster K-slot book and costs, long/short x hold 5/21/63 x MULT 3/5; chosen on
2017-2020, 2021+ check.
  deck-stack exec backend -- python -m engine.experiments.wiki_views"""
import concurrent.futures as cf, json, re, time, urllib.error, urllib.request
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments import insider_cluster as ic
from engine.experiments.gap_news import panel

H = {"User-Agent": "rotation-research/1.0 (research bot)"}


def members():
    def build():
        h = urllib.request.urlopen(urllib.request.Request("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies", headers=H), timeout=60).read().decode()
        tab = h[h.index('id="constituents"'):]
        tab = tab[:tab.index("</table>")]
        rows = re.findall(r'<tr[^>]*>\s*<td[^>]*>.*?>([A-Z.]+)</a>\s*</td>\s*<td[^>]*><a[^>]*?href="(?:https://en.wikipedia.org)?/wiki/([^"#]+)"', tab, re.S)
        return pd.DataFrame(rows, columns=["ticker", "article"])
    return data._cached("wiki/sp500_members", build)


def views(article):
    def build():
        time.sleep(1.0)                                    # Wikimedia refuses bursts
        u = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{article}/daily/20150701/20261201"
        for k in range(6):                                 # rate limit (429): back off and retry
            try:
                j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=60))
                break
            except urllib.error.HTTPError as x:
                if x.code != 429 or k == 5:
                    raise
                time.sleep(15 * (k + 1))
        return pd.DataFrame([(i["timestamp"][:8], i["views"]) for i in j["items"]], columns=["d", "v"])
    try:
        return data._cached(f"wiki/views/{article.replace('/', '_')}", build)
    except Exception:
        return None


def main():
    m = members()
    with cf.ThreadPoolExecutor(1) as ex:
        v = dict(zip(m.ticker, ex.map(views, m.article)))
    v = pd.DataFrame({t: x.set_index(pd.to_datetime(x.d)).v for t, x in v.items() if x is not None and len(x)})
    print(f"{len(m)} members, {v.shape[1]} with views")
    avg = v.shift().rolling(60, min_periods=60).mean()
    p = panel()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    rows = []
    for mult in (3, 5):
        e = ((v >= 1000) & (v >= mult * avg)).stack()
        e = e[e].reset_index()
        e.columns = ["filed", "ticker", "_"]
        e["filed"] = pd.to_datetime(e.filed)
        e = e[e.ticker.isin(cl.columns)].sort_values("filed")
        keep, last = [], {}
        for ix, tk, d in zip(e.index, e.ticker, e.filed):   # 30 days from the last kept event, not the last spike
            if tk not in last or (d - last[tk]).days > 30:
                keep.append(ix); last[tk] = d
        e = e.loc[keep]
        e["i"] = sess.searchsorted(e.filed, side="right")
        e = e[e.i < len(sess)]
        e["d_in"] = sess[e.i]
        for side in (1, -1):
            ic.COST = abs(ic.COST) * side
            for hold in (5, 21, 63):
                r = side * ic.book(e, hold, sess, cl, op)
                q = (1 + r).cumprod(); p0 = lambda a: q.index[max(q.index.searchsorted(pd.Timestamp(a)) - 1, 0)]   # base at the prior close
                a_, b_ = stats(q[p0("2017-01-01"):"2020-12-31"]), stats(q[p0("2021-01-01"):])
                rows.append(dict(mult=mult, side=side, hold=hold, n=len(e), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                                 oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    print(pd.DataFrame(rows).sort_values("is_sh", ascending=False).to_string(index=False, float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    main()
