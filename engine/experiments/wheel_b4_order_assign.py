"""Three add-ons to the final QQQ wheel (2020-03 to 2026-12, baseline as in wheel_roll_straddle_limit.py):
  repick  put sales with 5-minute chains: a resting limit (mid + share of the spread) placed at 15:40 on the 0.20-delta
          strike; at each later mark, if the working strike's delta has left 0.20 +- band, cancel and re-pick the fresh
          0.20-delta strike at its refreshed mid (+ share). Filled when a later bid >= limit (quote-through proxy);
          unfilled at 16:00 sells at the working strike's 16:00 bid. Versus the runner (15:40 mid, or walked to 15:40 bid)
          and the same resting order without re-pick.
  part    a put in the money at its expiry close (lag 0) or the close before (lag 1) buys back 1/3, 1/2 or all contracts
          at the ask; the rest is assigned. Whole-wheel stats + per-event forward check (bought back vs assigned).
  exdiv   a covered call open over a QQQ ex-dividend date and in the money at the cum-day close: hold (early-assigned or
          not), buy back, or roll to the next expiry; per 100 shares, valued at the call's expiry close, with real dividends.
  deck-stack exec backend -- python -m engine.experiments.wheel_b4_order_assign [repick] [part] [exdiv]"""
import dataclasses
import sys

import numpy as np
import pandas as pd

from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments.wheel_roll_straddle_limit import HALVES, row, tstat
from engine.live.tiebreak import spread, tied

FEE = 0.65 / 100                                     # IBKR commission per share of a contract


def run(bt, **kw):
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    return WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5, **kw)


def fmt(s):
    return " ".join(f"{k} {v * 100:.2f}" if "sharpe" not in k else f"{k} {v:.2f}" for k, v in s.items())


def repick_test(bt, log, bands=(0.03, 0.05, 0.08), offs=(0.25, 0.5)):
    rate, res = bt.rate, []
    for f, _, _, _, E in [l for l in log if l[1] == "sold P"]:
        fn = data.ROOT / "chain5m" / "QQQ" / f"{f:%Y%m%d}_{pd.Timestamp(E):%Y%m%d}.parquet"
        bn = data.ROOT / "bars5m" / "QQQ" / f"{f:%Y-%m-%d}.parquet"
        if not fn.exists() or not bn.exists():
            continue
        c, b = pd.read_parquet(fn), pd.read_parquet(bn)
        c = c[(c.right == "P") & (c.bid > 0) & (c.ask >= c.bid)].copy()
        c["hm"] = c.timestamp.dt.strftime("%H:%M")
        spot = {(ts + pd.Timedelta(minutes=5)).strftime("%H:%M"): px for ts, px in b.close.items()}
        marks = [m for m in ("15:40", "15:45", "15:50", "15:55", "16:00") if m in spot and (c.hm == m).any()]
        if not marks or marks[0] != "15:40" or marks[-1] != "16:00":
            continue
        T0 = ((pd.Timestamp(E) + pd.Timedelta(hours=16)) - (f + pd.Timedelta(hours=16))).total_seconds() / vol.YEAR_SECONDS
        r = rate.get(f, 0)

        def snap(m):
            g = c[c.hm == m].copy()
            T = T0 + (16 * 60 - int(m[:2]) * 60 - int(m[3:])) / (365 * 24 * 60)
            g["iv"] = vol.implied_vol((g.bid + g.ask) / 2, spot[m], g.strike, T, "P", r)
            g["delta"] = np.abs(vol.bs_delta(spot[m], g.strike, T, g["iv"].fillna(0.3), "P", r))
            return g.dropna(subset=["iv"]).set_index("strike")

        def fresh(g):                                # the runner's pick: liquid, delta within 0.10 of 0.20
            g = g[((g.ask - g.bid) <= 0.10 * (g.bid + g.ask) / 2 + 0.05) & ((g.delta - 0.20).abs() <= 0.1)]
            return None if g.empty else (g.delta - 0.20).abs().idxmin()

        S = {m: snap(m) for m in marks}
        k0 = fresh(S["15:40"])
        if k0 is None:
            continue
        q0 = S["15:40"].loc[k0]
        out = dict(f=f, mid=dict(px=(q0.bid + q0.ask) / 2, k=k0, d=q0.delta, filled=True, repicks=0),
                   bid=dict(px=q0.bid, k=k0, d=q0.delta, filled=True, repicks=0))
        for o in offs:
            for band in (None,) + bands:
                k, lim, n, px, dl = k0, (q0.bid + q0.ask) / 2 + o * (q0.ask - q0.bid), 0, np.nan, np.nan
                for m in marks[1:]:
                    x = S[m]
                    if k not in x.index:
                        continue
                    if x.loc[k].bid >= lim:
                        px, dl = lim, x.loc[k].delta; break
                    if band is not None and abs(x.loc[k].delta - 0.20) > band and m != "16:00":
                        k2 = fresh(x)
                        if k2 is not None and k2 != k:
                            k, n = k2, n + 1
                            lim = (x.loc[k].bid + x.loc[k].ask) / 2 + o * (x.loc[k].ask - x.loc[k].bid)
                ok = np.isfinite(px)
                if not ok and k in S["16:00"].index:   # unfilled: hit the 16:00 bid
                    px, dl = S["16:00"].loc[k].bid, S["16:00"].loc[k].delta
                out[f"o{o}_b{band}"] = dict(px=px, k=k, d=dl, filled=ok, repicks=n)
        res.append(out)
    print(f"\n== idea 1, re-pick on delta band: {len(res)} put sales with 15:40-16:00 5-min chains (of {sum(l[1] == 'sold P' for l in log)})")
    keys = [k for k in res[0] if k != "f"]
    base = np.array([r["mid"]["px"] / r["mid"]["k"] for r in res])
    for key in keys:
        g = pd.DataFrame([r[key] | dict(f=r["f"]) for r in res])
        prem = g.px / g.k
        x = prem - base
        print(f"  {key:12s} prem/strike {prem.mean() * 100:.4f}% vs 15:40 mid {x.mean() * 100:+.4f}pt (t {tstat(x.dropna()):5.2f}) "
              f"limit fill {g.filled.mean() * 100:5.1f}% delta at fill {g.d.mean():.3f} |d-0.20| {(g.d - 0.20).abs().mean():.3f} "
              f"repicked {(g.repicks > 0).mean() * 100:4.1f}% | 2020-22 {x[g.f < '2023'].mean() * 100:+.4f} 2023+ {x[g.f >= '2023'].mean() * 100:+.4f}")


def part_test(bt, base_e, log):
    b = WH.stats(base_e)
    print(f"\n== idea 2, partial assignment\n  baseline      {fmt(b)}")
    for lag in (0, 1):
        for fr in (1 / 3, 1 / 2, 1.0):
            e, lg = run(bt, part=(fr, lag))
            s = WH.stats(e)
            ev = [l for l in lg if l[1] == "part"]
            print(f"  lag {lag} frac {fr:.2f} events {len(ev):3d} assigned {sum(l[1] == 'assigned' for l in lg):3d} | {fmt(s)} | edge {(s['cagr'] - b['cagr']) * 100:+.2f}")
    # per event on the baseline path: one contract bought back vs assigned, forward h sessions (assigned - bought back)
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    sess = pd.DatetimeIndex([d for d in bt.sessions if d in S.index])
    rows, last = [], None
    for l in log:
        if l[1] == "sold P":
            last = l
        if l[1] != "assigned" or last is None:
            continue
        d = l[0]; i = sess.get_loc(d)
        for lag in (0, 1):
            q = WH.quote(t, bt, sess[i - lag], dict(right="P", strike=last[2], expiration=last[4]))
            if q is None:
                continue
            s0 = S[sess[i - lag]]
            for h in (5, 20):
                if i + h < len(sess):
                    rows.append(dict(d=d, lag=lag, h=h, fwd=S[sess[i + h]] / s0 - 1, cost=(q.ask - (last[2] - s0)) / s0))
    df = pd.DataFrame(rows)
    for (lag, h), g in df.groupby(["lag", "h"]):
        print(row(f"  assigned - bought back lag {lag} h {h:2d}", g.fwd + g.cost), f"| fwd {g.fwd.mean() * 100:.2f}% extrinsic+spread {g.cost.mean() * 100:.3f}%")
        for nm, a, z in HALVES:
            gg = g[(g.d >= a) & (g.d <= z + "-12-31")]
            print(row(f"     {nm}", gg.fwd + gg.cost))


def exdiv_test(bt, log):
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    sess = pd.DatetimeIndex([d for d in bt.sessions if d in S.index])
    dv = data.dividends("QQQ")
    dv = dv.assign(x=pd.to_datetime(dv.ex_dividend_date)).set_index("x").cash_amount.sort_index()
    calls, cur = [], None                              # (sold, strike, expiry, closed)
    for l in log:
        if l[1] == "sold C":
            cur = [l[0], l[2], pd.Timestamp(l[4]), pd.Timestamp(l[4])]; calls.append(cur)
        elif l[1] in ("called away", "rolled C") and cur:
            cur[3] = min(cur[3], l[0]); cur = None
    rows = []
    for X, D in dv[dv.index >= sess[0]].items():
        for f, k, E, end in calls:
            i = sess.searchsorted(X) - 1               # cum day: last session before the ex-date
            if not (f <= sess[i] < X <= E and end >= X):
                continue
            c = sess[i]
            if S[c] <= k:
                rows.append(dict(X=X, itm=False)); continue
            q = WH.quote(t, bt, c, dict(right="C", strike=k, expiration=E))
            ie = sess[min(sess.searchsorted(E, side="right") - 1, len(sess) - 1)]
            if q is None or E > sess[-1]:             # expiry past the data: no settle
                continue
            ext = (q.bid + q.ask) / 2 - (S[c] - k)
            SE = S[ie]
            hold_ok = SE + D - max(SE - k, 0)
            hold_ex = k                                # exercised at the cum close: no dividend
            buy = SE + D - q.ask - FEE
            sf = t.surface(c, "C", bt.rate[c])
            nx = sf[sf.expiration > E] if sf is not None else []
            roll = np.nan
            if len(nx):
                nx = nx[nx.expiration == nx.expiration.min()]
                r2 = nx.iloc[(nx.strike - k).abs().argmin()]
                q2 = WH.quote(t, bt, ie, dict(right="C", strike=r2.strike, expiration=r2.expiration))
                if q2 is not None:
                    roll = buy + r2.bid - FEE - (q2.bid + q2.ask) / 2
            rows.append(dict(X=X, itm=True, D=D, ext=ext, small=ext < D, spr=q.ask - q.bid, hold_ok=hold_ok, hold_ex=hold_ex, buy=buy, roll=roll))
    df = pd.DataFrame(rows)
    print(f"\n== idea 5, covered call over ex-dividend: {len(dv[dv.index >= sess[0]])} ex-dates, call open over {len(df)}, ITM at cum close {int(df.itm.sum()) if len(df) else 0}")
    g = df[df.itm] if len(df) else df
    if not len(g):
        return
    print(f"  extrinsic < dividend: {int(g.small.sum())}; mean dividend ${g.D.mean():.3f}, extrinsic ${g.ext.mean():.3f}, spread ${g.spr.mean():.3f}")
    for nm, h in (("all ITM", g), ("extrinsic < dividend", g[g.small])):
        if not len(h):
            continue
        print(f"  -- {nm} (n {len(h)}), $ per 100 shares vs hold-not-assigned (the backtest without dividends gets hold_ok - D):")
        for col in ("hold_ex", "buy", "roll"):
            x = (h[col] - h.hold_ok) * 100
            print(f"     {col:8s} mean ${x.mean():8.2f} median ${x.median():8.2f} min ${x.min():8.2f} max ${x.max():8.2f}")
        x = (h.buy - h.hold_ex) * 100
        print(f"     buy - hold_ex (if the holder exercises) mean ${x.mean():.2f}, positive {(x > 0).mean() * 100:.0f}%")
    print(g[["X", "D", "ext", "spr", "small"]].assign(buy_vs_ex=(g.buy - g.hold_ex) * 100, buy_vs_ok=(g.buy - g.hold_ok) * 100).round(3).to_string(index=False))


def main():
    what = sys.argv[1:] or ["repick", "part", "exdiv"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    e, log = run(bt)
    print("baseline", fmt(WH.stats(e)), flush=True)
    if "repick" in what:
        repick_test(bt, log)
    if "part" in what:
        part_test(bt, e, log)
    if "exdiv" in what:
        exdiv_test(bt, log)


if __name__ == "__main__":
    main()
