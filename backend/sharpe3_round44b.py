"""Sharpe-3 round 44b: robustness of the ATM-offering short sleeve (fee >= 10%) on the turbulence-gated four-signal portfolio + .5 EY.
Extra cost per side, one-day-later entry, dropping the best events, weight neighbours, year split. Events from _<atm|aud>_events_<raw|SPY-hedged>.parquet (aud = auditor-resignation shorts)."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
p4 = pd.read_csv("_p4.csv", index_col=0, parse_dates=True).iloc[:, 0]
sr = lambda x: x.mean() / x.std() * 252 ** .5
nb = lambda x: sr(x.drop(x.nlargest(10).index))
I, O = slice("2020-03-03", "2022"), slice("2023", None)
E = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "TLT", "GLD"]
px = pd.read_sql(f"select ticker, date, close from core_candle where date >= '2018-01-01' and ticker in {tuple(E)}", connection)
R = px.pivot(index="date", columns="ticker", values="close").pipe(lambda c: c.set_axis(pd.to_datetime(c.index))).sort_index().pct_change(fill_method=None).dropna()
t = pd.Series({dd: (lambda x, h: float((x - h.mean()) @ np.linalg.pinv(h.cov()) @ (x - h.mean())))(R.iloc[i], R.iloc[i - 252:i]) for i, dd in enumerate(R.index) if i >= 252})
hot = (t > t.rolling(252, min_periods=126).quantile(.9)).shift(1).reindex(p4.index).fillna(False).astype(bool)
ey = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True)["earnings yield"].reindex(p4.index).fillna(0)
z = ey * .1 / (ey[I].std() * 252 ** .5)
base = p4.where(~hot, p4 * .5) + .5 * z


def sleeve(ev, extra=0.0, lag=0):
    L = []
    for c in ev:
        y = ev[c].dropna().iloc[lag:].copy()
        if len(y) < 2:
            continue
        y.iloc[0] -= extra + (.0025 if lag else 0)
        y.iloc[-1] -= extra
        L.append(y)
    tot = pd.concat(L, axis=1).sum(axis=1)
    cnt = pd.concat([x.notna() for x in L], axis=1).sum(axis=1)
    tot = tot.reindex(pd.bdate_range(tot.index.min(), tot.index.max())).fillna(0)
    x = (tot / cnt.reindex(tot.index).fillna(0).mean()).reindex(p4.index).fillna(0)
    return x * .1 / (x[I].std() * 252 ** .5)


def show(nm, x, w=None):
    ws = {v: sr((base + v * x)[I]) for v in np.arange(.1, 1.01, .1)}
    w = w or max(ws, key=ws.get)
    b = base + w * x
    print(f"{nm:44} alone IS {sr(x[I]):5.2f} OOS {sr(x[O]):5.2f} | w {w:.1f}: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}", flush=True)
    return b


for f, k in [(f, k) for f in os.environ.get("SETS", "atm,aud,atm+aud").split(",") for k in os.environ.get("KINDS", "raw,SPY-hedged").split(",")]:   # atm+aud: both event sets in one equal-notional sleeve
    ev = pd.concat([pd.read_parquet(f"_{g}_events_{k}.parquet") for g in f.split("+")], axis=1)
    ev.columns = range(ev.shape[1])
    ev.index = pd.to_datetime(ev.index)
    tr = ev.sum()
    d0 = ev.apply(lambda s: s.first_valid_index())
    print(f"\n== {f} {k}: events {ev.shape[1]} (IS {(d0 < '2023').sum()}, OOS {(d0 >= '2023').sum()}); event return median {tr.median():.2%} mean {tr.mean():.2%} "
          f"win {(tr > 0).mean():.0%} worst 5% {tr.quantile(.05):.1%} best 5% {tr.quantile(.95):.1%}; active per day median {ev.notna().sum(1).median():.0f}")
    x = sleeve(ev); show("base", x)
    for w in (.3, .5, .7, 1.0):
        show(f"  fixed w {w}", x, w)
    for c in (.0025, .0075):
        show(f"  extra cost {c * 1e4:.0f} bp a side", sleeve(ev, c))
    show("  enter one session later", sleeve(ev, lag=1))
    show("  drop 10 best events", sleeve(ev.drop(columns=tr.nlargest(10).index)))
    show("  drop best 5% events", sleeve(ev.drop(columns=tr[tr >= tr.quantile(.95)].index)))
    show("  drop 10 worst events", sleeve(ev.drop(columns=tr.nsmallest(10).index)))
    b = base + .5 * x
    print("  w .5 by year: ", {y: round(sr(g), 2) for y, g in b.groupby(b.index.year)}, " reference:", {y: round(sr(g), 2) for y, g in base.groupby(base.index.year)})
