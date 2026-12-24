"""Explore the Sharpe-3 lead "p4 + .5 earnings yield" further (2026-12-24), report engine/reports/ey_explore.md.
Same loader as sharpe3_factors.py (DB candles incl. delisted, EDGAR fundamentals, repaired_avail_dates, as-traded price).
Tests: (1) borrow cost on the short leg (GC .5%/yr, hard-to-borrow 3-5%/yr) x turnover cost 5/10/20 bp;
(2) long-only and long-minus-universe versions, k plateau 0..1; (3) other value measures (FCF yield, EBIT/EV, book/price, composite)
and stricter report lags (+30 / +60 days on top of the repaired avail date); (4) stability: rolling 12-month gain vs p4, by year,
tails without the 10 best days / top 5 months, two window splits (track: IS 2020-03..2022 / OOS 2023+; alt: IS ..2023 / OOS 2024+).
Run: deck-stack exec backend -- timeout 1500 python ey_explore.py"""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
import price_basis
from pit_fundamentals import repaired_avail_dates

q = lambda s: pd.read_sql(s, connection)
px = q("select ticker, date, close, volume from core_candle where date >= '2018-12-01'")
px["date"] = pd.to_datetime(px["date"])
C = px.pivot(index="date", columns="ticker", values="close")
C = C[C.notna().sum(1) > 500]  # trading days only: crypto weekend rows put month-end snapshots on 1-ticker days and zero Monday returns
DV = (C * px.pivot(index="date", columns="ticker", values="volume").reindex(C.index)).rolling(60, min_periods=40).median()
R = C.pct_change(fill_method=None).clip(-.5, .5)
fr = q("select ticker, avail_date, period_end, net_income, operating_income, free_cash_flow, total_equity, total_debt, "
       "cash_and_equivalents, shares_outstanding from core_financialreport where avail_date >= '2018-01-01'")
fr["avail_date"] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in fr.groupby("ticker")])
fr = fr.sort_values(["ticker", "period_end"])
g = fr.groupby("ticker")
for a, b in (("net_income", "ni4"), ("operating_income", "oi4"), ("free_cash_flow", "fcf4")):
    fr[b] = g[a].transform(lambda s: s.rolling(4, min_periods=4).sum())
fr = fr.sort_values(["avail_date", "period_end"])
SPL = price_basis.load_splits()
rebal = C.loc["2020-01-31":].resample("ME").last().index
rebal = [C.index[C.index <= d][-1] for d in rebal]

SNAP = {0: [], 30: [], 60: []}   # extra report lag in days -> [(date, signals, dollar volume)]
for d in rebal:
    p = C.loc[d]
    uni = DV.loc[d][(p > 5)].dropna().nlargest(1000).index
    p_at = price_basis.as_traded_close(p[uni].to_frame(d).T, SPL).iloc[0]
    for lag in SNAP:
        f = fr[fr["avail_date"] + pd.Timedelta(days=lag) < d].groupby("ticker").tail(1).set_index("ticker").reindex(uni)
        mcap = p_at * f["shares_outstanding"]
        ev = mcap + f["total_debt"].fillna(0) - f["cash_and_equivalents"].fillna(0)
        sig = pd.DataFrame({"earnings yield": f["ni4"] / mcap, "FCF yield": f["fcf4"] / mcap,
                            "EBIT/EV": (f["oi4"] / ev).where(ev > 0), "book/price": f["total_equity"] / mcap}, index=uni)
        sig = sig.replace([np.inf, -np.inf], np.nan)
        sig["value composite"] = sig.rank(pct=True).mean(1, skipna=False)
        SNAP[lag].append((d, sig, DV.loc[d][uni]))


def book(measure="earnings yield", leg="long/short", lag=0, bp=10, gc=0., htb=0., htb_all=False, fee=None):
    """Quintile book, monthly. bp = cost per side on turnover; gc = borrow %/yr on all shorts;
    htb = borrow %/yr on hard-to-borrow shorts (bottom third of the universe by dollar volume, or every short if htb_all)."""
    ws, hs = [], []
    for d, sig, dv in SNAP[lag]:
        s = sig[measure].dropna()
        lo, hi = s.quantile(.2), s.quantile(.8)
        w_ = pd.Series(0., index=s.index)
        w_[s >= hi] = 1 / (s >= hi).sum()
        if leg == "long/short":
            w_[s <= lo] = -1 / (s <= lo).sum()
        if leg == "long minus universe":
            w_ -= 1 / max(len(s), 1)
        h = pd.Series(1. if htb_all else 0., index=s.index)
        if not htb_all:
            h[dv[s.index] <= dv.quantile(1 / 3)] = 1.
        ws.append(w_.rename(d)); hs.append(h.rename(d))
    f_ = lambda L: pd.concat(L, axis=1).T.fillna(0).reindex(C.index).ffill().shift().fillna(0).loc["2020-02-01":]
    Wt, Ht = f_(ws), f_(hs)
    turn = Wt.diff().abs().sum(1)
    short = (-Wt.clip(upper=0))
    borrow = short.sum(1) * gc / 100 / 252 + (short * Ht).sum(1) * max(htb - gc, 0) / 100 / 252
    if fee is not None:  # real IBorrowDesk fee (annual %, date x ticker); shorts without a fee pay gc
        borrow = (short * fee.reindex(index=short.index, columns=short.columns).fillna(gc)).sum(1) / 100 / 252
    return (Wt * R.reindex(Wt.index)[Wt.columns].fillna(0)).sum(1) - turn * bp / 1e4 - borrow, (short * Ht).sum(1).mean()


CE, RE = C, R
src2 = open("sharpe3.py").read().split("# round 5")[0]
exec(compile(src2, "sharpe3.py", "exec"))
C, R = CE, RE
sr = lambda x: x.mean() / x.std() * 252 ** .5
SPLITS = {"track": (slice("2020-03-03", "2022"), slice("2023", None)), "alt": (slice("2020-03-03", "2023"), slice("2024", None))}
I = SPLITS["track"][0]
ex10 = lambda x: sr(x.drop(x.nlargest(10).index))
st3 = lambda x: f"{((1 + x).prod() ** (252 / len(x)) - 1) * 100:.1f} / {sr(x):.2f} / {((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100:.1f}"
pd.set_option("display.width", 250)


BASE, _ = book()
SC = .1 / (BASE.reindex(w.index).fillna(0)[I].std() * 252 ** .5)


def row(lab, x, base=None, k=.5, scale=None):
    base = p4 if base is None else base
    x = x.reindex(w.index).fillna(0)
    z = x * (scale if scale else .1 / (x[I].std() * 252 ** .5))
    b = base + k * z
    out = dict(case=lab, k=k, f_IS=round(sr(z[I]), 2), f_OOS=round(sr(z[SPLITS["track"][1]]), 2), corr=round(z.corr(base), 2))
    for nm, (i, o) in SPLITS.items():
        out[f"{nm}_IS"], out[f"{nm}_OOS"], out[f"{nm}_OOSex10"] = round(sr(b[i]), 2), round(sr(b[o]), 2), round(ex10(b[o]), 2)
    return out, z


print(f"p4 alone: track IS {sr(p4[I]):.2f} OOS {sr(p4['2023':]):.2f} ex10 {ex10(p4['2023':]):.2f} | alt IS {sr(p4[:'2023']['2020-03-03':]):.2f} "
      f"OOS {sr(p4['2024':]):.2f} ex10 {ex10(p4['2024':]):.2f}")
print(f"stack alone: track OOS {sr(w['2023':]):.2f} alt OOS {sr(w['2024':]):.2f}")

print("\n== 1. costs (quintile L/S, top 1000, monthly, k .5; scale fixed from the 10 bp no-borrow book) ==")
rows = []
for bp in (5, 10, 20):
    for lab, kw in (("no borrow", {}), ("GC .5%", dict(gc=.5)), ("GC .5% + HTB 3% (illiquid third)", dict(gc=.5, htb=3)),
                    ("GC .5% + HTB 5% (illiquid third)", dict(gc=.5, htb=5)), ("all shorts 3%", dict(gc=3)), ("all shorts 5%", dict(gc=5))):
        x, hfrac = book(bp=bp, **kw)
        r, _ = row(f"{bp} bp, {lab}", x, scale=SC)
        r["htb_share_of_short"] = round(hfrac, 2)
        rows.append(r)
        if bp == 10:
            rows.append(row(f"{bp} bp, {lab} [stack]", x, base=w, scale=SC)[0])
print(pd.DataFrame(rows).to_string(index=False))
x0, _ = book(bp=0); x1, _ = book(bp=1)
print(f"turnover per year (sum |dw|, gross 2): {(x0 - x1)['2020-03-03':].sum() * 1e4 / ((x0.index[-1] - pd.Timestamp('2020-03-03')).days / 365.25):.1f}")

print("\n== 2. legs and k plateau (10 bp, GC .5% on shorts) ==")
rows = []
LEGS = {}
for leg in ("long/short", "long only", "long minus universe"):
    LEGS[leg], _ = book(leg=leg, gc=.5)
    for k in (0, .1, .25, .4, .5, .6, .75, 1.):
        rows.append(row(f"{leg}", LEGS[leg], k=k)[0])
        if k in (.5,):
            rows.append(row(f"{leg} [stack]", LEGS[leg], base=w, k=k)[0])
print(pd.DataFrame(rows).to_string(index=False))

print("\n== 3. value measures and report lag (L/S, 10 bp, GC .5%) ==")
rows = []
for m in ("earnings yield", "FCF yield", "EBIT/EV", "book/price", "value composite"):
    for lag in (0, 30, 60):
        x, _ = book(measure=m, lag=lag, gc=.5)
        for k in (.25, .5, 1.):
            rows.append(row(f"{m}, lag +{lag}d", x, k=k)[0])
print(pd.DataFrame(rows).to_string(index=False))
cov = pd.DataFrame({m: [SNAP[0][j][1][m].notna().mean() for j in (0, len(SNAP[0]) // 2, -1)] for m in SNAP[0][0][1]}, index=["first", "mid", "last"])
print("signal coverage of top-1000 universe:\n", cov.round(2).to_string())

print("\n== 4. stability of p4 + .5 EY (L/S, 10 bp, GC .5% + HTB 5% illiquid third) ==")
x, _ = book(gc=.5, htb=5)
_, z = row("", x, scale=SC)
b = p4 + .5 * z
d = (b - p4)["2020-03-03":]
rb = (b.rolling(252).mean() / b.rolling(252).std() - p4.rolling(252).mean() / p4.rolling(252).std()) * 252 ** .5
rb = rb["2021-03-01":]
print(f"rolling 12m Sharpe gain vs p4: share > 0 {(rb > 0).mean():.2f}, median {rb.median():.2f}, 10th pct {rb.quantile(.1):.2f}, worst {rb.min():.2f} at {rb.idxmin().date()}")
for nm, s in (("2021-03..2022", rb[:'2022']), ("2023", rb['2023']), ("2024", rb['2024']), ("2025", rb['2025']), ("2026", rb['2026'])):
    print(f"  {nm}: share > 0 {(s > 0).mean():.2f} median {s.median():.2f}")
print("by year Sharpe p4 -> p4 + .5:", {y: (round(sr(p4[str(y)]), 2), round(sr(b[str(y)]), 2)) for y in range(2020, 2027)})
m = d.resample("ME").sum()
for nm, s in (("all", m), ("track IS", m[:'2022']), ("track OOS", m['2023':]), ("alt IS", m[:'2023']), ("alt OOS", m['2024':])):
    srt = s.sort_values()
    print(f"monthly gain (pp) {nm}: n {len(s)} sum {s.sum() * 100:.1f} median {s.median() * 100:.2f} pos {(s > 0).mean():.2f} "
          f"without top 5 {srt.iloc[:-5].sum() * 100:.1f} without top 10% {srt.iloc[:-max(1, len(s) // 10)].sum() * 100:.1f} worst 5 {srt.iloc[:5].sum() * 100:.1f}")
for nm, o in (("track OOS", slice("2023", None)), ("alt OOS", slice("2024", None))):
    top5 = b[o].resample("ME").sum().nlargest(5).index.to_period("M")
    keep = ~b[o].index.to_period("M").isin(top5)
    top5p = p4[o].resample("ME").sum().nlargest(5).index.to_period("M")
    keepp = ~p4[o].index.to_period("M").isin(top5p)
    print(f"{nm}: p4 {st3(p4[o])} ex10 {ex10(p4[o]):.2f} ex top5 months {sr(p4[o][keepp]):.2f} | p4 + .5 {st3(b[o])} ex10 {ex10(b[o]):.2f} ex top5 months {sr(b[o][keep]):.2f}")
sb = w + .5 * z
for nm, o in (("track OOS", slice("2023", None)), ("alt OOS", slice("2024", None))):
    print(f"stack {nm}: {st3(w[o])} -> + .5 EY {st3(sb[o])}, ex10 {ex10(w[o]):.2f} -> {ex10(sb[o]):.2f}")
