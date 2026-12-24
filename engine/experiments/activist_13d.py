"""Activist stakes (Brav-Jiang-Partnoy-Thomas 2008: ~+7% around a Schedule 13D): buy the subject company at the open
of the first session after an initial SC 13D filing date (amendments skipped), one event per ticker per 90 days. Filings
from EDGAR full-index form.idx (each filing listed under filer and subject); CIK -> ticker as of the filing from the
Form 345 issuer records (delisted names included). Same price/volume filters, K-slot book and costs as insider_cluster.
Any other form type: `activist_13d "SC TO-I"` (issuer tender offers); `activist_13d 424B4 173 -1` = IPO lockup
expiry short (final prospectus + 173 days, about a week before the usual 180-day lockup ends; side -1 = short, costs still paid, no borrow fee).
`activist_13d 144 0 -1 2024-12-31`: Form 144 (proposed insider sale, electronic from 2023-04) short, 2025+ as the check. 6 cells (all vs small $1-10M dollar volume x hold 5/21/63) ranked on 2017-2020 Sharpe; 2021+ is the check.
  deck-stack exec backend -- python -m engine.experiments.activist_13d"""
import io, re, urllib.request, zipfile
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.auditor_scan import UA
from engine.experiments.gap_news import panel
from engine.experiments import insider_cluster as ic
from engine.experiments.insider_cluster import BASE, book

QS = [f"{y}q{q}" for y in range(2016, 2027) for q in range(1, 5)][3:]


def filings13d(q, form="SC 13D"):
    def build():
        y, n = q.split("q")
        try:
            t = urllib.request.urlopen(urllib.request.Request(f"https://www.sec.gov/Archives/edgar/full-index/{y}/QTR{n}/form.idx", headers=UA), timeout=300).read().decode("latin-1")
        except Exception:
            return pd.DataFrame(columns=["cik", "filed", "file"])
        rows = [m.groups() for m in re.finditer(re.escape(form) + r"\s{2,}.+?\s{2,}(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(\S+)", t, re.M) if m.start() == 0 or t[m.start() - 1] == "\n"]
        return pd.DataFrame(rows, columns=["cik", "filed", "file"])
    return data._cached(f"edgar/13d/{q}" if form == "SC 13D" else f"edgar/form/{form}/{q}", build, final=ic._final(q))   # current quarter's form.idx is partial


def issuers(q):
    def build():
        try:
            z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(f"{BASE}/{q}_form345.zip", headers=UA), timeout=120).read()))
        except Exception:
            return pd.DataFrame(columns=["cik", "ticker", "filed"])
        s = pd.read_csv(z.open("SUBMISSION.tsv"), sep="\t", usecols=["ISSUERCIK", "ISSUERTRADINGSYMBOL", "FILING_DATE"], dtype=str)
        s.columns = ["filed", "cik", "ticker"]
        s["filed"] = pd.to_datetime(s.filed, format="%d-%b-%Y", errors="coerce")
        s["ticker"] = s.ticker.str.upper().str.strip()
        return s.dropna().drop_duplicates(["cik", "ticker"])
    return data._cached(f"edgar/f345iss/{q}", build, final=ic._final(q, 45))


def main(form="SC 13D", shift=0, side=1, cut="2020-12-31", f=None):
    side = int(side)
    ic.COST = abs(ic.COST) * side                           # book() subtracts COST; negated below for shorts
    f = pd.concat([filings13d(q, form) for q in QS]).drop_duplicates() if f is None else f
    if "ticker" in f:                                       # events already keyed by ticker (e.g. news)
        return run(f.assign(filed=pd.to_datetime(f.filed)), form, shift, side, cut)
    f["cik"] = f.cik.astype(int).astype(str)
    f["filed"] = pd.to_datetime(f.filed).astype("datetime64[ns]")
    iss = pd.concat([issuers(q) for q in QS])
    iss["cik"] = iss.cik.astype(int).astype(str)
    iss["filed"] = pd.to_datetime(iss.filed).astype("datetime64[ns]")               # empty (future) quarters leave it object
    iss = iss[iss.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)].sort_values("filed")
    # ticker as of the filing: latest issuer record on or before it, else the first one after (new issuers)
    e = pd.merge_asof(f.sort_values("filed"), iss.rename(columns={"filed": "seen"}), left_on="filed", right_on="seen", by="cik", direction="nearest", tolerance=pd.Timedelta(days=365))
    e = e.dropna(subset=["ticker"]).drop_duplicates(["file", "ticker"]).sort_values("filed")
    keep, last = [], {}
    for tk, d in zip(e.ticker, e.filed):
        ok = tk not in last or (d - last[tk]).days > 90
        keep.append(ok)
        last[tk] = d if ok else last[tk]
    return run(e[keep][["ticker", "filed"]].copy(), form, shift, side, cut, len(f))


def run(e, form, shift, side, cut, nf=None):
    e["filed"] += pd.Timedelta(days=int(shift))             # event known in advance (lockup end)
    print(f"{nf} {form} index rows, {len(e)} subject events with a ticker")
    p = panel()
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = p.groupby("ticker").close.shift()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    px = p.set_index(["ticker", "date"])
    cl = p.pivot(index="date", columns="ticker", values="close").reindex(sess)
    op = p.pivot(index="date", columns="ticker", values="open").reindex(sess)
    spy = cl["SPY"].pct_change().fillna(0)
    e["i"] = sess.searchsorted(e.filed, side="right")
    e = e[e.i < len(sess)]
    e["d_in"] = sess[e.i]
    k = pd.MultiIndex.from_arrays([e.ticker, e.d_in])
    e["open"], e["prev"], e["dvol"] = (px[c].reindex(k).values for c in ("open", "prev", "dvol"))
    e = e[(e.prev >= 3) & (e.dvol >= 1e6)].dropna(subset=["open"])
    rows, books = [], {}
    for size, hi in (("all", np.inf), ("small", 1e7)):
        y = e[e.dvol <= hi]
        for hold in (5, 21, 63):
            r = side * book(y, hold, sess, cl, op)
            books[(size, hold)] = r
            # cumprod from the session before each slice so stats() (base = first level) keeps the slice's first return
            ri = r[:cut]
            a_, b_ = stats((1 + ri.iloc[max(ri.ne(0).values.argmax() - 1, 0):]).cumprod()), stats((1 + r.iloc[len(ri) - 1:]).cumprod())
            rows.append(dict(size=size, hold=hold, n=len(y), is_cagr=a_["cagr"], is_sh=a_["sharpe"],
                             oos_cagr=b_["cagr"], oos_sh=b_["sharpe"], oos_dd=b_["max_dd"]))
    t = pd.DataFrame(rows).sort_values("is_sh", ascending=False)
    print(t.to_string(index=False, float_format=lambda v: f"{v:+.2f}"))
    m = stats((1 + spy.iloc[len(spy[:cut]) - 1:]).cumprod())
    print(f"SPY after {cut}: CAGR {m['cagr']:+.1%} Sharpe {m['sharpe']:.2f}")
    return books, spy, e


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:])
