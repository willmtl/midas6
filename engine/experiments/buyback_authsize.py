"""8-K new buyback programs ranked by authorization size / market cap (things_to_try #33, last untested buyback angle).
Events: EDGAR full-text search for new-program phrases (2016-10+), 8-K body or EX-99 press release. Dollar authorization =
largest "$X million/billion" in a sentence that mentions repurchase/buyback. Market cap = point-in-time buyback panel row
(backend _bb/buyback_panel.csv, latest formation date before the filing; up to ~6 months stale). One event per ticker per 90 days.
Tests: excess vs SPY from the next open's close proxy (close of the filing session) at +5/+21/+63 sessions by size bucket,
IS filed <= 2020 / OOS 2021+, mean, median, mean without the top 5%; then the activist_13d book per bucket.
  deck-stack exec backend -- python -u -m engine.experiments.buyback_authsize"""
import re
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments import activist_13d

src = open(__file__.replace("buyback_authsize.py", "asr_initial_delivery.py")).read()
exec(src[:src.index("NUM = re.compile")])   # get(), hits(): cached efts hits with accession ids
QS = ('"new share repurchase program"', '"new stock repurchase program"', '"new share repurchase authorization"',
      '"new stock repurchase authorization"')
AMT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(million|billion)", re.I)


def doc_text(id_, cik):
    adsh, fn = id_.split(":")
    def build():
        raw = get(f'https://www.sec.gov/Archives/edgar/data/{int(cik)}/{adsh.replace("-", "")}/{fn}').decode("utf-8", "ignore")
        txt = re.sub(r"\s+", " ", re.sub(r"&nbsp;|&#160;|&#xa0;", " ", re.sub(r"<[^>]+>", " ", raw)))
        return pd.DataFrame({"text": [txt[:400000]]})
    return D._cached(f"edgar/asr_doc/{adsh}_{fn}", build).text.iloc[0]


def auth(txt):
    v = []
    for s in re.split(r"(?<=[.;])\s+(?=[A-Z])", txt):
        if re.search(r"repurchas|buy ?back", s, re.I) and re.search(r"authoriz|approv|program", s, re.I):
            v += [float(n.replace(",", "")) * (1e9 if u.lower() == "billion" else 1e6) for n, u in AMT.findall(s)]
    return max(v) if v else np.nan


qts = [str(p) for p in pd.period_range("2016Q4", "2026Q3", freq="Q")]
H = []
for q in QS:
    for qt in qts:
        try: H.append(hits(q, qt))
        except Exception as e: print("efts skip", q, qt, e, flush=True)
H = pd.concat(H).drop_duplicates("id")
H = H[H.ftype.str.startswith(("8-K", "EX-99"))]
H["ticker"] = H.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
H = H.dropna(subset=["ticker"]).assign(filed=lambda x: pd.to_datetime(x.filed)).sort_values(["filed", "ftype"])
print("docs", len(H), "filings", H.id.str.split(":").str[0].nunique(), flush=True)
ev = []
for adsh, g in H.groupby(H.id.str.split(":").str[0], sort=False):
    a = np.nan
    for x in g.itertuples():
        try: a = np.nanmax([a, auth(doc_text(x.id, x.cik))])
        except Exception as e: print("doc skip", x.id, e, flush=True)
    ev.append(dict(ticker=g.ticker.iloc[0], filed=g.filed.iloc[0], auth=a))
E = pd.DataFrame(ev).sort_values("filed")
print("filings", len(E), "with a dollar amount", E.auth.notna().sum(), flush=True)
E = E.dropna(subset=["auth"])
keep, last = [], {}
for tk, d in zip(E.ticker, E.filed):
    ok = tk not in last or (d - last[tk]).days > 90
    keep.append(ok)
    last[tk] = d if ok else last[tk]
E = E[keep].astype({"filed": "datetime64[ns]"})

pn = pd.read_csv(D.ROOT / "backend/bb/buyback_panel.csv", parse_dates=["fd"])[["t", "fd", "mcap", "ns"]]
pn = pn.rename(columns={"t": "ticker"}).astype({"fd": "datetime64[ns]"}).sort_values("fd")
E = pd.merge_asof(E, pn, left_on="filed", right_on="fd", by="ticker", allow_exact_matches=False).dropna(subset=["mcap"])
E["sz"] = E.auth / E.mcap
E = E[E.sz < 1]   # parse errors (amounts bigger than the company)
E.to_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", index=False)
print(f"events with size and mcap: {len(E)}; size quantiles", E.sz.quantile([.1, .25, .5, .75, .9]).round(3).tolist())

C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
R = C.pct_change(fill_method=None)
bad = ((R < -.45) | (R > .80)).values
Cv, spy, col = C.values, C["SPY"].values, {t: i for i, t in enumerate(C.columns)}
pos = C.index.searchsorted(E.filed)   # first session >= filing date; entry at its close (filings often after hours)
def xr(t, a, h):
    i = col.get(t)
    if i is None or a + h >= len(C) or bad[a + 1:a + h + 1, i].any() or not Cv[a, i] > 0: return np.nan
    return Cv[a + h, i] / Cv[a, i] - spy[a + h] / spy[a]
for h in (5, 21, 63):
    E[f"x{h}"] = [xr(t, a, h) for t, a in zip(E.ticker, pos)]
B = {"size >= 10%": E.sz >= .10, "size 5-10%": E.sz.between(.05, .10, inclusive="left"),
     "size 2-5%": E.sz.between(.02, .05, inclusive="left"), "size < 2%": E.sz < .02}
for h in (5, 21, 63):
    print(f"\n== excess vs SPY, {h} sessions ==")
    for per, pm in (("IS <=2020", E.filed <= "2020-12-31"), ("OOS 2021+", E.filed > "2020-12-31")):
        for b, bm in B.items():
            x = E.loc[pm & bm, f"x{h}"].dropna()
            if len(x) < 20: print(f"  {per} {b:12s} n {len(x)}"); continue
            k = x.drop(x.nlargest(max(1, len(x) // 20)).index)
            print(f"  {per} {b:12s} n {len(x):4d} mean {x.mean():+.2%} med {x.median():+.2%} t {x.mean() / x.std() * len(x) ** .5:+.1f}"
                  f" hit {(x > 0).mean():.0%} | no top5% {k.mean():+.2%}")
for b, bm in B.items():
    print(f"\n===== {b} =====")
    activist_13d.run(E[bm][["ticker", "filed"]].copy(), b, 0, 1, "2020-12-31")
