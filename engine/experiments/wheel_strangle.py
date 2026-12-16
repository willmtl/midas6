"""Covered strangle deep dive (batch 9 lead: 0.20-delta put next to each covered call, 34.48 / 1.90 / -9.84
vs final wheel 32.63 / 1.83 / -10.78, only 20 puts, all winners). Same fills as wheel_ideas_batch9.
  events    every put: dates, strike distance, QQQ move to expiry, P&L, what a -10% / -20% gap the next day costs
  grid      delta 0.10-0.30 x size 1x / 2x on covered-call weeks
  every     a 0.20 put every week of every share phase (not only weeks a call is sold)
  placebo   same 20-put count on random weeks: inside share phases and anywhere; p of Sharpe >= the real one
  deck-stack exec backend -- python -m engine.experiments.wheel_strangle [events grid every placebo]"""
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

from engine import vol
from engine.experiments import wheel as WH
from engine.experiments import wheel_ideas_batch8 as B
from engine.experiments import wheel_ideas_batch9 as N

FEE = B.FEE


def put_at(f, exp, dl):
    g = N.at_exp(f, "P", exp)
    return None if g is None or g.empty else B.nearest(g.assign(ad=g.delta.abs()), "ad", dl)


def book(e0, starts, dl=0.20, mult=1.0):
    """Daily $ P&L of short puts sold at (day, expiry, contracts); returns pnl, per-put rows."""
    p, ev = defaultdict(float), []
    for f, exp, k in starts:
        r = put_at(f, exp, dl)
        if r is None:
            continue
        v = N.leg(p, f, "P", r.strike, exp, -k * mult)
        if v is not None:
            ev.append(dict(f=f, exp=exp, K=r.strike, S=B.S[f], credit=(r.bid + r.ask) / 2, iv=r.iv, k=k * mult, pnl=v,
                           ret=B.S[B.exp_s(exp)] / B.S[f] - 1, eq=e0[f]))
    return N.ser(p), pd.DataFrame(ev)


def cc_starts(log):
    ph = B.phases(log)
    return [(l[0], l[4], l[5]) for l in log if l[1] == "sold C" and any(a <= l[0] < z for a, z in ph)], ph


def events(e0, log):
    st, ph = cc_starts(log)
    p, ev = book(e0, st)
    print("\n== events: 0.20 put next to each covered call (contracts = call contracts)")
    print(f"  {'sold':10s} {'expiry':10s} {'K/S':>6s} {'IV':>5s} {'QQQ->exp':>8s} {'P&L $k':>7s} {'% eq':>6s} {'gap-10% %eq':>11s} {'gap-20% %eq':>11s}")
    for r in ev.itertuples():
        Ty = max((r.exp - r.f).days - 1, 1) / 365
        g = [(vol.bs_price(r.S * (1 - x), r.K, Ty, r.iv * 1.5, "P") - r.credit) * 100 * r.k / r.eq * 100 for x in (0.10, 0.20)]
        print(f"  {r.f:%Y-%m-%d} {r.exp:%Y-%m-%d} {r.K / r.S:6.3f} {r.iv:5.2f} {r.ret * 100:7.2f}% {r.pnl / 1e3:7.1f} "
              f"{r.pnl / r.eq * 100:6.2f} {-float(g[0]):11.2f} {-float(g[1]):11.2f}")
    days = sum(B.SESS.get_loc(z) - B.SESS.get_loc(a) for a, z in ph)
    print(f"  share phases {len(ph)} ({days} sessions); covered-call sales in them {len(st)}; "
          f"min QQQ->exp {ev.ret.min() * 100:.2f}% vs needed to hit K {(ev.K / ev.S - 1).max() * 100:.2f}% (closest)")
    allc = [l for l in log if l[1] == "sold C"]
    print(f"  all covered calls {len(allc)} (in phases {len(st)}); base calls are only sold on down+intraday signal days")


def grid(e0, log):
    st, _ = cc_starts(log)
    B.head("grid: put delta x size on covered-call weeks")
    B.row("base", e0)
    for dl in (0.10, 0.15, 0.20, 0.25, 0.30):
        for m in (1.0, 2.0):
            p, ev = book(e0, st, dl, m)
            B.row(f"delta {dl:.2f} x{m:.0f}", B.overlay(e0, p), f"n {len(ev)} win {(ev.pnl > 0).mean() * 100:.0f}% worst ${ev.pnl.min() / 1e3:.0f}k")


def weekly(e0, ph, dl=0.20, shares=None):
    """A 7d put whenever none is open, through each share phase; contracts = shares held / 100."""
    st = []
    for a, z in ph:
        d = a
        while d is not None and d < z:
            g = B.surf_at(d, "P", 7, 5, 10)
            if g is None:
                d = B.nxt(d); continue
            exp = g.expiration.iloc[0]
            st.append((d, exp, shares[a] if shares else e0[d] / (100 * B.S[d])))
            d = B.exp_s(exp)
    return st


def every(e0, log):
    _, ph = cc_starts(log)
    n_of = {a: log[max(j for j, l in enumerate(log) if l[1] == "sold P" and l[0] <= a)][5] for a, _ in ph}
    B.head("every week of every share phase: 7d put, contracts = shares / 100")
    B.row("base", e0)
    for dl in (0.10, 0.20):
        p, ev = book(e0, weekly(e0, ph, dl, n_of), dl)
        B.row(f"every week delta {dl:.2f}", B.overlay(e0, p),
              f"n {len(ev)} win {(ev.pnl > 0).mean() * 100:.0f}% worst ${ev.pnl.min() / 1e3:.0f}k ({ev.f[ev.pnl.idxmin()]:%Y-%m-%d})")
        g = [ev.apply(lambda r: (vol.bs_price(r.S * (1 - x), r.K, max((r.exp - r.f).days - 1, 1) / 365, r.iv * 1.5, "P") - r.credit)
                      * 100 * r.k / r["eq"] * 100, axis=1) for x in (0.10, 0.20)]
        print(f"    next-day gap, put loss only (shares lose ~the same again): -10% worst {g[0].max():.1f}% eq, -20% {g[1].max():.1f}% eq; "
              f"put notional / equity mean {(ev.K * 100 * ev.k / ev["eq"]).mean():.2f}")
        print("    by year $k: " + " ".join(f"{y}:{v / 1e3:.0f}" for y, v in ev.groupby(ev.f.dt.year).pnl.sum().items()))


def placebo(e0, log, draws=500):
    st, ph = cc_starts(log)
    real = WH.stats(B.overlay(e0, book(e0, st)[0]))["sharpe"]
    inside = {d for a, z in ph for d in B.SESS[B.SESS.get_loc(a):B.SESS.get_loc(z)]}
    pool = []                                                           # every session: its 7d 0.20 put, 1 contract per 100 shares of equity
    for d in B.SESS[:-8]:
        g = B.surf_at(d, "P", 7, 5, 10)
        if g is None:
            continue
        r = B.nearest(g.assign(ad=g.delta.abs()), "ad", 0.20)
        p = defaultdict(float)
        if N.leg(p, d, "P", r.strike, r.expiration, -1) is not None:
            pool.append((d, N.ser(p) / (100 * B.S[d])))                    # per $1 of notional
    print(f"\n== placebo: {len(st)} random-week 0.20 puts sized like the real ones (share of equity), {draws} draws; real Sharpe {real:.2f}")
    sz = np.mean([k * 100 * B.S[f] / e0[f] for f, _, k in st])
    rng = np.random.default_rng(0)
    for lab, cand in (("inside share phases", [x for x in pool if x[0] in inside]), ("any week", pool)):
        sh = []
        for _ in range(draws):
            pick = rng.choice(len(cand), len(st), replace=False)
            pnl = pd.concat([cand[i][1] * sz * e0[cand[i][0]] for i in pick]).groupby(level=0).sum()
            sh.append(WH.stats(B.overlay(e0, pnl))["sharpe"])
        sh = np.array(sh)
        print(f"  {lab:22s} pool {len(cand):4d} median Sharpe {np.median(sh):.2f} p95 {np.percentile(sh, 95):.2f} p(>= real) {(sh >= real).mean():.3f}")


def main():
    what = sys.argv[1:] or ["events", "grid", "every", "placebo"]
    sys.argv = sys.argv[:1]
    M_main_setup()
    e0, log = B.run()
    for w in what:
        globals()[w](e0, log)


def M_main_setup():
    import dataclasses
    from engine.backtest import Backtest
    from engine.config import Config
    from engine.live.tiebreak import spread, tied
    B.BT = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    B.T = B.BT.t["QQQ"]; B.S = B.T.close
    B.SESS = pd.DatetimeIndex([d for d in B.BT.sessions if d in B.S.index])
    B.BASEPICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    B.BLK = WH.earnings_block(B.SESS)
    B.CALLS = WH.rules(B.BT, "QQQ")["down+intra"]


if __name__ == "__main__":
    main()
