"""8-K buyback announcements (Ikenberry-Lakonishok-Vermaelen 1995 drift) from EDGAR full-text search (efts, 2001+;
exhibits included): 8-Ks containing "new share repurchase program" or "new stock repurchase program", ticker from the
filer's display name, one event per ticker per 90 days. activist_13d's book and grid (buy the open after the filing
date); 2017-2020 ranks the cells, 2021+ is the check.
Any other phrase: `buyback_8k -1 '"substantial doubt"'`.
  deck-stack exec backend -- python -m engine.experiments.buyback_8k [side] [phrase]"""
import json, re, sys, time, urllib.error, urllib.parse, urllib.request
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import UA
from engine.experiments import activist_13d

Q = ('"new share repurchase program"', '"new stock repurchase program"')


def month(m, q, body=False):
    a = pd.Period(m, "M")
    def build():
        out, k = [], 0
        while True:
            time.sleep(0.15)                               # SEC fair access: < 10 requests/s
            url = "https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode(dict(
                q=q, forms="8-K", dateRange="custom", startdt=str(a.start_time.date()), enddt=str(a.end_time.date()), **{"from": k}))
            for t in range(4):                             # efts throws sporadic 500s
                try:
                    h = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))["hits"]
                    break
                except urllib.error.HTTPError:
                    if t == 3:
                        print(url, file=sys.stderr)
                        raise
                    time.sleep(5)
            out += [(n, x["_source"]["file_date"]) for x in h["hits"] for n in x["_source"]["display_names"]
                    if not body or x["_source"].get("file_type", "").startswith(("8-K", "EX-99"))]   # body: 8-K text or press release, no contract exhibits
            k += 100
            if k >= min(h["total"]["value"], 10000) or not h["hits"]:
                return pd.DataFrame(out, columns=["name", "filed"])
    return data._cached(f"edgar/efts{'_body' if body else ''}/{q.strip(chr(34)).replace(' ', '_')}/{m}", build)


def main(side=1, q=None, body=None):
    ms = [str(p) for p in pd.period_range("2016-10", pd.Timestamp.today().to_period("M") - 1, freq="M")]
    f = pd.concat([month(m, q, bool(body)) for q in ([q] if q else Q) for m in ms])
    f["ticker"] = f.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
    f = f.dropna().assign(filed=lambda x: pd.to_datetime(x.filed)).sort_values("filed")
    keep, last = [], {}
    for tk, d in zip(f.ticker, f.filed):
        ok = tk not in last or (d - last[tk]).days > 90
        keep.append(ok)
        last[tk] = d if ok else last[tk]
    e = f[keep][["ticker", "filed"]]
    print(f"{len(f)} filings with a ticker, {len(e)} events; by year:", e.filed.dt.year.value_counts().sort_index().to_dict())
    return activist_13d.main(q or "8-K buyback", 0, side, "2020-12-31", e)


if __name__ == "__main__":
    main(*sys.argv[1:])
