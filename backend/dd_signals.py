"""Which -15% drawdowns bounce faster? Non-price features known at the episode start, plus two confirmation signals.
Episodes as in dd_cause_study.py (first close -15% below the 252d high, re-armed by a new high, 1999+, 68 large caps).
Features at the start: cause, speed of the drop, an earnings-day drop >=5% inside it, last earnings surprise,
insider open-market buying in the prior 3 months, earnings yield vs the stock's own 5y median.
Signals within 63d: next earnings reaction day closes up; an insider purchase is filed. Same exit (start + 126d) as buy now.
Data: yfinance (prices, earnings dates/surprises, splits), SEC XBRL annual diluted EPS (as first reported, split-adjusted),
OpenInsider purchases. Cached in .data/. Analyst revisions: no free history, not tested.
Run: deck-stack exec backend -- python dd_signals.py
"""
import io
import os
import re

import numpy as np
import pandas as pd
import requests
import yfinance as yf

SECTOR = {  # same mapping as dd_cause_study.py
    "XLK": "AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO",
    "XLY": "AMZN TSLA HD MCD NKE SBUX LOW TGT F GM NFLX DIS CMCSA",
    "XLF": "BRK-B JPM GS MS BAC C WFC AXP",
    "XLV": "UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS",
    "XLE": "XOM CVX", "XLP": "PG KO PEP COST WMT", "XLI": "BA CAT GE MMM HON LMT RTX UPS", "IYZ": "T VZ",
}
SEC_OF = {t: e for e, ts in SECTOR.items() for t in ts.split()}
X, WIN, EXIT = .15, 63, 126
H = {"User-Agent": "rotation-research backtest"}
CACHE = "dd_cache/.data"  # /app/.data is a root-owned volume; .data/ is gitignored
os.makedirs(CACHE, exist_ok=True)


def cached(name, fetch):
    p = f"{CACHE}/{name}.pkl"
    if not os.path.exists(p):
        _tmp = str(p) + ".tmp"
        pd.to_pickle(fetch(), _tmp)
        os.replace(_tmp, p)
    return pd.read_pickle(p)


def insider_buys(t):  # filing dates of open-market purchases
    r = requests.get(f"http://openinsider.com/screener?s={t}&xp=1&fd=0&cnt=5000", headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    x = next((x for x in pd.read_html(io.StringIO(r.text)) if "Filing\xa0Date" in x.columns), None)
    return pd.Series(dtype="datetime64[ns]") if x is None else pd.to_datetime(x["Filing\xa0Date"]).dt.normalize()


def annual_eps(t):  # (filed, eps) for each fiscal year, as first reported
    hits = requests.get(f"https://efts.sec.gov/LATEST/search-index?keysTyped={t}", headers=H, timeout=60).json()["hits"]["hits"]
    cik = next((h["_id"] for h in hits if t in re.findall(r"\(([^)]*)\)$", h["_source"]["entity"])[0].split(", ")), None)
    for concept in ("EarningsPerShareDiluted", "EarningsPerShareBasic"):
        r = requests.get(f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/us-gaap/{concept}.json", headers=H, timeout=60) if cik else None
        if r is not None and r.ok:
            f = pd.DataFrame(r.json()["units"]["USD/shares"])
            f = f[(f.form == "10-K") & f.start.notna()]
            f = f[(pd.to_datetime(f.end) - pd.to_datetime(f.start)).dt.days > 300].sort_values("filed").drop_duplicates("end")
            f = f.sort_values(["filed", "end"]).groupby("filed").last()  # a 10-K also restates prior years: keep its latest year
            return pd.Series(f.val.values, pd.to_datetime(f.index))
    return pd.Series(dtype=float)


px = yf.download(list(SEC_OF) + list(SECTOR) + ["SPY"], start="1997-01-01", auto_adjust=False, progress=False, group_by="ticker")
spy = px["SPY"]["Adj Close"]
rows = []
for t, e in SEC_OF.items():
    d = px[t].dropna()
    if len(d) < 600:
        continue
    k = (d["Adj Close"] / d.Close).values
    o, c, raw = d.Open.values * k, d["Adj Close"].values, d.Close.values
    r, rm, rs = d["Adj Close"].pct_change(), spy.reindex(d.index).pct_change(), px[e]["Adj Close"].reindex(d.index).pct_change()
    bm = (r.rolling(252).cov(rm) / rm.rolling(252).var()).values
    bs = (r.rolling(252).cov(rs) / rs.rolling(252).var()).values
    mv, sv = spy.reindex(d.index).values, px[e]["Adj Close"].reindex(d.index).values
    hi = d["Adj Close"].rolling(252, min_periods=1).max()
    dd = (d["Adj Close"] / hi - 1).values
    hidx = d["Adj Close"].rolling(252, min_periods=1).apply(np.argmax, raw=True).values

    ed = cached(f"earn_{t}", lambda: yf.Ticker(t).get_earnings_dates(limit=100))
    ed = pd.DataFrame(columns=["Reported EPS", "Surprise(%)"], index=pd.DatetimeIndex([], tz="UTC")) if ed is None else ed
    ed = ed[ed["Reported EPS"].notna()]
    # reaction day: same day if reported before noon, else the next trading day
    pos = [d.index.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") for ts in ed.index]
    react = {p: (c[p] / c[p - 1] - 1, s) for p, s in zip(pos, ed["Surprise(%)"]) if 0 < p < len(d)}
    rpos = np.array(sorted(react))
    ins = np.unique(d.index.searchsorted(cached(f"ins_{t}", lambda: insider_buys(t)).values))
    eps = cached(f"eps_{t}", lambda: annual_eps(t))
    eps.index = pd.to_datetime(eps.index)  # empty when SEC has no EPS for the ticker
    spl = yf.Ticker(t).splits
    spl.index = spl.index.tz_localize(None)
    eps = pd.Series([v / spl[spl.index > f].prod() for f, v in eps.items()], eps.index + pd.Timedelta(days=1))
    ep = eps.reindex(d.index.union(eps.index)).ffill().reindex(d.index).values.astype(float) / raw  # earnings yield, split-consistent

    armed = True
    for s in range(260, len(d) - EXIT - 1):
        if dd[s] == 0:
            armed = True
        if not (armed and dd[s] <= -X) or d.index[s] < pd.Timestamp("1999-01-01") or np.isnan(bs[s]):
            continue
        armed = False
        h = s - min(s, 251) + int(hidx[s])
        drop = c[s] / c[h] - 1
        mkt, sct = bm[s] * (mv[s] / mv[h] - 1), bs[s] * (sv[s] / sv[h] - 1)
        cause = "market" if mkt / drop >= .5 else "sector" if sct / drop >= .5 else "company"
        covered = len(rpos) and rpos[0] < h
        inwin = [react[p][0] for p in rpos if h < p <= s]
        before = [react[p][1] for p in rpos if p <= s]
        nxt = next((p for p in rpos if s < p <= s + WIN), None)
        insn = next((i for i in ins if s < i <= s + WIN), None)
        ex = c[s + EXIT]
        rows.append(dict(
            t=t, yr=d.index[s].year, cause=cause, speed=s - h,
            egap=(min(inwin) <= -.05 if inwin else False) if covered else None,
            beat=(before[-1] > 0) if covered and before and pd.notna(before[-1]) else None,
            insider=bool(((ins >= s - 63) & (ins <= s)).any()) if d.index[s].year >= 2004 else None,
            epgap=ep[s] - np.nanmedian(ep[s - 1260:s]) if s >= 1260 and np.isfinite(ep[s - 1260:s + 1]).sum() > 1000 else np.nan,
            r63=c[s + 63] / o[s + 1] - 1, now=ex / o[s + 1] - 1,
            earn_up=None if nxt is None or react[nxt][0] <= 0 else ex / o[nxt + 1] - 1, earn_seen=nxt is not None,
            ins_sig=None if insn is None else ex / o[insn + 1] - 1, ins_lag=None if insn is None else insn - s))

r = pd.DataFrame(rows)
print(f"{len(r)} episodes at -{X:.0%}, {r.t.nunique()} stocks, 1999+; company {(r.cause == 'company').sum()}")


def summ(q):
    return pd.Series({"n": len(q), "63d mean%": q.r63.mean() * 100, "126d mean%": q.now.mean() * 100, "126d med%": q.now.median() * 100,
                      "126d win%": (q.now > 0).mean() * 100, "126d p10%": q.now.quantile(.1) * 100})


r["speed"] = pd.cut(r.speed, [0, 20, 60, 260], labels=["fast <=20d", "21-60d", "slow >60d"])
r["egap"] = r.egap.map({True: "earnings day <=-5% in the drop", False: "no earnings drop >=5%"})
r["beat"] = r.beat.map({True: "last report beat", False: "last report miss/inline"})
r["insider"] = r.insider.map({True: "insider buy in prior 3m", False: "no insider buy"})
r["value"] = pd.qcut(r.epgap, 3, labels=["dear vs own 5y", "mid", "cheap vs own 5y"])
for col in ["cause", "speed", "egap", "beat", "insider", "value"]:
    for lab, q in [("all", r), ("company drops", r[r.cause == "company"])]:
        print(f"\n{col}, {lab}")
        print(q.groupby(col, observed=True).apply(summ).round(1).to_string())

print("\nconfirmation signals, same exit (start + 126d); 'not fired' = buy-now result where the signal never came")
for lab, q in [("all", r), ("company drops", r[r.cause == "company"])]:
    for sig, cond in [("next earnings reaction up", q.earn_up.notna()), ("insider buy filed", q.ins_sig.notna())]:
        a, b = q.loc[cond, "earn_up" if sig.startswith("next") else "ins_sig"], q.loc[cond, "now"]
        base = q[q.earn_seen] if sig.startswith("next") else q[q.yr >= 2004]
        nf = base.loc[~cond.reindex(base.index), "now"]
        print(f"{lab:<14}{sig:<28}fired {cond.sum() / len(base) * 100:3.0f}%  sig {a.mean()*100:5.1f} (win {(a > 0).mean()*100:3.0f}%, p10 {a.quantile(.1)*100:6.1f})"
              f"  now {b.mean()*100:5.1f} (win {(b > 0).mean()*100:3.0f}%, p10 {b.quantile(.1)*100:6.1f})  not fired now {nf.mean()*100:5.1f} (n {len(nf)})")

