"""Full test of the FCF-yield book on its own (2026-12-25), report engine/reports/fcf_full.md.
Same loader and book as ey_explore.py (DB candles incl. delisted, EDGAR fundamentals, repaired avail dates, as-traded price,
top 1000 by 60-day median dollar volume, price > $5, monthly, quintiles, 10 bp a side, GC 0.5% on shorts) but from 2016,
so 2016-2019 is a period no earlier test saw. Tests: (1) by year; (2) quintile ladder Q1..Q5 minus universe;
(3) legs; (4) sector-neutral (SIC buckets) and size-neutral (market-cap terciles) quintiles; (5) negative-FCF names excluded;
(6) top 500 universe; (7) beta to SPY; (8) tails: without the best 5 months / 10% of months, by period.
Run: deck-stack exec backend -- timeout 1500 python -u fcf_full.py > engine/reports/fcf_full.txt"""
import os, json, bisect, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
import price_basis
from pit_fundamentals import repaired_avail_dates

q = lambda s: pd.read_sql(s, connection)
px = q("select ticker, date, close, volume from core_candle where date >= '2015-11-01'")
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C.notna().sum(1) > 500]  # trading days only (crypto weekend rows)
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)).rolling(60, min_periods=40).median()
R = C.pct_change(fill_method=None).clip(-.5, .5)
fr = q("select ticker, avail_date, period_end, free_cash_flow, shares_outstanding from core_financialreport where avail_date >= '2014-06-01'")
fr["avail_date"] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in fr.groupby("ticker")])
fr = fr.sort_values(["ticker", "period_end"])
fr["fcf4"] = fr.groupby("ticker")["free_cash_flow"].transform(lambda s: s.rolling(4, min_periods=4).sum())
fr = fr.sort_values(["avail_date", "period_end"])
SPL = price_basis.load_splits()

sic = json.load(open("engine/.cache/backend/bb/sic.json"))
CIK = pd.read_parquet("engine/.cache/edgar/company_tickers.parquet")
CIK = dict(zip(CIK["ticker"], CIK["cik_str"]))  # shortcut: current SEC ticker map, old/renamed tickers land in "unknown"
EDGES = [(100, "other"), (1000, "materials"), (1300, "energy"), (1400, "materials"), (1500, "industrials"), (2000, "staples"),
         (2800, "health"), (2900, "energy"), (3000, "materials"), (3570, "tech"), (3580, "industrials"), (3600, "tech"),
         (3700, "industrials"), (3800, "health"), (3900, "industrials"), (4000, "industrials"), (4800, "comm"), (4900, "utilities"),
         (5000, "discretionary"), (6000, "financials"), (6500, "realestate"), (6800, "financials"), (7000, "discretionary"),
         (7370, "tech"), (7380, "discretionary"), (8000, "health"), (8100, "industrials")]
KEYS = [e[0] for e in EDGES]
sector = lambda c: EDGES[max(bisect.bisect_right(KEYS, int(sic[str(c)])) - 1, 0)][1] if str(c) in sic and sic[str(c)] else "unknown"

rebal = [C.index[C.index <= d][-1] for d in C.loc["2016-01-31":].resample("ME").last().index]
SNAP = []
for d in rebal:
    p = C.loc[d]
    uni = DV.loc[d][(p > 5)].dropna().nlargest(1000).index
    p_at = price_basis.as_traded_close(p[uni].to_frame(d).T, SPL).iloc[0]
    f = fr[fr["avail_date"] < d].groupby("ticker").tail(1).set_index("ticker").reindex(uni)
    mcap = p_at * f["shares_outstanding"]
    s = pd.DataFrame({"fcfy": (f["fcf4"] / mcap).replace([np.inf, -np.inf], np.nan), "mcap": mcap, "dv": DV.loc[d][uni],
                      "sec": [sector(int(c)) if pd.notna(c) else "unknown" for c in uni.map(CIK)]}, index=uni)
    SNAP.append((d, s))
print("sector coverage (last snapshot):", round((SNAP[-1][1].sec != "unknown").mean(), 2),
      "| FCF coverage by year:", {d.year: round(s.fcfy.notna().mean(), 2) for d, s in SNAP if d.month == 12})


def qbook(s, lo=.2, hi=.8, short=True):
    w = pd.Series(0., index=s.index)
    a, b = s.quantile(lo), s.quantile(hi)
    w[s >= b] = 1 / (s >= b).sum()
    if short:
        w[s <= a] = -1 / (s <= a).sum()
    return w


def within(s, g, **kw):  # quintile book inside each group, groups equal-weighted
    gs = [qbook(s[g == k], **kw) for k in g.unique() if (g == k).sum() >= 20]
    return pd.concat(gs) / len(gs) if gs else pd.Series(dtype=float)


def run(wfun, bp=10, gc=.5):
    ws = [wfun(s).rename(d) for d, s in SNAP]
    W = pd.concat(ws, axis=1).T.fillna(0).reindex(C.index).ffill().shift().fillna(0).loc["2016-02-01":]
    turn = W.diff().abs().sum(1)
    return (W * R.reindex(W.index)[W.columns].fillna(0)).sum(1) - turn * bp / 1e4 - (-W.clip(upper=0)).sum(1) * gc / 100 / 252


sr = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else np.nan
P = {"new 2016-19": slice("2016-02", "2019"), "seen IS 2020-23": slice("2020", "2023"), "seen OOS 2024+": slice("2024", None)}
spy = R["SPY"] if "SPY" in R else None


def line(lab, x):
    out = dict(case=lab, all=round(sr(x), 2), **{k: round(sr(x[v]), 2) for k, v in P.items()},
               cagr=round(((1 + x).prod() ** (252 / len(x)) - 1) * 100, 1),
               maxdd=round(((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100, 1))
    if spy is not None:
        out["beta"] = round(x.cov(spy.reindex(x.index).fillna(0)) / spy.reindex(x.index).var(), 2)
    return out


pd.set_option("display.width", 250)
B = {}
B["long/short quintiles"] = run(lambda s: qbook(s.fcfy.dropna()))
B["long minus universe"] = run(lambda s: qbook(s.fcfy.dropna(), short=False) - 1 / s.fcfy.notna().sum() * s.fcfy.notna()[s.fcfy.notna()])
B["universe minus short"] = run(lambda s: 1 / s.fcfy.notna().sum() * s.fcfy.notna()[s.fcfy.notna()] + qbook(s.fcfy.dropna()).clip(upper=0))
B["sector-neutral"] = run(lambda s: within(s.fcfy.dropna(), s.sec[s.fcfy.notna()]))
B["size-neutral (mcap terciles)"] = run(lambda s: within(s.fcfy.dropna(), pd.qcut(s.mcap[s.fcfy.notna()], 3, labels=False, duplicates="drop")))
B["positive FCF only"] = run(lambda s: qbook(s.fcfy[s.fcfy > 0]))
B["top 500 universe"] = run(lambda s: qbook(s.fcfy[s.dv >= s.dv.median()].dropna()))
B["deciles"] = run(lambda s: qbook(s.fcfy.dropna(), .1, .9))
print("\n== 1. books (10 bp a side, GC 0.5% on shorts); Sharpe by period, CAGR %, maxDD %, beta to SPY ==")
print(pd.DataFrame([line(k, v) for k, v in B.items()]).to_string(index=False))

x = B["long/short quintiles"]
print("\n== 2. main book by year: Sharpe / return % ==")
print(" | ".join(f"{y} {sr(g):.2f} / {g.sum() * 100:.1f}" for y, g in x.groupby(x.index.year)))

print("\n== 3. quintile ladder (equal weight, minus universe, gross): annual return % by period ==")
rows = []
for k in range(5):
    lad = run(lambda s, k=k: (lambda f: (f.rank(pct=True).sub(1e-9).mul(5).astype(int) == k).astype(float).pipe(lambda m: m / m.sum())
                              - 1 / len(f))(s.fcfy.dropna()), bp=0, gc=0)
    rows.append(dict(quintile=f"Q{k + 1}" + (" (lowest FCF yield)" if k == 0 else " (highest)" if k == 4 else ""),
                     **{n: round(lad[v].mean() * 252 * 100, 1) for n, v in P.items()}))
print(pd.DataFrame(rows).to_string(index=False))

print("\n== 4. tails, main book: monthly returns % ==")
m = (1 + x).resample("ME").prod() - 1
for n, v in {"all": slice(None), **P}.items():
    s = m[v].sort_values()
    print(f"  {n:16s} n {len(s)} sum {s.sum() * 100:.1f} pos {(s > 0).mean():.2f} without top 5 {s.iloc[:-5].sum() * 100:.1f} "
          f"without top 10% {s.iloc[:-max(1, len(s) // 10)].sum() * 100:.1f} worst 5 {s.iloc[:5].sum() * 100:.1f}")
