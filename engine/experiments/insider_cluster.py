"""Insider cluster buying (Form 4 news; Cohen-Malloy-Pomorski 2012, Alldredge-Blank 2019): a stock where CLUSTER+
distinct insiders bought on the open market (code P) within 30 days, worth MINVAL+ in total. Event = the filing date
the cluster first forms (no repeat for that ticker within 90 days). Data: SEC bulk Form 345 data sets, quarterly
2016q4+, filing date = public. Trade: buy at the open of the first session after the filing date, sell at the close
HOLD sessions later; price >= $3 and 20-session median dollar volume >= $1M at the prior close (Polygon grouped
daily, delisted included); COST per side. Book: K slots of 1/K equity each, new events skip when full (oldest
filing first), cash otherwise. Settings fixed before looking; 2017-2020 in sample, 2021+ check.
  deck-stack exec backend -- python -m engine.experiments.insider_cluster"""
import io, urllib.request, zipfile
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.auditor_scan import UA
from engine.experiments.gap_news import panel

CLUSTER, MINVAL, HOLD, K, COST = 3, 1e5, 21, 10, 0.0025
BASE = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets"


def quarter(q):
    def build():
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(f"{BASE}/{q}_form345.zip", headers=UA), timeout=120).read()))
        except Exception:
            return pd.DataFrame(columns=["acc", "filed", "ticker", "owner", "value"])
        rd = lambda n, c: pd.read_csv(z.open(n), sep="\t", usecols=c, dtype=str)
        s = rd("SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "ISSUERTRADINGSYMBOL", "DOCUMENT_TYPE"])
        t = rd("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE"])
        o = rd("REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK"]).drop_duplicates("ACCESSION_NUMBER")
        t = t[t.TRANS_CODE == "P"].assign(value=lambda x: pd.to_numeric(x.TRANS_SHARES, errors="coerce") * pd.to_numeric(x.TRANS_PRICEPERSHARE, errors="coerce"))
        t = t.groupby("ACCESSION_NUMBER").value.sum().reset_index()
        d = t.merge(s[s.DOCUMENT_TYPE.isin(["4", "4/A"])], on="ACCESSION_NUMBER").merge(o, on="ACCESSION_NUMBER")
        d = d.rename(columns={"ACCESSION_NUMBER": "acc", "FILING_DATE": "filed", "ISSUERTRADINGSYMBOL": "ticker", "RPTOWNERCIK": "owner"})
        d["filed"] = pd.to_datetime(d.filed, format="%d-%b-%Y", errors="coerce")
        d["ticker"] = d.ticker.str.upper().str.strip()
        return d[["acc", "filed", "ticker", "owner", "value"]]
    return data._cached(f"edgar/f345/{q}", build)


def events(b):
    out = []
    for tk, g in b.sort_values("filed").groupby("ticker"):
        last = None
        for d in g.filed.unique():
            w = g[(g.filed > d - pd.Timedelta(days=30)) & (g.filed <= d)]
            if w.owner.nunique() >= CLUSTER and w.value.sum() >= MINVAL and (last is None or (d - last).days > 90):
                out.append((tk, d, w.owner.nunique(), w.value.sum()))
                last = d
    return pd.DataFrame(out, columns=["ticker", "filed", "n", "value"])


def main():
    qs = [f"{y}q{q}" for y in range(2016, 2027) for q in range(1, 5)][3:]
    b = pd.concat([quarter(q) for q in qs])
    b = b[b.value > 0 & b.filed.notna()]
    e = events(b[b.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)])
    p = panel()
    g = p.groupby("ticker")
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = g.close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    e["i"] = sess.searchsorted(e.filed, side="right")          # first session strictly after the filing date
    e = e[e.i + HOLD < len(sess)]
    e["d_in"] = sess[e.i]
    px = p.set_index(["ticker", "date"])
    k = pd.MultiIndex.from_arrays([e.ticker, e.d_in])
    e["open"], e["prev"], e["dvol"] = (px[c].reindex(k).values for c in ("open", "prev", "dvol"))
    e["out"] = px.close.reindex(pd.MultiIndex.from_arrays([e.ticker, sess[e.i + HOLD]])).values
    e = e[(e.prev >= 3) & (e.dvol >= 1e6)].dropna(subset=["open", "out"])
    e["ret"] = e.out / e.open - 1
    e = e[e.ret.abs() < 2]                                      # unadjusted split inside the window
    print(f"{len(b)} purchase filings, {len(e)} tradable cluster events, {e.ticker.nunique()} tickers;"
          f" mean {e.ret.mean():+.2%} median {e.ret.median():+.2%} gross per {HOLD}-session trade")
    print(e.groupby(e.d_in.dt.year).ret.agg(["mean", "median", "size"]).to_string(float_format=lambda v: f"{v:+.3f}"))
    # slot book on daily closes
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    r, busy = pd.Series(0.0, index=sess), np.zeros(len(sess), int)
    for x in e.sort_values(["d_in", "filed"]).itertuples():
        a, z = x.i, x.i + HOLD
        if busy[a:z + 1].max() >= K:
            continue
        busy[a:z + 1] += 1
        path = cl[x.ticker].iloc[a:z + 1].ffill().values
        dr = np.r_[path[0] / op[x.ticker].iloc[a] - 1, path[1:] / path[:-1] - 1]
        dr[0] -= COST; dr[-1] -= COST
        r.iloc[a:z + 1] += np.nan_to_num(dr) / K
    spy = cl["SPY"].pct_change().fillna(0)
    for name, sl in (("all", slice(None)), ("2017-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        s, m = stats((1 + r[sl]).cumprod()), stats((1 + spy[sl]).cumprod())
        print(f"{name:9} CAGR {s['cagr']:+.1%} Sharpe {s['sharpe']:.2f} DD {s['max_dd']:+.1%} | SPY {m['cagr']:+.1%} {m['sharpe']:.2f}; mean slots used {busy.mean():.1f}/{K}")


if __name__ == "__main__":
    main()
