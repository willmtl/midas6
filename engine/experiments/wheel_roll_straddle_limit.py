"""Three checks on the final QQQ wheel (2020-03 to 2026-12, baseline call as in wheel_ideas3.py):
  strike  each +roll: at the replacement put's fill session and its expiry, the fresh 0.20-delta strike vs the rolled
          put's strike (nearest listed); per-contract P&L = mid premium - intrinsic at expiry, per $ of strike.
  straddle  wide QQQ day (range / prior close in the top decile / quintile of the trailing 252): buy the ATM straddle at
          that close's ask (nearest expiry >= 2 DTE, and ~7 DTE), sell at the next close's bid. Control: other days in
          the same ATM-IV decile (IV-matched).
  limit   wheel put sales on days with 5-minute chains: limit at mid (+ a share of the spread) placed at 15:40 on the
          0.20-delta strike, resting to 16:00; filled when a later mark's bid >= limit (quote-through proxy: no trade
          data), cancelled once the strike's delta leaves 0.10-0.30.
  deck-stack exec backend -- python -m engine.experiments.wheel_roll_straddle_limit [strike|straddle|limit]"""
import dataclasses
import os
import sys

import numpy as np
import pandas as pd

from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

HALVES = (("2020-22", "2020", "2022"), ("2023+", "2023", "2026"))


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 1 else np.nan


def row(name, x):
    x = pd.Series(x, dtype=float).dropna()
    return f"{name:34s} n {len(x):4d} mean {x.mean() * 100:7.3f}% median {x.median() * 100:7.3f}% t {tstat(x):6.2f} hit {(x > 0).mean() * 100:5.1f}%"


def final_wheel(bt):
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
    print("baseline", {k: round(v, 4) for k, v in WH.stats(e).items()}, flush=True)
    return log


def strike_test(bt, log):
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    sess = pd.DatetimeIndex([d for d in bt.sessions if d in S.index])
    out, last = [], None
    for j, l in enumerate(log):
        if l[1] == "sold P":
            last = l
        if l[1] != "rolled" or last is None or j + 1 >= len(log) or log[j + 1][1] != "sold P":
            continue
        f, k1, _, E = log[j + 1][0], log[j + 1][2], log[j + 1][3], log[j + 1][4]
        k0 = last[2]
        if pd.Timestamp(E) > sess[-1]:                    # expiry past the data end: no settlement price
            continue
        s = t.surface(f, "P", bt.rate[f])
        g = s[s.expiration == E] if s is not None else []
        if not len(g):
            continue
        r0, r1 = g.iloc[(g.strike - k0).abs().argmin()], g.iloc[(g.strike - k1).abs().argmin()]
        xs = sess[min(np.searchsorted(sess, E, side="right") - 1, len(sess) - 1)]
        se = S[xs]
        pnl = lambda r: ((r.bid + r.ask) / 2 - max(r.strike - se, 0)) / r.strike
        out.append(dict(f=f, k0=r0.strike, k1=r1.strike, d0=abs(r0.delta), d1=abs(r1.delta), fresh=pnl(r1), orig=pnl(r0),
                        prem_f=(r1.bid + r1.ask) / 2 / r1.strike, prem_o=(r0.bid + r0.ask) / 2 / r0.strike,
                        itm_f=se < r1.strike, itm_o=se < r0.strike))
    df = pd.DataFrame(out)
    df["diff"] = df.fresh - df.orig
    df["kind"] = np.where(df.k1 > df.k0, "higher", np.where(df.k1 < df.k0, "lower", "same"))
    print(f"\nrolls matched {len(df)}: fresh strike higher {sum(df.kind == 'higher')}, lower {sum(df.kind == 'lower')}, same {sum(df.kind == 'same')}")
    print(f"mean |delta| fresh {df.d1.mean():.3f} original {df.d0.mean():.3f}; premium/strike fresh {df.prem_f.mean() * 100:.3f}% original {df.prem_o.mean() * 100:.3f}%; "
          f"assigned fresh {df.itm_f.sum()} original {df.itm_o.sum()}")
    for name, g in [("all", df)] + [(k, g) for k, g in df.groupby("kind")] + [(h, df[(df.f >= a) & (df.f <= b + "-12-31")]) for h, a, b in HALVES]:
        print(f"-- {name}")
        print(row("  fresh 0.20-delta strike", g.fresh)); print(row("  original strike", g.orig)); print(row("  fresh - original", g["diff"]))
    return df


def straddle_test(bt):
    t, b = bt.t["QQQ"], bt.t["QQQ"].bars
    rng = (b.high - b.low) / b.close.shift()
    pct = rng.rolling(253).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)     # today's rank vs the prior 252 days
    sess = list(bt.sessions)
    rows = []
    for i, d in enumerate(sess[:-1]):
        n = sess[i + 1]                                   # the next session, not the next one with a chain
        if d not in t.chain or n not in t.chain:
            continue
        c, p = t.surface(d, "C", bt.rate[d]), t.surface(d, "P", bt.rate[d])
        if c is None or p is None:
            continue
        S = t.close[d]
        for tag, want in (("near", None), ("7d", 7)):
            exps = sorted(set(c.dte[c.dte >= 2]) & set(p.dte[p.dte >= 2]))
            if not exps:
                continue
            dte = exps[0] if want is None else min(exps, key=lambda x: abs(x - want))
            if want and abs(dte - want) > 3:
                continue
            cc, pp = c[c.dte == dte], p[p.dte == dte]
            ks = sorted(set(cc.strike) & set(pp.strike))
            if not ks:
                continue
            k = min(ks, key=lambda x: abs(x - S))
            rc, rp = cc[cc.strike == k].iloc[0], pp[pp.strike == k].iloc[0]
            qc, qp = t.quote(n, "C", k, rc.expiration), t.quote(n, "P", k, rp.expiration)
            if qc is None or qp is None:
                continue
            cost = rc.ask + rp.ask
            rows.append(dict(d=d, tag=tag, dte=dte, iv=(rc.iv + rp.iv) / 2, ret=(qc[0] + qp[0]) / cost - 1,
                             midret=((qc[0] + qc[1] + qp[0] + qp[1]) / 2) / ((rc.bid + rc.ask + rp.bid + rp.ask) / 2) - 1,
                             spread=(rc.ask - rc.bid + rp.ask - rp.bid) / cost, pct=pct.get(d, np.nan),
                             nxt=abs(t.close[n] / S - 1), be=cost / S))
    df = pd.DataFrame(rows).dropna(subset=["pct"])
    for tag, g in df.groupby("tag", sort=False):
        g = g.assign(ivd=pd.qcut(g.iv, 10, labels=False, duplicates="drop"))
        print(f"\n== straddle {tag}: {len(g)} days, mean DTE {g.dte.mean():.1f}, mean round-trip spread {g.spread.mean() * 100:.1f}% of cost")
        for name, th in (("top decile", 0.9), ("top quintile", 0.8)):
            w = g.pct >= th
            ctrl = []                                       # control mean per IV decile, weighted by the wide days in it
            for _, h in g[w].groupby("ivd"):
                c = g[~w & (g.ivd == h.ivd.iloc[0])]
                ctrl.append((len(h), c.ret.mean(), c.midret.mean(), c.nxt.mean(), c.be.mean()))
            cw = np.array(ctrl)
            m = lambda col: (cw[:, 0] * cw[:, col]).sum() / cw[:, 0].sum()
            print(f"-- wide = {name}")
            print(row("  wide: ask in, bid out", g[w].ret)); print(row("  all non-wide", g[~w].ret))
            print(f"  IV-matched control: ask/bid {m(1) * 100:7.3f}%  mid/mid {m(2) * 100:7.3f}% (wide mid/mid {g[w].midret.mean() * 100:.3f}%)")
            print(f"  next |move| wide {g[w].nxt.mean() * 100:.2f}% vs IV-matched {m(3) * 100:.2f}%; straddle cost/spot wide {g[w].be.mean() * 100:.2f}% vs {m(4) * 100:.2f}%")
            dif = [g[w & (g.ivd == q)].ret.mean() - g[~w & (g.ivd == q)].ret.mean() for q in sorted(g[w].ivd.unique())]
            print(f"  wide - control by IV decile: " + " ".join(f"{x * 100:.1f}" for x in dif))
            for h, a, b in HALVES:
                hh = g[(g.d >= a) & (g.d <= b + "-12-31")]
                print(row(f"  {h} wide", hh[hh.pct >= th].ret), "|", f"non-wide {hh[hh.pct < th].ret.mean() * 100:.3f}%")
    return df


def limit_test(bt, log, offs=(0.0, 0.25, 0.5)):
    sales = [l for l in log if l[1] == "sold P"]
    rate = bt.rate
    res = []
    for f, _, k_bt, _, E in sales:
        fn = data.ROOT / "chain5m" / "QQQ" / f"{f:%Y%m%d}_{pd.Timestamp(E):%Y%m%d}.parquet"
        bn = data.ROOT / "bars5m" / "QQQ" / f"{f:%Y-%m-%d}.parquet"
        if not fn.exists() or not bn.exists():
            continue
        c, b = pd.read_parquet(fn), pd.read_parquet(bn)
        c = c[(c.right == "P") & (c.bid > 0) & (c.ask >= c.bid)]
        c["hm"] = c.timestamp.dt.strftime("%H:%M")
        spot = {(ts + pd.Timedelta(minutes=5)).strftime("%H:%M"): px for ts, px in b.close.items()}   # spot at a mark = close of the bar ending there
        marks = [m for m in ("15:40", "15:45", "15:50", "15:55", "16:00") if m in spot and (c.hm == m).any()]
        if not marks or marks[0] != "15:40":
            continue
        T0 = ((pd.Timestamp(E) + pd.Timedelta(hours=16)) - (f + pd.Timedelta(hours=16))).total_seconds() / vol.YEAR_SECONDS
        r = rate.get(f, 0)

        def snap(m):
            g = c[c.hm == m].copy()
            T = T0 + (16 * 60 - int(m[:2]) * 60 - int(m[3:])) / (365 * 24 * 60)
            mid = (g.bid + g.ask) / 2
            g["iv"] = vol.implied_vol(mid, spot[m], g.strike, T, "P", r)
            g["delta"] = np.abs(vol.bs_delta(spot[m], g.strike, T, g["iv"].fillna(0.3), "P", r))
            return g.dropna(subset=["iv"]).set_index("strike")

        g0 = snap("15:40")
        g0 = g0[(g0.ask - g0.bid) <= 0.10 * (g0.bid + g0.ask) / 2 + 0.05]          # runner liquidity rule
        g0 = g0[(g0.delta - 0.20).abs() <= 0.1]
        if g0.empty:
            continue
        k = (g0.delta - 0.20).abs().idxmin(); q0 = g0.loc[k]
        mid0 = (q0.bid + q0.ask) / 2
        later = [snap(m) for m in marks[1:]]
        mid_end = next(((x.loc[k].bid + x.loc[k].ask) / 2 for x in reversed(later) if k in x.index), np.nan)
        for o in offs:
            lim = mid0 + o * (q0.ask - q0.bid)
            fill, why = np.nan, "missed"
            if o == 0:                                    # the runner's at-mid order is assumed filled at once
                fill, why = lim, "at once"
            for x in later:
                if np.isfinite(fill):
                    break
                if k not in x.index:                      # strike missing at this mark only: keep watching
                    continue
                if not 0.10 <= x.loc[k].delta <= 0.30:
                    why = "cancelled"; break
                if x.loc[k].bid >= lim:
                    fill, why = lim, "filled"
            res.append(dict(f=f, off=o, k=k, mid0=mid0, mid_end=mid_end, fill=fill, why=why, spr=q0.ask - q0.bid,
                            fill_qt=lim if any(k in x.index and x.loc[k].bid >= lim for x in later) else np.nan))
    df = pd.DataFrame(res)
    if df.empty:
        return df
    n = df.f.nunique()
    print(f"\n== entry limit: {n} put sales with 15:40-16:00 5-min chains (of {len(sales)}); mean 15:40 spread ${df[df.off == 0].spr.mean():.3f}, "
          f"mean mid ${df[df.off == 0].mid0.mean():.2f}")
    print(f"  mid moved 15:40 -> 16:00 (same strike): mean ${(df[df.off == 0].mid_end - df[df.off == 0].mid0).mean():+.4f}, "
          f"{((df[df.off == 0].mid_end - df[df.off == 0].mid0) / df[df.off == 0].mid0).mean() * 100:+.2f}% of premium")
    a = df[df.off == 0]
    print(f"  at-mid limit, strict quote-through (bid later >= 15:40 mid): fills {a.fill_qt.notna().mean() * 100:.1f}%")
    for o, g in df[df.off > 0].groupby("off"):
        fl = g[g.why == "filled"]
        print(f"  limit mid + {o:.2f} x spread: filled {len(fl)} ({len(fl) / len(g) * 100:.1f}%), cancelled (delta out of band) {sum(g.why == 'cancelled')}, missed {sum(g.why == 'missed')}")
        print(f"     filled: vs 15:40 mid +${(fl.fill - fl.mid0).mean():.4f} ({((fl.fill - fl.mid0) / fl.mid0).mean() * 100:+.2f}% of premium), "
              f"vs 16:00 mid +${(fl.fill - fl.mid_end).mean():.4f} ({((fl.fill - fl.mid_end) / fl.mid0).mean() * 100:+.2f}%)")
        # unfilled orders fall back to the 16:00 mid (sell anyway at the close) vs the runner's 15:40 mid
        px = np.where(g.why == "filled", g.fill, g.mid_end)
        print(f"     all orders, unfilled sold at 16:00 mid: vs runner 15:40 mid {np.nanmean((px - g.mid0) / g.mid0) * 100:+.2f}% of premium "
              f"(t {tstat(((px - g.mid0) / g.mid0)[np.isfinite(px)]):.2f}); unfilled skipped = {sum(g.why != 'filled')} of {len(g)} weeks idle")
    return df


def main():
    what = sys.argv[1:] or ["strike", "straddle", "limit"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    log = final_wheel(bt) if {"strike", "limit"} & set(what) else None
    if "strike" in what:
        strike_test(bt, log)
    if "straddle" in what:
        straddle_test(bt)
    if "limit" in what:
        limit_test(bt, log)


if __name__ == "__main__":
    main()
