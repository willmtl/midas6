#!/usr/bin/env python3
"""OUR PRICE-ONLY TECHNIQUES ON FUTURES AND BONDS.

Futures are proxied by their ETFs (total return, Yahoo auto_adjust): Yahoo's continuous `=F` series are unadjusted
front months, so every roll shows up as a fake return (contango NG/CL, the basis on ES/ZN). An ETF return minus the
T-bill is the excess return of the futures it holds, roll cost included. Universe:
  bonds  SHY IEI IEF TLT TIP LQD HYG EMB          commodities  GLD SLV USO UNG DBA DBB DBC          FX  UUP FXE FXY
Sharpe is on excess returns (minus T-bill). Tests (signal at close t, held from t+1, 5 bps per switch, cash = 13-week T-bill ^IRX):
  A  trend 4-way per asset (trend_4way rules) + Heikin Ashi (weighted_ha > 0, daily n 1-20 / weekly n 1-8), walk-forward: best parameter by Sharpe before SPLIT, scored after
  B  multi-asset TSMOM book (the classic managed-futures trade): sign of 252d return, each asset scaled to 10% vol
     (60d EWM), long/short and long-only, vs risk-parity buy-hold (inverse-vol long) and 60/40 SPY/IEF
  C  cross-sectional momentum: monthly, hold the top 3 by 12-1m return (inverse-vol), vs equal-weight all
  D  seasonality: month-of-year t-stats, first/second half correlation of the monthly pattern; turn-of-month
  E  RSI(10) < 30 / > 70: 21-day forward excess return vs all days
  G  flagship-style rotation: top 3 by DD score (green only, optional RSI(14) > 70 skip), weekly / month-end
  F  DD score (flagship DD vs SPY: indicators.independent isortino > 0, and own dd_stock > 0) long/cash vs buy-hold
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/futures_bonds.py
"""
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf
from engine import indicators as ind
from engine.config import Config
from engine.experiments.trend_4way import RULES, stats, run

CLASSES = {"bond": ["SHY", "IEI", "IEF", "TLT", "TIP", "LQD", "HYG", "EMB"],
           "cmdty": ["GLD", "SLV", "USO", "UNG", "DBA", "DBB", "DBC"],
           "fx": ["UUP", "FXE", "FXY"]}
CLS = {tk: k for k, v in CLASSES.items() for tk in v}
TK = list(CLS)
SPLIT = "2016-01-01"
COST = 0.0005
f2 = lambda x: f"{x:.2f}"

raw = yf.download(TK + ["SPY"], start="2002-01-01", progress=False, auto_adjust=True)
px = raw["Close"]
irx = yf.download("^IRX", start="2002-01-01", progress=False)["Close"].squeeze()
cash = (irx.reindex(px.index).ffill() / 100 / 252).fillna(0)
ret = px.pct_change()
ex = ret.sub(cash, axis=0)                                      # futures-equivalent excess return


def sh(r):
    """Excess-return Sharpe: a long/cash switch parked in T-bills would otherwise look better than it is."""
    r = (r - cash.reindex(r.index)).dropna()
    return r.mean() / r.std() * np.sqrt(252) if len(r) > 20 else np.nan


def tstat(s):
    s = s.dropna()
    return s.mean() / s.std() * np.sqrt(len(s)) if len(s) > 2 else np.nan


# ---- A: trend 4-way walk-forward ----
print(f"== A  trend 4-way, best param by Sharpe pre-{SPLIT}, scored after (long/cash) ==")
rows = []
for tk in TK:
    c = px[tk].dropna()
    cs, warm = cash.reindex(c.index), c.index[min(260, len(c) - 1)]
    pre, post = slice(warm, pd.Timestamp(SPLIT) - pd.Timedelta(days=1)), slice(SPLIT, None)
    bh = c.pct_change().fillna(0)
    bpost = stats(bh[post])
    o, h, l = (raw[k][tk].reindex(c.index) for k in ("Open", "High", "Low"))
    ha = {**{f"d{n}": (lambda c, n=n: ind.weighted_ha(o, h, l, c, n) > 0) for n in (1, 3, 5, 10, 20)},
          **{f"w{n}": (lambda c, n=n: ind.weekly_ha(o, h, l, c, n) > 0) for n in (1, 2, 4, 8)}}
    for name, grid in {**RULES, "HEIKIN_ASHI": ha}.items():
        res = {p: run(c, cs, f(c))[0] for p, f in grid.items()}
        best = max(res, key=lambda p: sh(res[p][pre]))
        s = stats(res[best][post])
        x22 = lambda r: sh(r[post][r[post].index.year != 2022])
        rows.append(dict(tk=tk, cls=CLS[tk], ind=name, p=best, post_sh=sh(res[best][post]), bh_sh=sh(bh[post]),
                         d_sh=sh(res[best][post]) - sh(bh[post]), d_sh_x22=x22(res[best]) - x22(bh), post_cagr=s["cagr"] * 100, bh_cagr=bpost["cagr"] * 100,
                         post_mdd=s["mdd"] * 100, bh_mdd=bpost["mdd"] * 100,
                         grid_med_d_sh=np.median([sh(r[post]) for r in res.values()]) - sh(bh[post])))
A = pd.DataFrame(rows)
print(A.to_string(index=False, float_format=f2))
print("\nmean by class x indicator (d_sh = timed minus buy-hold Sharpe, post)")
print(A.groupby(["cls", "ind"])[["d_sh", "d_sh_x22", "grid_med_d_sh", "post_mdd", "bh_mdd"]].mean().to_string(float_format=f2))

# ---- B: multi-asset TSMOM book ----
vol = ex.ewm(span=60, min_periods=60).std() * np.sqrt(252)
w_vol = (0.10 / vol).clip(upper=3)                             # each asset at 10% vol, max 3x
mom = np.sign(px[TK].pct_change(252))


def book(w):
    w = w.shift(1)                                              # decided at close t, held from t+1
    n = w.notna().sum(axis=1).replace(0, np.nan)
    r = (w * ex[TK]).sum(axis=1) / n - (w.diff().abs().sum(axis=1) / n) * COST
    return (r + cash).loc["2004-01-01":]


B = {"TSMOM L/S": book(mom * w_vol[TK]), "TSMOM long-only": book(mom.clip(lower=0) * w_vol[TK]),
     "risk-parity B&H": book(w_vol[TK]),
     "60/40 SPY/IEF": (0.6 * ret.SPY + 0.4 * ret.IEF).loc["2004-01-01":], "SPY": ret.SPY.loc["2004-01-01":]}
for k in CLASSES:
    B[f"TSMOM L/S {k}"] = book((mom * w_vol)[CLASSES[k]].reindex(columns=TK))
B["50% SPY + 50% TSMOM L/S"] = 0.5 * B["SPY"] + 0.5 * B["TSMOM L/S"]
print("\n== B  TSMOM book (10% vol per asset, equal risk across assets present) ==")
spy = ret.SPY
out = {}
for k, r in B.items():
    r = r.dropna()
    out[k] = dict(cagr_all=stats(r)["cagr"] * 100, sh_all=sh(r), mdd=stats(r)["mdd"] * 100,
                  sh_pre=sh(r[:SPLIT]), sh_post=sh(r[SPLIT:]), corr_spy=r.corr(spy),
                  y2008=(1 + r["2008"]).prod() * 100 - 100, y2020=(1 + r["2020"]).prod() * 100 - 100,
                  y2022=(1 + r["2022"]).prod() * 100 - 100)
print(pd.DataFrame(out).T.to_string(float_format=f2))

# ---- C: cross-sectional momentum ----
print("\n== C  cross-sectional 12-1m momentum, top 3 monthly, inverse-vol, vs equal-weight inverse-vol ==")
me = px[TK].resample("ME").last()
score = me.shift(1) / me.shift(12) - 1
XS = {}
for grp, cols in {"all": TK, **CLASSES}.items():
    if len(cols) < 4:
        continue
    top = score[cols].rank(axis=1, ascending=False) <= 3
    pick = top.reindex(px.index, method="ffill").reindex(columns=TK).fillna(False)
    XS[f"top3 {grp}"] = book(w_vol[TK].where(pick))
    XS[f"EW {grp}"] = book(w_vol[TK].where(pd.DataFrame(True, px.index, TK)[cols].reindex(columns=TK).fillna(False)))
print(pd.DataFrame({k: dict(sh_pre=sh(r[:SPLIT]), sh_post=sh(r[SPLIT:]), cagr=stats(r.dropna())["cagr"] * 100,
                            mdd=stats(r.dropna())["mdd"] * 100) for k, r in XS.items()}).T.to_string(float_format=f2))

# ---- D: seasonality ----
print("\n== D  seasonality (monthly excess returns) ==")
exm = ex[TK][ex.index.to_period("M") < ex.index[-1].to_period("M")]   # drop the current (partial) month
mx = (1 + exm).resample("ME").prod(min_count=1) - 1   # min_count: months before an ETF existed stay NaN, not 0
rows = []
for tk in TK:
    m = mx[tk].dropna()
    by = m.groupby(m.index.month)
    t = by.apply(tstat)
    h = len(m) // 2
    a, b = (s.groupby(s.index.month).mean() for s in (m.iloc[:h], m.iloc[h:]))
    d = exm[tk].dropna()
    dom = d.groupby(d.index.to_period("M")).cumcount()
    rem = d.groupby(d.index.to_period("M")).cumcount(ascending=False)
    tom = (dom < 3) | (rem == 0)
    rows.append(dict(tk=tk, cls=CLS[tk], sig_months=(t.abs() > 2).sum(), best=t.idxmax(), t_best=t.max(),
                     worst=t.idxmin(), t_worst=t.min(), half_corr=a.corr(b),
                     tom_bp=d[tom].mean() * 1e4, rest_bp=d[~tom].mean() * 1e4,
                     tom_t=(d[tom].mean() - d[~tom].mean()) / np.sqrt(d[tom].var() / tom.sum() + d[~tom].var() / (~tom).sum())))
D = pd.DataFrame(rows)
print(D.to_string(index=False, float_format=f2))
print(f"significant month cells: {D.sig_months.sum()}/{12 * len(TK)} (chance ~{0.046 * 12 * len(TK):.0f}); "
      f"mean half-corr {D.half_corr.mean():.2f}")

# ---- E: RSI(10) extremes ----
print("\n== E  RSI(10) extremes: 21d forward excess return (%), first signal per 21d ==")
rows = []
for tk in TK:
    c = px[tk].dropna()
    r = ind.rsi(c, 10)
    fwd = ((1 + ex[tk]).reindex(c.index).cumprod().shift(-21) / (1 + ex[tk]).reindex(c.index).cumprod() - 1) * 100
    row = dict(tk=tk, cls=CLS[tk], all=fwd.mean())
    for lab, hit in (("<30", r < 30), (">70", r > 70)):
        days = hit[hit].index
        keep, last = [], None
        for d in days:                                          # de-overlap: one signal per 21 sessions
            if last is None or c.index.get_loc(d) - c.index.get_loc(last) >= 21:
                keep.append(d)
                last = d
        s = fwd.reindex(keep).dropna()
        row.update({f"n{lab}": len(s), f"fwd{lab}": s.mean(), f"t{lab}": (s.mean() - fwd.mean()) / s.std() * np.sqrt(len(s))})
    rows.append(row)
E = pd.DataFrame(rows)
print(E.to_string(index=False, float_format=f2))

# ---- F: DD score timing ----
print("\n== F  DD score long/cash vs buy-hold (Sharpe), pre/post split ==")
cfg = Config().stock
rows = []
for tk in TK:
    c = px[tk].dropna()
    x = ind.independent(c, px.SPY, cfg)
    cs = cash.reindex(c.index)
    bh = c.pct_change().fillna(0)
    row = dict(tk=tk, cls=CLS[tk])
    for lab, sig in (("bh", None), ("iso", x.isortino > 0), ("own", x.dd_stock > 0)):
        r = bh if sig is None else run(c, cs, sig)[0]
        s = stats(r.iloc[260:])
        row.update({f"{lab}_pre": sh(r.iloc[260:][:SPLIT]), f"{lab}_post": sh(r[SPLIT:]), f"{lab}_mdd": s["mdd"] * 100})
    rows.append(row)
F = pd.DataFrame(rows)
print(F.to_string(index=False, float_format=f2))
print(F.groupby("cls")[[c for c in F.columns if c not in ("tk", "cls")]].mean().to_string(float_format=f2))

# ---- G: flagship-style DD rotation ----
print("\n== G  DD-score rotation: top 3 by score (green only, else T-bills), equal weight, weekly or month-end ==")
iso = pd.DataFrame({tk: ind.independent(px[tk].dropna(), px.SPY, cfg).isortino for tk in TK}).reindex(px.index)
own = pd.DataFrame({tk: ind.independent(px[tk].dropna(), px.SPY, cfg).dd_stock for tk in TK}).reindex(px.index)
hot = pd.DataFrame({tk: ind.rsi(px[tk].dropna(), 14) for tk in TK}).reindex(px.index) > 70


def rotate(score, freq, skip=None):
    s = score.where(score > 0)
    if skip is not None:
        s = s.where(~skip)                                      # flagship rule: no pick with RSI(14) > 70 at formation
    pick = (s.rank(axis=1, ascending=False) <= 3).astype(float)
    pick = pick.resample(freq).last().reindex(px.index, method="ffill")   # formed at the period's last close
    w = pick.shift(1) / 3                                       # held from the next session; empty slots in T-bills
    r = (w * ex[TK]).sum(axis=1) - w.diff().abs().sum(axis=1) * COST + cash
    return r.loc["2004-01-01":]


G = {f"{lab} {f} {'rsi<70' if k else 'all'}": rotate(sc, f, hot if k else None)
     for lab, sc in (("iso", iso), ("own", own)) for f in ("W-FRI", "ME") for k in (False, True)}
G["EW all inverse-vol (C)"] = XS["EW all"]
G["XS mom top3 (C)"] = XS["top3 all"]
G["60/40 SPY/IEF"] = B["60/40 SPY/IEF"]
print(pd.DataFrame({k: dict(sh_pre=sh(r[:SPLIT]), sh_post=sh(r[SPLIT:]), sh_x22=sh(r[SPLIT:][r[SPLIT:].index.year != 2022]),
                            cagr=stats(r.dropna())["cagr"] * 100, mdd=stats(r.dropna())["mdd"] * 100,
                            corr_spy=r.corr(ret.SPY)) for k, r in G.items()}).T.to_string(float_format=f2))
