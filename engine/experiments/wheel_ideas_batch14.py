"""Batch 14: ten wheel ideas on the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same,
mega-cap earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12.
  1 cycle   put delta chosen each day by the best trailing return of completed cycles of fixed-delta wheels.
  2 fresh   after a call expires worthless, no new call until the call signal has switched off and on again.
  3 lots    per-lot call strikes: n/a (puts are sold only when flat, so all shares share one assignment basis).
  4 volume  pick only strikes with prior-session volume >= V (prior day, no look-ahead); pick spread and change rate.
  5 sync    15:45 chain5m puts: 0.20-delta pick with a synced QQQ price vs one 1/5/15 minutes stale.
  6,7       repeats (partial ITM call buyback, deep ITM put buyback): not rerun.
  8 stop    QQQ close under strike x (1 - x) vs ask >= 2x premium; each exit split into stock move vs IV spike.
  9 2stage  close half on the first trigger, the rest on a second, lower QQQ level.
 10 partial live-runner review only (no partial fills in the backtest).
"""
import dataclasses
import inspect
import sys

import numpy as np
import pandas as pd

from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FLAGS = dict(FRESH=False, STP=None, COOL=0, VMIN=0)
L = WH.L = {}
SRC = inspect.getsource(WH.wheel)
REP = [
    ("cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0",
     "cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0; fresh = False"),
    ('xp = False\n            short = None\n',
     'xp = False\n            elif short["right"] == "C" and FRESH:\n                fresh = True\n            short = None\n'),
    ("        if exit is not None and sh and short is None",
     "        cash, short, cool = extra(t, bt, sess, i, d, S, cash, short, cool, log)\n"
     "        fresh = fresh and sh > 0 and bool(calls.get(d, False))\n"
     "        if exit is not None and sh and short is None"),
    ('"C" if (rt or calls.get(d, False)) and', '"C" if (rt or calls.get(d, False)) and not fresh and'),
    ("iv=row.iv, day=f)", "iv=row.iv, day=f, f=f)"),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
mid = lambda r: (r.bid + r.ask) / 2
BLK = PICK = BT = None


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def extra(t, bt, sess, i, d, S, cash, short, cool, log):
    """Put stops (8, 9). STP: stages (kind, level, frac): kind "px" fires on QQQ close < strike x (1 - level), "ask" on
    ask >= level x premium; frac of the open lots is bought back at the next session's mid, the last stage closes all."""
    if not WH.STP or not short or short["right"] != "P" or i + 1 >= len(sess) or sess[i + 1] in t.splits or d >= short["exp_s"]:
        return cash, short, cool
    k = short["strike"]
    while short and short.get("st", 0) < len(WH.STP):
        kind, x, fr = WH.STP[short.get("st", 0)]
        q = WH.quote(t, bt, d, short)
        if not (S[d] < k * (1 - x) if kind == "px" else q is not None and q.ask >= x * short["bid"]):
            break
        qf = WH.fquote(t, bt, sess[i + 1], short)
        if qf is None:
            break
        last = short.get("st", 0) == len(WH.STP) - 1
        m = short["n"] if last else max(1, int(short["n"] * fr))
        cash -= mid(qf) * 100 * m
        ev = dict(d=d, k=k, n=m, cost=mid(qf), bid=short["bid"], exp_s=short["exp_s"], exp=pd.Timestamp(short["expiration"]), st=short.get("st", 0))
        if ev["st"] == 0 and q is not None:                          # stock move vs IV: reprice at entry IV, today's spot and time
            q0 = WH.quote(t, bt, short["f"], short)
            if q0 is not None:
                p_s = vol.bs_price(S[d], k, q["T"], q0.iv, "P", bt.rate[d])
                ev["stock"] = (p_s - mid(q0)) / max(mid(q) - mid(q0), 1e-9)
        L.setdefault("stop", []).append(ev); log.append((d, "stopped P"))
        short["n"] -= m; short["st"] = short.get("st", 0) + 1
        if short["n"] <= 0:
            short = None; cool = i + 1 + WH.COOL
    return cash, short, cool


def vpick(surf, target, dte, *a, **k):
    """Item 4: drop strikes whose prior-session volume (same expiry, strike, right) is under VMIN."""
    if WH.VMIN and surf is not None and len(surf):
        t, sess = BT.t["QQQ"], BT.sessions
        f = pd.Timestamp(surf.date.iloc[0]); j = np.searchsorted(sess, f) - 1
        p = t.surface(sess[j], surf.right.iloc[0], BT.rate[sess[j]]) if j >= 0 else None
        v = p.set_index(["expiration", "strike"]).volume if p is not None and len(p) else pd.Series(dtype=float)
        v = v[~v.index.duplicated()]
        vv = v.reindex(pd.MultiIndex.from_arrays([surf.expiration, surf.strike])).fillna(0).values
        r0 = PICK(surf, target, dte, *a, **k)
        surf = surf[vv >= WH.VMIN]
        r = PICK(surf, target, dte, *a, **k)
        if r is not None and r0 is not None:
            L.setdefault("vp", []).append(dict(ch=(r.strike, r.expiration) != (r0.strike, r0.expiration), sp=spread(r), sp0=spread(r0),
                                               right=r.right))
        return r
    r = PICK(surf, target, dte, *a, **k)
    if r is not None:
        L.setdefault("vp", []).append(dict(ch=False, sp=spread(r), sp0=spread(r), right=r.right))
    return r


def run(bt, name, quiet=False, pd_=0.20, **kw):
    WH.__dict__.update(FLAGS | kw); L.clear()
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=pd_, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~BLK, fill=0.5)
    if not quiet:
        pr(name, e, log)
    return e, log


def pr(name, e, log=()):
    s = WH.stats(e)
    n = {k: sum(l[1] == k for l in log) for k in ("assigned", "rolled", "called away", "stopped P")}
    print(f"{name:44s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} "
          f"{s['cagr 2023+'] * 100:6.2f} {n}", flush=True)


def cycles(e, log):
    """Cycles between put sales made while flat: (start fill, end fill, return, sessions)."""
    idx, flat, b = e.index, True, []
    for l in log:
        if l[1] == "sold P" and flat:
            b.append(pd.Timestamp(l[0]))
        elif l[1] == "assigned":
            flat = False
        elif l[1] == "called away":
            flat = True
    pos = idx.searchsorted(b)
    v = e.values
    return pd.DataFrame([dict(s=b[j], e=b[j + 1], r=v[pos[j + 1] - 1] / v[pos[j] - 1] - 1, ns=pos[j + 1] - pos[j])
                         for j in range(len(b) - 1) if pos[j] > 0])


def cycle_test(bt):
    sess = pd.DatetimeIndex(bt.sessions)
    ds = (0.10, 0.15, 0.20, 0.25, 0.30, 0.40)
    cyc = {}
    for x in ds:
        e, log = run(bt, f"fixed put delta {x:.2f}", pd_=x)
        cyc[x] = cycles(e, log)
    for w, how in ((126, "rate"), (252, "rate"), (504, "rate"), (252, "sharpe"), (504, "sharpe")):
        sc = pd.DataFrame(index=sess, columns=ds, dtype=float)
        for x, c in cyc.items():
            ce, cs = c.e.values, c.s.values
            lr = np.log1p(c.r.values)
            for d in sess:
                m = (ce <= d.to_datetime64()) & (cs >= (d - pd.Timedelta(days=int(w * 365 / 252))).to_datetime64())
                if m.sum() >= 5:
                    sc.at[d, x] = lr[m].sum() / c.ns.values[m].sum() if how == "rate" else lr[m].mean() / (lr[m].std() + 1e-9)
        best = sc.fillna(-np.inf).idxmax(axis=1).astype(float).where(sc.notna().any(axis=1), 0.20)
        run(bt, f"cycle-ranked delta, {w}d {how}", pd_=best)
        print(f"    picks: " + ", ".join(f"{x:.2f} {(best == x).mean() * 100:.0f}%" for x in ds) + f", switches {int((best.diff() != 0).sum())}")


def sync_test(bt, log):
    """Item 5: 0.20-delta pick at 15:45 with QQQ synced (5-min bar close) vs stale by 5, 15 minutes."""
    rows, skip = [], {}
    for l in log:
        if l[1] != "sold P":
            continue
        f, E = pd.Timestamp(l[0]), pd.Timestamp(l[4])
        fn = data.ROOT / "chain5m" / "QQQ" / f"{f:%Y%m%d}_{E:%Y%m%d}.parquet"
        if not fn.exists() or E <= f:
            skip['file'] = skip.get('file', 0) + 1; continue
        c = pd.read_parquet(fn)
        c = c[(c.right == "P") & (c.expiration == E) & (c.bid > 0) & (c.timestamp.dt.strftime("%H:%M") == "15:45")]
        q = data.bars_5m("QQQ", f"{f:%Y-%m-%d}")
        if c.empty or q.empty:
            skip['chain' if c.empty else 'bars'] = skip.get('chain' if c.empty else 'bars', 0) + 1; continue
        ts = c.timestamp.iloc[0]
        spot = {lag: q.close[q.index <= ts - pd.Timedelta(minutes=lag + 5)] for lag in (0, 5, 15)}   # bar start + 5 min = its close
        if any(len(s) == 0 for s in spot.values()):
            continue
        spot = {lag: s.iloc[-1] for lag, s in spot.items()}
        c = c[(c.strike > 0.8 * spot[0]) & (c.strike < spot[0])]
        T = vol.year_frac(ts, E)
        r = bt.rate.get(f, 0)
        pick = {}
        for lag, s in spot.items():
            m = c.assign(m=mid(c))
            dl = [abs(vol.bs_delta(s, k, T, vol.implied_vol(p, s, k, T, "P", r), "P", r)) for k, p in zip(m.strike, m.m)]
            j = int(np.nanargmin(np.abs(np.asarray(dl) - 0.20)))
            pick[lag] = (m.strike.iloc[j], m.m.iloc[j], dl[j])
            if lag == 0:
                dl0 = dict(zip(m.strike, dl))
        for lag in (5, 15):
            rows.append(dict(lag=lag, ch=pick[lag][0] != pick[0][0], mv=abs(spot[lag] / spot[0] - 1),
                             dprem=(pick[lag][1] - pick[0][1]) / pick[0][0], dtrue=dl0[pick[lag][0]] - 0.20, d0=pick[0][2] - 0.20))
    df = pd.DataFrame(rows)
    if df.empty:
        print("    no 15:45 chains", skip)
        return
    for lag, g in df.groupby("lag"):
        print(f"    stale {lag:2d} min: n {len(g)}, QQQ move {g.mv.mean() * 1e4:.1f} bp, other strike {g.ch.mean() * 100:.1f}%, "
              f"premium diff {g.dprem.mean() * 1e4:+.2f} bp of strike (|.| {g.dprem.abs().mean() * 1e4:.2f}), "
              f"true delta error {g.dtrue.abs().mean():.3f} vs synced {g.d0.abs().mean():.3f}")


def stop_report():
    s = pd.DataFrame(L.get("stop", []))
    if s.empty:
        return
    S = BT.t["QQQ"].close
    s = s[s.exp <= S.index[-1]].copy()                                    # expiry past the data end: no hold-to-expiry value
    if s.empty:
        return
    s["held"] = [max(x.k - S[x.exp_s], 0) for x in s.itertuples()]
    s["saved"] = (s.held - s.cost) * 100 * s.n                       # > 0: the stop beat holding to expiry
    f = s[s.st == 0]
    cls = np.where(f.get("stock", pd.Series(np.nan, f.index)) >= 0.5, "stock", "IV")
    msg = ", ".join(f"{c} {int((cls == c).sum())} saved ${f.saved[cls == c].sum():,.0f}" for c in ("stock", "IV"))
    print(f"    {len(s)} buybacks; first-stage {msg}; all stages saved ${s.saved.sum():,.0f}")


def main():
    global BLK, PICK, BT
    what = sys.argv[1:] or ["cycle", "fresh", "volume", "sync", "stop", "2stage"]
    bt = BT = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    PICK = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    WH.pick = vpick
    BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    WH.__dict__.update(extra=extra, L=L, **FLAGS)
    print(f"{'run':44s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s}")
    e0, log = run(bt, "base")
    if "cycle" in what:
        print("-- 1 cycle-ranked put delta")
        cycle_test(bt)
    if "fresh" in what:
        print("-- 2 fresh call signal after a worthless call")
        run(bt, "fresh signal after worthless call", FRESH=True)
    if "volume" in what:
        print("-- 4 prior-session volume screen")
        for v in (0, 10, 50, 200, 1000):
            run(bt, f"prior-day volume >= {v}", VMIN=v)
            p = pd.DataFrame(L["vp"])
            for rt, g in p.groupby("right"):
                print(f"    {rt}: {len(g)} picks, changed {g.ch.mean() * 100:.1f}%, spread {g.sp.mean() * 100:.2f}% vs {g.sp0.mean() * 100:.2f}%")
    if "sync" in what:
        print("-- 5 stock/option quote sync at 15:45")
        sync_test(bt, log)
    if "stop" in what:
        print("-- 8 QQQ level stop vs ask stop")
        for c in (0, 3):
            for st in ([("ask", 2.0, 1)], [("px", 0.0, 1)], [("px", 0.01, 1)], [("px", 0.02, 1)], [("px", 0.03, 1)]):
                run(bt, f"stop {st[0][0]} {st[0][1]}, cool {c}", STP=st, COOL=c)
                stop_report()
    if "2stage" in what:
        print("-- 9 two-stage stop")
        for st in ([("px", 0.0, 0.5), ("px", 0.02, 1)], [("px", 0.01, 0.5), ("px", 0.03, 1)], [("ask", 2.0, 0.5), ("px", 0.02, 1)],
                   [("ask", 2.0, 0.5), ("ask", 3.0, 1)]):
            run(bt, "2-stage " + " / ".join(f"{k} {x}" for k, x, _ in st), STP=st, COOL=3)
            stop_report()


if __name__ == "__main__":
    main()
