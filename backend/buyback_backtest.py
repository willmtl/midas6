#!/usr/bin/env python3
"""BUYBACK BACKTEST (user: "full historical backtest of [buyback_scan] to see the influence on price").
Point-in-time, quarterly, 2010+:
  data at quarter end Q (SEC XBRL frames) -> portfolio formed at the month end 3 months later (10-Q/10-K filing lag),
  held 3 months, total return from monthly_px adj_close, excess vs the equal-weight universe of the same date.
Signals:
  rp = StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1 / market cap (announced, not completed)
  ns = dei shares outstanding YoY change (split-adjusted; < 0 = net buyback actually done)
  pb = PaymentsForRepurchaseOfCommonStock last full CY / market cap (cash spent)
Universe: CIK mapped to a monthly_px ticker (current SEC map + delisted name match), mcap >= $300M, price >= $5.
Market cap = split-adjusted close x later-split factor (EODHD splits) x shares reported at Q.
shortcut: delisted CIKs only by exact normalized name; unmatched dead names drop out (survivor tilt in both legs).
Inputs in _bb/ (copied from the project .data): monthly_px.json, sec_ticker_cik.json. Caches frames/splits there.
Run: deck-stack exec backend -- python -u buyback_backtest.py"""
import os, re, json, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from api.tasks import _eodhd_get, _eodhd_sym
from core.models import DelistedCompany

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
UA = {"User-Agent": "rotation-research william2@webisoft.com"}
YEARS = range(2009, 2027)


def cached(name, fn):
    p = os.path.join(D, name)
    if os.path.exists(p):
        return json.load(open(p))
    v = fn()
    _tmp = str(p) + ".tmp"
    json.dump(v, open(_tmp, "w"))
    os.replace(_tmp, p)
    return v


def frame(tag, unit, per, ns="us-gaap"):
    time.sleep(0.15)  # SEC fair access < 10 req/s
    try:
        with urllib.request.urlopen(urllib.request.Request(
                f"https://data.sec.gov/api/xbrl/frames/{ns}/{tag}/{unit}/{per}.json", headers=UA), timeout=60) as r:
            return [[x["cik"], x["entityName"], x["end"], x["val"]] for x in json.load(r)["data"]]
    except Exception:
        return []


def frames():
    out = {}
    for y in YEARS:
        out[f"pb{y}"] = frame("PaymentsForRepurchaseOfCommonStock", "USD", f"CY{y}")
        for q in range(1, 5):
            out[f"rp{y}Q{q}"] = frame("StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1", "USD", f"CY{y}Q{q}I")
            out[f"sh{y}Q{q}"] = frame("EntityCommonStockSharesOutstanding", "shares", f"CY{y}Q{q}I", "dei")
        print(y, {k: len(v) for k, v in out.items() if str(y) in k}, flush=True)
    return out


F = cached("frames.json", frames)
px = json.load(open(os.path.join(D, "monthly_px.json")))
norm = lambda s: re.sub(r"[^a-z0-9]", "", re.sub(r"\b(inc|corp|corporation|co|company|ltd|plc|holdings?|group|the|lp|llc)\b", "", s.lower()))

# CIK -> ticker: current SEC map first, then delisted names
t2c = json.load(open(os.path.join(D, "sec_ticker_cik.json")))
c2t = {}
for t, c in t2c.items():
    if t in px:
        c2t.setdefault(int(c), t)
names = {int(r[0]): r[1] for v in F.values() for r in v}
dead = {}
for t, n, sym in DelistedCompany.objects.filter(ticker__in=list(px)).values_list("ticker", "name", "eodhd_symbol"):
    dead.setdefault(norm(n), (t, sym))
dsym = {}
for c, n in names.items():
    if c not in c2t and norm(n) in dead:
        c2t[c], dsym[dead[norm(n)][0]] = dead[norm(n)]
print(f"CIKs {len(names)}  mapped {len(c2t)} (delisted by name {len(dsym)})", flush=True)


def splits():
    def one(t):
        s = dsym.get(t) or _eodhd_sym(t)
        v = _eodhd_get(f"splits/{s}", **{"from": "2008-01-01"}) if s else []
        return t, [[x["date"], x["split"]] for x in v] if isinstance(v, list) else []
    with ThreadPoolExecutor(8) as ex:
        return dict(ex.map(one, sorted(set(c2t.values()))))


SP = cached("splits.json", splits)


def later(t, d):
    """product of split ratios after date d (shares then x this = shares in today's basis)."""
    f = 1.0
    for sd, s in SP.get(t, []):
        a, b = (float(x) for x in s.split("/"))
        if sd > d and a > 0 and b > 0:
            f *= a / b
    return f


P = {t: pd.DataFrame(list(v.values()), index=pd.to_datetime(list(v.keys())), columns=["c", "a"]).sort_index()
     for t, v in px.items() if t in set(c2t.values()) | {"SPY"}}

rows = []
qs = [(y, q) for y in YEARS for q in range(1, 5)]
for i, (y, q) in enumerate(qs):
    qe = pd.Timestamp(y, 3 * q, 1) + pd.offsets.MonthEnd(0)
    fd, xd, x12 = qe + pd.offsets.MonthEnd(3), qe + pd.offsets.MonthEnd(6), qe + pd.offsets.MonthEnd(15)
    if xd > pd.Timestamp("2026-11-30"):  # last full month-end in monthly_px: no partial 3m holds
        break
    sh = {r[0]: (r[2], r[3]) for r in F.get(f"sh{y}Q{q}", [])}
    sh4 = {r[0]: (r[2], r[3]) for r in F.get(f"sh{y - 1}Q{q}", [])}
    rp = {r[0]: r[3] for r in F.get(f"rp{y}Q{q}", [])}
    pb = {r[0]: r[3] for r in F.get(f"pb{y - 1 if q < 4 else y}", [])}  # last full CY already filed by fd
    for c, (se, s) in sh.items():
        t = c2t.get(c)
        if t not in P or s <= 0:
            continue
        p = P[t]
        h = p[p.index <= qe]
        a0 = p["a"].get(fd)
        if h.empty or a0 is None or (qe - h.index[-1]).days > 31:
            continue
        sadj = s * later(t, se)
        mcap = h["c"].iloc[-1] * sadj
        if mcap < 3e8 or h["c"].iloc[-1] * later(t, str(qe.date())) < 5:
            continue
        f = p[(p.index > fd) & (p.index <= xd)]["a"]
        f12 = p[(p.index > fd) & (p.index <= x12)]["a"]
        if f.empty:
            continue
        ns = sadj / (sh4[c][1] * later(t, sh4[c][0])) - 1 if c in sh4 and sh4[c][1] > 0 else np.nan
        rows.append(dict(fd=fd, cik=c, t=t, mcap=mcap, rp=rp[c] / mcap if c in rp else np.nan, ns=ns,
                         pb=pb[c] / mcap if c in pb else np.nan, r3=f.iloc[-1] / a0 - 1,
                         r12=f12.iloc[-1] / a0 - 1 if len(f12) >= 12 else np.nan))
d = pd.DataFrame(rows)
d = d[(d.ns.abs() < 0.5) | d.ns.isna()]  # bad share counts / unmapped splits
START, MID = os.environ.get("START", "2009"), os.environ.get("MID", "2018")
d = d[d.fd >= START]
d["x3"] = d.r3 - d.groupby("fd").r3.transform("mean")
d["x12"] = d.r12 - d.groupby("fd").r12.transform("mean")
spy = P["SPY"]["a"]
print(f"\nrows {len(d)}  quarters {d.fd.nunique()}  {d.fd.min().date()}..{d.fd.max().date()}  "
      f"median names/qtr {d.groupby('fd').size().median():.0f}  with rp {d.rp.notna().sum()}", flush=True)


def book(g):
    """quarterly series of equal-weight 3m excess (vs universe) -> ann. excess, t, hit."""
    s = g.groupby("fd").x3.mean()
    if s.empty:
        return pd.Series(dtype=float)
    return pd.Series(dict(n=g.groupby("fd").size().mean(), q=len(s), ann_x=((1 + s).prod() ** (4 / len(s)) - 1) * 100,
                          t=s.mean() / s.std() * np.sqrt(len(s)), hit=(s > 0).mean() * 100, x12=g.x12.mean() * 100))


def qn(v, q=5):
    """quantile bucket 1..q; quarters with < 25 names are skipped."""
    return pd.qcut(v.rank(method="first"), q, labels=False) + 1 if v.notna().sum() >= 25 else v * np.nan


def report(lab, col, q=5, sub=None):
    g = (sub if sub is not None else d).dropna(subset=[col]).copy()
    g["b"] = g.groupby("fd")[col].transform(lambda v: qn(v, q))
    for per, m in (("all", g.fd >= START), (f"<{MID}", g.fd < MID), (f"{MID}+", g.fd >= MID)):
        print(f"\n{lab} quintiles ({per}), 1 = lowest {col}:")
        print(g[m].groupby("b")[["fd", "x3", "x12"]].apply(book).round(2).to_string())


print("\n== tagged open authorization vs not (same universe) ==")
print(pd.DataFrame({"tagged": book(d[d.rp.notna() & (d.rp > 0)]), "untagged": book(d[d.rp.isna()]),
                    "auth = 0": book(d[d.rp == 0])}).round(2).to_string())
report("remaining authorization / mcap", "rp", sub=d[d.rp > 0])
report("net share change YoY", "ns")
report("buyback cash last CY / mcap", "pb", sub=d[d.pb > 0])

# long-only book: top rp quintile, top ns-shrink quintile, both; vs EW universe and SPY
d["rpq"] = d[d.rp > 0].groupby("fd").rp.transform(qn)
d["nsq"] = d.groupby("fd").ns.transform(qn)
books = {"EW universe": d, "top rp quintile": d[d.rpq == 5], "top shrink quintile": d[d.nsq == 1],
         "top rp + shrinking": d[(d.rpq >= 4) & (d.ns < -0.02)]}
out = {}
for k, g in books.items():
    s = g.groupby("fd").r3.mean()
    out[k] = s
s = pd.Series({fd: spy.get(fd + pd.offsets.MonthEnd(3)) / spy.get(fd) - 1 for fd in out["EW universe"].index})
out["SPY"] = s
print("\n== long-only quarterly books (3m hold, equal weight) ==")
for k, s in out.items():
    s = s.dropna()
    eq = (1 + s).cumprod()
    print(f"{k:22s} CAGR {(eq.iloc[-1] ** (4 / len(s)) - 1) * 100:6.2f}%  Sharpe {s.mean() / s.std() * 2:5.2f}  "
          f"maxDD {((eq / eq.cummax().clip(lower=1)).min() - 1) * 100:6.1f}%  {MID}+ CAGR "
          f"{((1 + s[s.index >= MID]).prod() ** (4 / (s.index >= MID).sum()) - 1) * 100:6.2f}%")
_dst = os.path.join(D, "buyback_panel.csv")
_tmp = str(_dst) + ".tmp"
d.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)
