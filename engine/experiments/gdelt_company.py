"""GDELT per-company news: today's S&P 500 names (wiki_views.members, survivor-biased) matched to GDELT 1.0 event actor
names (Actor1Name/Actor2Name, e.g. "APPLE", "GOLDMAN SACHS"). Per company-day: article count and article-weighted tone.
Event: count >= 3x the trailing 60-day mean and >= 50 articles, one per company per 30 days; `pos` = tone above the
company's trailing 60-day mean tone (long), `neg` = below (`gdelt_company neg -1` shorts it). activist_13d's book and
grid; 2017-2020 ranks the cells, 2021+ is the check.
  deck-stack exec backend -- python -m engine.experiments.gdelt_company [all|pos|neg] [side]"""
import concurrent.futures as cf, io, re, sys, urllib.parse, urllib.request, zipfile
import pandas as pd
from engine import data
from engine.experiments.wiki_views import members
from engine.experiments import activist_13d

DROP = r"\b(INC|CORPORATION|CORP|COMPANY|CO|GROUP|HOLDINGS|HOLDING|PLC|LTD|INCORPORATED|THE|N\.V|S\.A|SE|AG)\b\.?"


def day(d):
    def build():
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(
                f"http://data.gdeltproject.org/events/{d:%Y%m%d}.export.CSV.zip", headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()))
        except Exception:
            return pd.DataFrame(columns=["actor", "arts", "tw"])
        x = pd.read_csv(z.open(z.namelist()[0]), sep="\t", header=None, usecols=[6, 16, 33, 34], dtype={6: str, 16: str}, on_bad_lines="skip")
        x = pd.concat([x[[6, 33, 34]].rename(columns={6: "actor"}), x[[16, 33, 34]].rename(columns={16: "actor"})]).dropna()
        x["tw"] = x[33] * x[34]
        g = x.groupby("actor").agg(arts=(33, "sum"), tw=("tw", "sum")).reset_index()
        return g[g.arts >= 5]                              # actor rows with some coverage only
    return data._cached(f"gdelt/actors/{d:%Y%m%d}", build)


def main(kind="all", side=1):
    m = members()
    m["actor"] = [re.sub(r"\s+", " ", re.sub(DROP, "", re.sub(r"\(.*?\)|[,_]", " ", urllib.parse.unquote(a)).upper())).strip(" .&") for a in m.article]
    name = dict(zip(m.actor, m.ticker))
    days = pd.date_range("2016-09-01", pd.Timestamp.today() - pd.Timedelta(days=2))
    with cf.ThreadPoolExecutor(4) as ex:
        a = pd.concat([x[x.actor.isin(name)].assign(d=d) for d, x in zip(days, ex.map(day, days))], ignore_index=True)
    a = a.pivot_table(index="d", columns="actor", values=["arts", "tw"], aggfunc="sum").reindex(days).fillna(0).astype(float)
    n, tone = a["arts"], a["tw"] / a["arts"]
    mu = n.rolling(60, min_periods=40).mean().shift()
    tmu = (a["tw"].rolling(60, min_periods=40).sum() / n.rolling(60, min_periods=40).sum()).shift()
    spike = (n >= 3 * mu) & (n >= 50) & (mu > 0)
    spike &= (tone > tmu) if kind == "pos" else (tone < tmu) if kind == "neg" else True
    e = spike.stack().loc[lambda s: s].reset_index()
    e.columns = ["filed", "actor", "_"]
    e = e.sort_values("filed")
    keep, last = [], {}
    for tk, d in zip(e.actor, e.filed):
        ok = tk not in last or (d - last[tk]).days > 30
        keep.append(ok)
        last[tk] = d if ok else last[tk]
    e = e[keep].assign(ticker=lambda x: x.actor.map(name))[["ticker", "filed"]]
    print(f"{len(name)} names, {n.columns.size} seen in GDELT, {len(e)} {kind} spikes")
    activist_13d.main(f"gdelt {kind}", 0, side, "2020-12-31", e)          # day file closes after the session: next open


if __name__ == "__main__":
    main(*sys.argv[1:])
