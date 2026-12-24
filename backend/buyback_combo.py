#!/usr/bin/env python3
"""BUYBACK COMBOS (user: "mix it with another indicator or other fundamental, keep iterating").
Base sets from buyback_backtest.py's panel (_bb/buyback_panel.csv, START=2021): shrinkers (YoY shares < -2%), top
buyback-cash quintile, top remaining-authorization quintile. Each base is cut by one condition (top or bottom half
of a feature within the base, per quarter): fundamentals from SEC XBRL annual frames (last CY whose 10-K is out by
the formation date: CY fd.year-1 from April on, else fd.year-2) and price features from monthly_px. Pick on 2021-23,
judge on 2024+ vs SPY. Equal weight, 3m hold, 0.2% round-trip cost per quarter (full turnover assumed).
Run: deck-stack exec backend -- python -u buyback_combo.py"""
import os, json, time, itertools, urllib.request
import numpy as np, pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
UA = {"User-Agent": "rotation-research william2@webisoft.com"}
COST, MID = 0.002, "2024"
DUR = ["NetCashProvidedByUsedInOperatingActivities", "PaymentsToAcquirePropertyPlantAndEquipment", "NetIncomeLoss",
       "PaymentsOfDividends", "PaymentsOfDividendsCommonStock"]
INST = ["Assets", "StockholdersEquity"]


def frame(tag, per):
    time.sleep(0.15)  # SEC fair access < 10 req/s
    try:
        with urllib.request.urlopen(urllib.request.Request(
                f"https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/{per}.json", headers=UA), timeout=60) as r:
            return {x["cik"]: x["val"] for x in json.load(r)["data"]}
    except Exception:
        return {}


p = os.path.join(D, "fund.json")
if not os.path.exists(p):
    _tmp = str(p) + ".tmp"
    json.dump({f"{t}|{y}": frame(t, f"CY{y}" if t in DUR else f"CY{y}Q4I") for t in DUR + INST for y in range(2018, 2026)},
              open(_tmp, "w"))
    os.replace(_tmp, p)
FU = {k: {int(c): v for c, v in m.items()} for k, m in json.load(open(p)).items()}
px = json.load(open(os.path.join(D, "monthly_px.json")))

d = pd.read_csv(os.path.join(D, "buyback_panel.csv"), parse_dates=["fd"])
d = d[d.fd >= "2021"].reset_index(drop=True)
P = {t: pd.DataFrame(list(v.values()), index=pd.to_datetime(list(v.keys())), columns=["c", "a"]).sort_index()
     for t, v in px.items() if t in set(d.t) | {"SPY"}}


def feats(r):
    y = r.fd.year - 1 if r.fd.month >= 4 else r.fd.year - 2
    g = lambda t: FU.get(f"{t}|{y}", {}).get(r.cik, np.nan)
    ocf, capex, ni, assets, eq = g(DUR[0]), g(DUR[1]), g(DUR[2]), g(INST[0]), g(INST[1])
    assets = assets if assets > 0 else np.nan
    div = np.nan_to_num(g(DUR[3])) or np.nan_to_num(g(DUR[4]))
    a = P[r.t]["a"]
    h = a[a.index <= r.fd].iloc[-13:]
    c = P[r.t]["c"][P[r.t].index <= r.fd].iloc[-12:]
    full = len(h) == 13
    return dict(fcfy=(ocf - np.nan_to_num(capex)) / r.mcap, ey=ni / r.mcap, roa=ni / assets, cfoa=ocf / assets,
                lev=1 - eq / assets, divy=div / r.mcap, shy=div / r.mcap + np.nan_to_num(r.pb),
                cover=float(np.nan_to_num(r.pb) * r.mcap <= ocf - np.nan_to_num(capex)) if ocf == ocf else np.nan,
                mom=h.iloc[-2] / h.iloc[0] - 1 if full else np.nan, ret6=h.iloc[-1] / h.iloc[-7] - 1 if full else np.nan,
                vol=h.pct_change().std() if full else np.nan, hi52=c.iloc[-1] / c.max() if len(c) == 12 else np.nan,
                size=np.log(r.mcap))


d = pd.concat([d, pd.DataFrame([feats(r) for r in d.itertuples()])], axis=1)
q5 = lambda col: d.groupby("fd")[col].transform(lambda v: pd.qcut(v.rank(method="first"), 5, labels=False) + 1
                                                 if v.notna().sum() >= 25 else v * np.nan)
d["pbq"], d["rpq"] = q5("pb"), q5("rp")
spy = P["SPY"]["a"]
SPY = pd.Series({fd: spy.get(fd + pd.offsets.MonthEnd(3)) / spy.get(fd) - 1 for fd in sorted(d.fd.unique())})
UNI = d.groupby("fd").r3.mean()


def stats(s):
    s = s.dropna()
    if len(s) < 4:
        return dict(cagr=np.nan, sh=np.nan, dd=np.nan)
    eq = (1 + s).cumprod()
    return dict(cagr=(eq.iloc[-1] ** (4 / len(s)) - 1) * 100, sh=s.mean() / s.std() * 2, dd=((eq / eq.cummax().clip(lower=1)).min() - 1) * 100)


def book(g):
    s = g.groupby("fd").r3.mean().reindex(SPY.index) - COST
    x = (s - UNI).dropna()
    a, b = stats(s[s.index < MID]), stats(s[s.index >= MID])
    return dict(n=g.groupby("fd").size().median(), **{k: v for k, v in stats(s).items()},
                is_cagr=a["cagr"], is_sh=a["sh"], oos_cagr=b["cagr"], oos_sh=b["sh"],
                x_t=x.mean() / x.std() * np.sqrt(len(x)))


BASES = {"shrink": d[d.ns < -0.02], "pb top5": d[d.pbq == 5], "rp top5": d[d.rpq == 5]}
FEATS = ["fcfy", "ey", "roa", "cfoa", "lev", "divy", "shy", "mom", "ret6", "vol", "hi52", "size"]
rows = {("SPY", "", ""): {**stats(SPY), "is_cagr": stats(SPY[SPY.index < MID])["cagr"], "is_sh": stats(SPY[SPY.index < MID])["sh"],
                          "oos_cagr": stats(SPY[SPY.index >= MID])["cagr"], "oos_sh": stats(SPY[SPY.index >= MID])["sh"]},
        ("universe", "", ""): book(d)}


def half(g, f, hi):
    m = g.groupby("fd")[f].transform("median")
    return g[(g[f] > m) if hi else (g[f] <= m)]


for bn, g in BASES.items():
    rows[(bn, "", "")] = book(g)
    rows[(bn, "cover", "FCF-funded")] = book(g[g.cover == 1])
    for f in FEATS:
        for hi in (True, False):
            rows[(bn, f, "high" if hi else "low")] = book(half(g.dropna(subset=[f]), f, hi))
r = pd.DataFrame(rows).T
pd.set_option("display.width", 200)
print(f"panel {len(d)} rows, {d.fd.nunique()} quarters; single cuts tested {len(r) - 2}")
print(r.round(2).sort_values("is_sh", ascending=False).to_string())

# 2-way: top 6 single cuts by in-sample Sharpe, crossed within the same base
top = [k for k in r.sort_values("is_sh", ascending=False).index if k[1] not in ("", "cover")][:6]
rows2 = {}
for (b1, f1, s1), (b2, f2, s2) in itertools.combinations(top, 2):
    if b1 != b2 or f1 == f2:
        continue
    g = half(half(BASES[b1].dropna(subset=[f1, f2]), f1, s1 == "high"), f2, s2 == "high")
    rows2[(b1, f"{f1} {s1} + {f2} {s2}")] = book(g)
if rows2:
    print(f"\n2-way cuts of the top 6 ({len(rows2)} tested):")
    print(pd.DataFrame(rows2).T.round(2).sort_values("is_sh", ascending=False).to_string())
d["spy3"] = d.fd.map(SPY)
_dst = os.path.join(D, "buyback_combo_panel.csv")
_tmp = str(_dst) + ".tmp"
d.to_csv(_tmp, index=False)
os.replace(_tmp, _dst)

# control: the same 2-way cuts without the buyback condition (all stocks / stocks not shrinking and no buyback cash)
CTRL = {"all stocks": d, "no buyback": d[(d.ns >= 0) & ~(d.pb > 0)]}
rows3 = {}
for k in rows2:
    (f1, s1), (f2, s2) = [x.split() for x in k[1].split(" + ")]
    rows3[(k[0] + " / " + k[1], "buyback")] = rows2[k]
    for cn, cg in CTRL.items():
        rows3[(k[0] + " / " + k[1], cn)] = book(half(half(cg.dropna(subset=[f1, f2]), f1, s1 == "high"), f2, s2 == "high"))
if rows3:
    print("\ncontrol, same cuts without the buyback condition:")
    print(pd.DataFrame(rows3).T[["n", "cagr", "sh", "dd", "is_sh", "oos_sh", "oos_cagr"]].round(2).to_string())
