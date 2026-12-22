"""Insider cluster buying (Form 4 news; Cohen-Malloy-Pomorski 2012, Alldredge-Blank 2019): a stock where CLUSTER+
distinct insiders bought on the open market (code P) within 30 days, worth MINVAL+ in total. Event = the filing date
the cluster first forms (no repeat for that ticker within 90 days). Data: SEC bulk Form 345 data sets, quarterly
2016q4+, filing date = public. Trade: buy at the open of the first session after the filing date, sell at the close
HOLD sessions later; price >= $3 and 20-session median dollar volume >= $1M at the prior close (Polygon grouped
daily, delisted included); COST per side. Book: K slots of 1/K equity each, new events skip when full (oldest
filing first), cash otherwise. Base settings fixed before looking; then a 36-cell grid (cluster 2/3/4, officer among buyers, all vs small\n$1-10M dollar volume, hold 5/21/63) ranked on 2017-2020 Sharpe only; 2021+ is the check.
  deck-stack exec backend -- python -m engine.experiments.insider_cluster"""
import io, urllib.request, zipfile
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.auditor_scan import UA
from engine.experiments.gap_news import panel
from engine.experiments.income_etfs import total_return

CLUSTER, MINVAL, K, COST = 3, 1e5, 10, 0.0025
BASE = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets"


def _final(q, lag=0):
    """Quarter q ('2026q4') ended more than `lag` days ago (NY date): only then is its EDGAR data safe to cache.
    The Form 345 zip for a quarter is posted some days after it ends; a 404 before that must not cache an empty frame."""
    return pd.Period(q.upper(), "Q").end_time.date() + pd.Timedelta(days=lag) < pd.Timestamp.now(tz="America/New_York").date()


def quarter(q, code="P"):
    def build():
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(f"{BASE}/{q}_form345.zip", headers=UA), timeout=120).read()))
        except Exception:
            return pd.DataFrame(columns=["acc", "filed", "ticker", "owner", "value", "officer", "shares", "owned"])
        rd = lambda n, c: pd.read_csv(z.open(n), sep="\t", usecols=c, dtype=str)
        s = rd("SUBMISSION.tsv", ["ACCESSION_NUMBER", "FILING_DATE", "ISSUERTRADINGSYMBOL", "DOCUMENT_TYPE", "AFF10B5ONE"].__contains__)
        t = rd("NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE", "SHRS_OWND_FOLWNG_TRANS"])
        o = rd("REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP"]).drop_duplicates("ACCESSION_NUMBER")
        o["officer"] = o.RPTOWNER_RELATIONSHIP.fillna("").str.contains("Officer")
        t = t[t.TRANS_CODE == code].assign(value=lambda x: pd.to_numeric(x.TRANS_SHARES, errors="coerce") * pd.to_numeric(x.TRANS_PRICEPERSHARE, errors="coerce"))
        t["shares"], t["owned"] = (pd.to_numeric(t[c], errors="coerce") for c in ("TRANS_SHARES", "SHRS_OWND_FOLWNG_TRANS"))
        t = t.groupby("ACCESSION_NUMBER").agg(value=("value", "sum"), shares=("shares", "sum"), owned=("owned", "max")).reset_index()
        d = t.merge(s[s.DOCUMENT_TYPE == "4"], on="ACCESSION_NUMBER").merge(o, on="ACCESSION_NUMBER")
        d = d.rename(columns={"ACCESSION_NUMBER": "acc", "FILING_DATE": "filed", "ISSUERTRADINGSYMBOL": "ticker", "RPTOWNERCIK": "owner"})
        d["filed"] = pd.to_datetime(d.filed, format="%d-%b-%Y", errors="coerce")
        d["ticker"] = d.ticker.str.upper().str.strip()
        d["plan"] = d.get("AFF10B5ONE", pd.Series(index=d.index, dtype=str)).map({"1": True, "true": True, "0": False, "false": False})
        return d[["acc", "filed", "ticker", "owner", "value", "officer", "shares", "owned"] + (["plan"] if code == "S" else [])]
    return data._cached((f"edgar/f345s/{q}" if code == "P" else f"edgar/f345{code}p/{q}") + "_no4a", build, final=_final(q, 45))   # _no4a: caches before it counted 4/A twice


def events(b, c=CLUSTER):
    out = []
    for tk, g in b.sort_values("filed").groupby("ticker"):
        last = None
        for d in g.filed.unique():
            w = g[(g.filed > d - pd.Timedelta(days=30)) & (g.filed <= d)]
            if w.owner.nunique() >= c and w.value.sum() >= MINVAL and (last is None or (d - last).days > 90):
                out.append((tk, d, w.owner.nunique(), w.value.sum(), w.officer.any()))
                last = d
    return pd.DataFrame(out, columns=["ticker", "filed", "n", "value", "officer"])


def book(e, hold, sess, cl, op):
    """slot book on daily closes: K slots of 1/K, entry at the open, exit at the close `hold` sessions later."""
    r, busy = pd.Series(0.0, index=sess), np.zeros(len(sess), int)
    for x in e[e.i + hold < len(sess)].sort_values(["d_in", "filed"]).itertuples():
        a, z = x.i, x.i + hold
        c = cl[x.ticker].iloc[a:z + 1]
        if c.isna().any() and c.iloc[c.isna().values.argmax():].notna().any():   # split hole mid-hold: unadjusted closes jump
            continue
        if busy[a:z + 1].max() >= K:
            continue
        busy[a:z + 1] += 1
        path = cl[x.ticker].iloc[a:z + 1].ffill().values
        dr = np.r_[path[0] / op[x.ticker].iloc[a] - 1, path[1:] / path[:-1] - 1]
        dr[0] -= COST; dr[-1] -= COST
        r.iloc[a:z + 1] += np.nan_to_num(dr) / K
    return r


def eq(r):
    """equity with a 1.0 base at the prior session (stats() measures CAGR / DD from equity[0])."""
    return pd.concat([pd.Series([1.0], [r.index[0] - pd.offsets.BDay()]), (1 + r).cumprod()])


def main():
    qs = [f"{y}q{q}" for y in range(2016, 2027) for q in range(1, 5)][3:]
    b = pd.concat([quarter(q) for q in qs])
    b = b[(b.value > 0) & b.filed.notna()]
    b = b[b.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    p = panel()
    g = p.groupby("ticker")
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = g.close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    px = p.set_index(["ticker", "date"])
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    spy = total_return("SPY", "2016-01-01")[0].reindex(sess).ffill().pct_change().fillna(0)   # panel close is price-only
    # grid chosen on 2017-2020 only: cluster size x officer among buyers x size (dollar volume) x hold
    rows, books = [], {}
    for c in (2, 3, 4):
        e = events(b, c)
        e["i"] = sess.searchsorted(e.filed, side="right")          # first session strictly after the filing date
        e = e[e.i < len(sess)]
        e["d_in"] = sess[e.i]
        k = pd.MultiIndex.from_arrays([e.ticker, e.d_in])
        e["open"], e["prev"], e["dvol"] = (px[col].reindex(k).values for col in ("open", "prev", "dvol"))
        e = e[(e.prev >= 3) & (e.dvol >= 1e6)].dropna(subset=["open"])
        for off in (False, True):
            for size, lo, hi in (("all", 1e6, np.inf), ("small", 1e6, 1e7)):
                x = e[(e.officer | (not off)) & e.dvol.between(lo, hi)]
                for hold in (5, 21, 63):
                    r = book(x, hold, sess, cl, op)
                    a_, b_ = stats(eq(r[:"2020-12-31"])), stats(eq(r["2021-01-01":]))
                    key = (c, off, size, hold)
                    books[key] = r
                    rows.append(dict(cluster=c, officer=off, size=size, hold=hold, n=len(x), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                                     oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    t = pd.DataFrame(rows).sort_values("is_sh", ascending=False)
    pd.set_option("display.width", 200)
    print(t.to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    m = stats(eq(spy["2021-01-01":]))
    print(f"SPY 2021+: CAGR {m['cagr']:+.1%} Sharpe {m['sharpe']:.2f}; IS-best cell OOS: {t.iloc[0][['oos_cagr', 'oos_sh', 'oos_dd']].to_dict()}")

if __name__ == "__main__":
    main()
