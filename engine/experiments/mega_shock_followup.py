"""Two follow-ups to mega_shock_qqq (a large Nasdaq-100 name closes >= 8% up/down), both standalone.
1. The stock itself: excess return over QQQ 1/5/10/20 sessions after its shock day, minus the stock's own average
   excess over all days (removes NVDA-style trend). Every name-day counts. Overlapping events: t is optimistic.
2. QQQ premium after the shock: sell the ~7-day ATM straddle at the shock day's close, hold to expiry
   (as reports/qqq_earn_straddle.py); P&L % spot at mid and at bid. Shock days vs control days with the same QQQ
   day move (+-0.5%), and VXN minus the next 21 sessions' realized vol.
  deck-stack exec backend -- python -m engine.experiments.mega_shock_followup"""
import dataclasses
import os

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.mega_shock_qqq import MOVE, fwd, returns

NS = (1, 5, 10, 20)


def tstat(x):
    x = x.dropna()
    return x.mean() / x.std() * len(x) ** .5 if len(x) > 2 else np.nan


def stock_test(q, r, earn, member=None):
    """member: name-days in the universe (shocks and each name's average excess count only there); None = all."""
    on = r.notna() if member is None else member.reindex_like(r).fillna(False).astype(bool)
    P = (1 + r.fillna(0)).cumprod()
    rows = []
    ex = {n: P.apply(lambda c: fwd(c, n)).sub(fwd(q, n), axis=0) for n in NS}
    base = {n: ex[n].where(on).mean() for n in NS}
    for k in r.columns:
        for d in r.index[(r[k].abs() >= MOVE) & on[k]]:
            rows.append(dict(date=d, tk=k, move=r.loc[d, k], earn=bool(earn.loc[d, k]),
                             **{f"x{n}": ex[n].loc[d, k] - base[n][k] for n in NS}))
    ev = pd.DataFrame(rows)
    print(f"\n1. stock excess vs QQQ after its own >= {MOVE:.0%} day, minus its average excess (%); name-days {len(ev)}")
    up, early = ev.move > 0, ev.date.dt.year <= 2022
    for name, m in [("up", up), ("down", ~up), ("up earnings", up & ev.earn), ("up no earnings", up & ~ev.earn),
                    ("down earnings", ~up & ev.earn), ("down no earnings", ~up & ~ev.earn),
                    ("up >= 15%", ev.move >= 0.15), ("down <= -15%", ev.move <= -0.15),
                    ("up -2022", up & early), ("up 2023+", up & ~early),
                    ("down -2022", ~up & early), ("down 2023+", ~up & ~early),
                    ("up earn -2022", up & ev.earn & early), ("up earn 2023+", up & ev.earn & ~early)]:
        s = ev[m]
        print(f"  {name:18s} n {len(s):3d}  " + "  ".join(f"x{n} {s[f'x{n}'].mean()*100:+5.2f} (t {tstat(s[f'x{n}']):+4.1f})" for n in NS))
    print("  placebo: earnings-day up moves of 4-8% (smaller beats)")
    for lo, hi in ((0.04, 0.08), (0.08, 1)):
        m = (r >= lo) & (r < hi) & earn & on
        x = pd.Series([ex[10].loc[d, k] - base[10][k] for k in r.columns for d in r.index[m[k]]])
        print(f"    {lo:.0%}-{hi:.0%}  n {len(x):3d}  x10 {x.mean()*100:+5.2f} (t {tstat(x):+4.1f})")
    ue = ev[up & ev.earn]
    g = ue.groupby("tk").x10.agg(["size", "mean"]).sort_values("size", ascending=False)
    print("  up earnings x10 by name: " + "  ".join(f"{k} {n} {m*100:+.1f}" for k, (n, m) in g.iterrows()))
    print("  leave-one-name-out x10 t: " + "  ".join(f"-{k} {tstat(ue[ue.tk != k].x10):+.1f}" for k in g.index[:6]))
    book(q, r, ue)
    return ev


def ex3(x):
    """CAGR with the 3 best calendar months removed."""
    m = (1 + x).groupby(x.index.to_period("M")).prod()
    x = x[~x.index.to_period("M").isin(m.nlargest(3).index)]
    return (1 + x).prod() ** (252 / len(x)) - 1


def book(q, r, ev, hold=10):
    """Buy each up-earnings shock at its close, hold `hold` sessions, equal weight across open names, cash when none."""
    pos = pd.DataFrame(0.0, index=r.index, columns=r.columns)
    for _, e in ev.iterrows():
        i = r.index.get_loc(e.date)
        pos.iloc[i + 1:i + 1 + hold, pos.columns.get_loc(e.tk)] = 1
    n = pos.sum(axis=1)
    raw = (pos * r.fillna(0)).sum(axis=1) / n.where(n > 0)
    qr = q.pct_change()
    for name, ret in (("long", raw), ("long - QQQ", raw - qr)):
        ret = ret.fillna(0)
        for lab, x in (("all", ret), ("-2022", ret[:"2022"]), ("2023+", ret["2023":])):
            eq = (1 + x).cumprod()
            print(f"  book {name:10s} {lab:8s} CAGR {(eq.iloc[-1] ** (252 / len(x)) - 1)*100:6.1f}%  Sharpe {x.mean() / x.std() * 252 ** .5:5.2f}"
                  f"  DD {(eq / eq.cummax().clip(lower=1) - 1).min()*100:6.1f}%  in market {(n.loc[x.index] > 0).mean()*100:3.0f}%"
                  f"  Omega {x[x > 0].sum() / -x[x < 0].sum():4.2f}  ex-best-3m CAGR {ex3(x)*100:6.1f}%")
    x = qr.dropna()
    print(f"  QQQ B&H            CAGR {((1 + x).prod() ** (252 / len(x)) - 1)*100:6.1f}%  Sharpe {x.mean() / x.std() * 252 ** .5:5.2f}")


def straddles():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    t, rows = bt.t["QQQ"], []
    for d in bt.sessions:
        c, p = t.surface(d, "C", bt.rate[d]), t.surface(d, "P", bt.rate[d])
        if c is None or p is None or c.empty or p.empty or d not in t.close.index:
            continue
        S = t.close[d]
        ex = c.expiration.iloc[(c.dte - 7).abs().argmin()]
        if abs((ex - d).days - 7) > 3:
            continue
        cc, pp = c[c.expiration == ex], p[p.expiration == ex]
        k = cc.strike.iloc[(cc.strike - S).abs().argmin()]
        a, b = cc[cc.strike == k], pp[pp.strike == k]
        later = t.close.index[t.close.index <= ex]
        if b.empty or later[-1] <= d or ex > t.close.index[-1]:   # expiry past the data: not settled
            continue
        mv = abs(t.close[later[-1]] - k)
        mid = (a.bid.iloc[0] + a.ask.iloc[0] + b.bid.iloc[0] + b.ask.iloc[0]) / 2
        rows.append(dict(date=d, iv=a.iv.iloc[0], short_mid=(mid - mv) / S * 100,
                         short_bid=(a.bid.iloc[0] + b.bid.iloc[0] - mv) / S * 100))
    return pd.DataFrame(rows).set_index("date")


def premium_test(q, r):
    qr = q.pct_change()
    vxn = data.fred("VXNCLS").squeeze().reindex(q.index).ffill()
    st = straddles().join(pd.DataFrame({"d0": qr, "vrp": vxn - qr[::-1].rolling(21).std()[::-1].shift(-1) * np.sqrt(252) * 100}))
    shock = (r.abs() >= MOVE).any(axis=1)
    up, dn = (r >= MOVE).any(axis=1), (r <= -MOVE).any(axis=1)
    pool = st[~shock.reindex(st.index, fill_value=False)]
    print(f"\n2. short QQQ ~7d ATM straddle at shock close, % spot (control = same QQQ day move); days {len(st)}")
    print(f"  {'all days':18s} n {len(st):4d}  mid {st.short_mid.mean():+5.2f}  bid {st.short_bid.mean():+5.2f}  vrp {st.vrp.mean():+5.1f}")
    for name, m in [("shock", shock), ("up shock", up & ~dn), ("down shock", dn & ~up)]:
        for era, e in [("", st.index.year > 0), (" 2020-22", st.index.year <= 2022), (" 2023+", st.index.year >= 2023)]:
            s = st[m.reindex(st.index, fill_value=False) & e]
            c = pd.DataFrame([pool[(pool.d0 - d0).abs() <= 0.005][["short_mid", "short_bid", "vrp"]].mean() for d0 in s.d0]).mean()
            dx = s.short_mid.values - np.array([pool[(pool.d0 - d0).abs() <= 0.005].short_mid.mean() for d0 in s.d0])
            print(f"  {name + era:18s} n {len(s):4d}  mid {s.short_mid.mean():+5.2f} ({c.short_mid:+5.2f})  "
                  f"bid {s.short_bid.mean():+5.2f} ({c.short_bid:+5.2f})  t mid-ctrl {tstat(pd.Series(dx)):+4.1f}  "
                  f"win {(s.short_mid > 0).mean()*100:3.0f}%  worst {s.short_mid.min():+5.2f}  vrp {s.vrp.mean():+5.1f} ({c.vrp:+5.1f})")


def main():
    q, r, earn = returns()
    stock_test(q, r, earn)
    if not os.environ.get("SKIP2"):
        premium_test(q, r)


if __name__ == "__main__":
    main()
