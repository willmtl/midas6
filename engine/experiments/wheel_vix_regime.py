"""Batch 10 idea 16: hedge choice by where vol rises. Each month's first session buy a 30d 3% OTM QQQ put (x0.5 notional)
or a VIX call spread (~30d monthly, long ~1.1x forward / short ~1.6x forward) for the same dollars, on top of the final
QQQ wheel. Regime at entry from 10-session % change of VXN vs VIX: 'nasdaq faster' (VXN up more than VIX), 'both rise',
'not rising'. Tests always-QQQ, always-VIX and the two switches. VIX legs: forward from put-call parity on the chain,
marked at mid (intrinsic vs that forward when a quote is missing), sold at mid on the last session before expiry.
Usage: python -m engine.experiments.wheel_vix_regime"""
from pathlib import Path

import numpy as np
import pandas as pd

from engine import data
from engine.experiments import wheel_ideas_batch10b as B

VX = pd.concat(pd.read_parquet(p) for p in sorted(Path("engine/.cache/chain_eod/VIX").glob("*.parquet")))  # cache as is: no refetch
VX = {d: g for d, g in VX.groupby("date")}


def fwd(d, exp):
    g = VX.get(d)
    if g is None:
        return None
    g = g[(g.expiration == exp) & (g.bid > 0)]
    p = g.assign(m=(g.bid + g.ask) / 2).pivot_table(index="strike", columns="right", values="m").dropna()
    if p.empty or not {"C", "P"} <= set(p.columns):
        return None
    k = (p.C - p.P).abs().idxmin()
    return k + p.C[k] - p.P[k]


def vmark(d, k, exp):
    g = VX.get(d)
    if g is not None:
        q = g[(g.expiration == exp) & (g.strike == k) & (g.right == "C") & (g.bid > 0)]
        if len(q):
            return (q.bid.iloc[0] + q.ask.iloc[0]) / 2
    f = fwd(d, exp)
    return None if f is None else max(f - k, 0)


def vix_spread(d):
    g = VX.get(d)
    if g is None:
        return None
    exps = sorted(e for e in g.expiration.unique() if (e - d).days >= 15)
    if not exps:
        return None
    exp = min(exps, key=lambda e: abs((e - d).days - 30))
    f = fwd(d, exp)
    c = g[(g.expiration == exp) & (g.right == "C") & (g.bid > 0)]
    if f is None or c.empty:
        return None
    kl = c.strike.iloc[(c.strike - 1.1 * f).abs().argmin()]
    ks = c.strike.iloc[(c.strike - 1.6 * f).abs().argmin()]
    if ks <= kl:
        return None
    return exp, kl, ks, vmark(d, kl, exp) - vmark(d, ks, exp)


def vbook(trades, idx):
    tot = pd.Series(0.0, idx)
    for tr in trades:
        days = idx[(idx >= tr["d0"]) & (idx < tr["exp"])]
        v = pd.Series([(lambda a, b: None if a is None or b is None else a - b)(vmark(d, tr["kl"], tr["exp"]), vmark(d, tr["ks"], tr["exp"]))
                       for d in days], days, dtype=float).ffill()
        tot = tot.add((tr["q"] * 100 * (v - v.iloc[0])).reindex(idx).ffill().fillna(0))
    return tot


def main():
    B.BT = B.Backtest(B.dataclasses.replace(B.Config(), universe=("SPY", "QQQ", "TLT")), "2020-03-02")
    B.PICK = B.WH.pick = B.tied(lambda a, b: a if B.spread(a) <= B.spread(b) else b)
    B.BLK = B.WH.earnings_block(pd.DatetimeIndex(B.BT.sessions))
    B.WH.__dict__.update(choose10=B.choose10, early=B.early, size=B.size, offc=B.offc, TAG=B.TAG)
    print(f"{'run':44s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s}")
    e0, _ = B.run("base")
    idx = e0.index; S = B.BT.t["QQQ"].close
    vxn, vix = (data.fred(s).reindex(idx).ffill() for s in ("VXNCLS", "VIXCLS"))
    cn, cv = vxn.pct_change(10).shift(1), vix.pct_change(10).shift(1)   # to the prior close: VIX/VXN close at 16:15, entry at d's close
    reg = pd.Series(np.where(cn > np.maximum(cv, 0), "nasdaq faster", np.where((cn > 0) & (cv > 0), "both rise", "not rising")), idx)
    rows = []
    for m, ds in pd.Series(idx, idx).groupby([idx.year, idx.month]):
        d = ds.iloc[0]
        h, v = B.leg(d, "P", 0.97, 30, by="m"), vix_spread(d)
        if d <= idx[10] or h is None or v is None or B.mid(h) <= 0 or v[3] <= 0:
            continue
        q = 0.5 * e0[d] / (100 * S[d]); spend = q * B.mid(h) * 100
        rows.append(dict(d=d, reg=reg[d], spend=spend,
                         qq=dict(right="P", k=h.strike, exp=h.expiration, q=q, d0=d, d1=B.sess_after(h.expiration, 0)),
                         vv=dict(kl=v[1], ks=v[2], exp=v[0], q=spend / (v[3] * 100), d0=d)))
    for r in rows:                                    # payoff per $ debit, each hedge alone
        r["pq"] = B.book([r["qq"]], idx).iloc[-1] / r["spend"]
        r["pv"] = vbook([r["vv"]], idx).iloc[-1] / r["spend"]
    df = pd.DataFrame(rows)
    print(f"\n-- 16 per $ debit by regime at entry (n months {len(df)}, spend {df.spend.sum() / B.CAP / (len(idx) / 252) * 100:.2f}%/yr of start)")
    for c, g in df.groupby("reg"):
        print(f"    {c:14s} n {len(g):2d}  QQQ put {g.pq.mean():+.2f} (t {B.tstat(g.pq):+.2f})  VIX spread {g.pv.mean():+.2f} (t {B.tstat(g.pv):+.2f})"
              f"  VIX-QQQ {(g.pv - g.pq).mean():+.2f} (t {B.tstat(g.pv - g.pq):+.2f})")
    print(f"    {'all':14s} n {len(df):2d}  QQQ put {df.pq.mean():+.2f}  VIX spread {df.pv.mean():+.2f}  best month: QQQ {df.pq.max():+.2f} VIX {df.pv.max():+.2f}")
    for nm, pick in {"always QQQ put": lambda r: "qq", "always VIX spread": lambda r: "vv",
                     "nasdaq faster -> QQQ, else VIX": lambda r: "qq" if r["reg"] == "nasdaq faster" else "vv",
                     "nasdaq faster -> VIX, else QQQ": lambda r: "vv" if r["reg"] == "nasdaq faster" else "qq"}.items():
        qt = [r["qq"] for r in rows if pick(r) == "qq"]; vt = [r["vv"] for r in rows if pick(r) == "vv"]
        B.show(nm, B.eq_plus(e0, B.book(qt, idx) + vbook(vt, idx)), None, f"QQQ {len(qt)} VIX {len(vt)}")


if __name__ == "__main__":
    main()
