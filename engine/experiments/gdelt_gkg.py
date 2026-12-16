"""GDELT GKG 1.0 organizations (daily files, 2017+): per org-day article count (NUMARTS) and article-weighted tone,
matched by exact cleaned name to Polygon common stocks, delisted included (names shared by two listings dropped; no
event after a delisting). Reaches small companies the event-actor file (gdelt_company) misses. Event: count >= 3x the
trailing 60-day mean and >= 10 articles, one per ticker per 30 days; `pos` = tone above the org's trailing 60-day mean,
`neg` = below. Daily file lands the next morning: shift 1 (entry the session after the next day). activist_13d's book
and grid; 2017-2020 ranks the cells, 2021+ is the check.
  deck-stack exec backend -- python -m engine.experiments.gdelt_gkg [all|pos|neg] [side]"""
import concurrent.futures as cf, io, re, sys, urllib.request, zipfile
import pandas as pd
from engine import data
from engine.experiments import activist_13d
from engine.experiments.gdelt_company import DROP


def day(d):
    def build():
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(
                f"http://data.gdeltproject.org/gkg/{d:%Y%m%d}.gkg.csv.zip", headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()))
        except Exception:
            return pd.DataFrame(columns=["org", "arts", "tone"])
        g = pd.read_csv(z.open(z.namelist()[0]), sep="\t", usecols=["NUMARTS", "ORGANIZATIONS", "TONE"], dtype=str, quoting=3).dropna()
        g["arts"] = pd.to_numeric(g.NUMARTS, errors="coerce")
        g["tone"] = pd.to_numeric(g.TONE.str.split(",").str[0], errors="coerce")
        g = g.assign(org=g.ORGANIZATIONS.str.split(";")).explode("org").dropna()
        g["tw"] = g.tone * g.arts
        a = g.groupby("org").agg(arts=("arts", "sum"), tw=("tw", "sum"))
        a = a[a.arts >= 3]
        return a.assign(tone=a.tw / a.arts)[["arts", "tone"]].reset_index()
    return data._cached(f"gdelt/gkg/{d:%Y%m%d}", build)


def names():
    def build():
        r = [(x["ticker"], x.get("name", ""), (x.get("delisted_utc") or "")[:10]) for a in ("true", "false")
             for x in data._polygon("/v3/reference/tickers", market="stocks", type="CS", active=a, limit=1000)]
        return pd.DataFrame(r, columns=["ticker", "name", "delisted"])
    n = data._cached("polygon_cs_names", build)
    n["org"] = n.name.str.upper().str.replace(r"\b(COMMON|ORDINARY|CLASS [A-Z]\b|AMERICAN DEPOSITARY|UNITS?\b|WARRANT).*$", "", regex=True).str.replace(r"\bLIMITED\b|\bLLC\b|\s+IN$", "", regex=True).str.replace(DROP, "", regex=True).str.replace(r"[^A-Z0-9& ]", " ", regex=True).str.split().str.join(" ").str.strip(" &").str.lower()
    n = n[n.ticker.str.fullmatch(r"[A-Z]{1,5}") & (n.org.str.len() >= 4)]
    return n[~n.org.duplicated(keep=False)]


def main(kind="all", side=1):
    days = pd.date_range("2016-10-01", pd.Timestamp.today() - pd.Timedelta(days=2))
    n = names()
    with cf.ThreadPoolExecutor(8) as ex:
        g = pd.concat([x.assign(date=d)[x.org.isin(set(n.org))] for d, x in zip(days, ex.map(day, days))])
    g = g.merge(n[["org", "ticker", "delisted"]], on="org")
    print(f"{len(n)} names, {g.ticker.nunique()} matched tickers, {len(g)} org-days")
    w = g.pivot_table(index="date", columns="ticker", values="arts").reindex(days).fillna(0)
    t = g.pivot_table(index="date", columns="ticker", values="tone").reindex(days)
    m = w.rolling(60, min_periods=30).mean().shift()
    tm = t.rolling(60, min_periods=10).mean().shift()
    s = ((w >= 3 * m) & (w >= 10)).stack()
    s = s[s].reset_index()
    s.columns = ["filed", "ticker", "x"]
    s["dt"] = [t.at[a, b] - tm.at[a, b] for a, b in zip(s.filed, s.ticker)]
    s = s[s.dt > 0] if kind == "pos" else s[s.dt < 0] if kind == "neg" else s
    s = s.merge(n[["ticker", "delisted"]], on="ticker")
    s = s[(s.delisted == "") | (s.filed < pd.to_datetime(s.delisted.replace("", None)))].sort_values("filed")
    keep, last = [], {}
    for tk, d in zip(s.ticker, s.filed):
        ok = tk not in last or (d - last[tk]).days > 30
        keep.append(ok)
        last[tk] = d if ok else last[tk]
    e = s[keep][["ticker", "filed"]]
    print(f"{len(e)} spike events ({kind})")
    return activist_13d.main(f"gkg {kind}", 1, side, "2020-12-31", e)


if __name__ == "__main__":
    main(*sys.argv[1:])
