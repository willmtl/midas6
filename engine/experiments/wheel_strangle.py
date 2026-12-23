"""Covered strangle deep dive (batch 9 lead: 0.20-delta put next to each covered call, 34.48 / 1.90 / -9.84
vs final wheel 32.63 / 1.83 / -10.78, only 20 puts, all winners). Same fills as wheel_ideas_batch9.
  events    every put: dates, strike distance, QQQ move to expiry, P&L, what a -10% / -20% gap the next day costs
  grid      delta 0.10-0.30 x size 1x / 2x on covered-call weeks
  every     a 0.20 put every week of every share phase (not only weeks a call is sold)
  spread    every share-phase week: sell a put, buy a lower one (bull put spread), delta pairs x size; gap stress
  page      chart JSON for the QQQ wheel page tab (spread 0.20/0.05 x1; render chart_html.py, pack tabs_html.py)
  placebo   same 20-put count on random weeks: inside share phases and anywhere; p of Sharpe >= the real one
  deck-stack exec backend -- python -m engine.experiments.wheel_strangle [events grid every placebo]"""
import os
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


def book(e0, starts, dl=0.20, mult=1.0, wing=None):
    """Daily $ P&L of short puts sold at (day, expiry, contracts), with a long put at delta `wing` if given; returns pnl, per-put rows."""
    p, ev = defaultdict(float), []
    for f, exp, k in starts:
        if exp > B.SESS[-1]:
            continue   # expiry after the data end would settle at the last close
        r = put_at(f, exp, dl)
        if r is None:
            continue
        w = put_at(f, exp, wing) if wing else None
        if wing and (w is None or w.strike >= r.strike):
            continue
        v = N.leg(p, f, "P", r.strike, exp, -k * mult)
        if v is not None and w is not None:
            v += N.leg(p, f, "P", w.strike, exp, k * mult)
        if v is not None:
            ev.append(dict(f=f, exp=exp, K=r.strike, KL=w.strike if w is not None else 0.0, S=B.S[f], iv=r.iv, ivL=w.iv if w is not None else 0.0,
                           credit=(r.bid + r.ask) / 2 - ((w.bid + w.ask) / 2 if w is not None else 0), k=k * mult, pnl=v,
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


def gap_loss(ev, x):
    """% of equity the put (spread) loses on a next-day gap of -x, priced BS at 1.5x IV."""
    def one(r):
        Ty = max((r.exp - r.f).days - 1, 1) / 365
        v = vol.bs_price(r.S * (1 - x), r.K, Ty, r.iv * 1.5, "P") - (vol.bs_price(r.S * (1 - x), r.KL, Ty, r.ivL * 1.5, "P") if r.KL else 0)
        return (float(v) - r.credit) * 100 * r.k / r["eq"] * 100
    return ev.apply(one, axis=1)


def spread(e0, log):
    _, ph = cc_starts(log)
    n_of = {a: log[max(j for j, l in enumerate(log) if l[1] == "sold P" and l[0] <= a)][5] for a, _ in ph}
    st = {}
    B.head("every share-phase week: bull put spread (sell put, buy lower put, same 7d expiry), contracts = shares / 100 x size")
    B.row("base", e0)
    for dl, wg in ((0.20, None), (0.20, 0.10), (0.20, 0.05), (0.20, 0.02), (0.15, 0.05), (0.10, 0.02)):
        if dl not in st:
            st[dl] = weekly(e0, ph, dl, n_of)
        for m in (1.0, 2.0):
            p, ev = book(e0, st[dl], dl, m, wg)
            g10, g20 = gap_loss(ev, 0.10), gap_loss(ev, 0.20)
            B.row(f"{dl:.2f}/{wg or 0:.2f} x{m:.0f}", B.overlay(e0, p),
                  f"n {len(ev)} win {(ev.pnl > 0).mean() * 100:.0f}% worst {(ev.pnl / ev['eq']).min() * 100:.2f}%eq gap-10 {g10.max():.1f}%eq gap-20 {g20.max():.1f}%eq")


def page(e0, log, dl=0.20, wg=0.05, m=1.0, naked=False):
    import json
    _, ph = cc_starts(log)
    n_of = {a: log[max(j for j, l in enumerate(log) if l[1] == "sold P" and l[0] <= a)][5] for a, _ in ph}
    p, ev = book(e0, weekly(e0, ph, dl, n_of), dl, m, wg)
    p2, ev2 = book(e0, weekly(e0, ph, dl, n_of), dl, m)
    ov, nk = B.overlay(e0, p), B.overlay(e0, p2)
    st = WH.stats   # its 2020-22 / 2023+ halves start from the prior year-end close
    S = B.S.reindex(e0.index)
    sh, cv = (ev2, nk) if naked else (ev, ov)
    tr = [[str(r.f.date()), "short put" if naked else "put spread", float(r.K), float(r.credit), str(r.exp.date()), float(cv[B.exp_s(r.exp)]),
           f"Holding {r.k * 100:.0f} shares: sold 7d put {r.K:g} ({r.K / r.S * 100 - 100:+.1f}%)"
           + ("" if naked else f", bought put {r.KL:g} ({r.KL / r.S * 100 - 100:+.1f}%)") + ", "
           f"credit {r.credit:.2f}/share at mid. Expired {r.exp.date()}: ${r.pnl:+,.0f} ({r.pnl / r['eq'] * 100:+.2f}% of equity)."] for r in sh.iterrows() for r in [r[1]]]
    yr = "".join(f"<tr><td>{y}</td><td>{len(g)}</td><td>${g.pnl.sum() / 1e3:+.0f}k</td><td>{(g.pnl > 0).mean() * 100:.0f}%</td><td>{(g.pnl / g['eq']).min() * 100:+.2f}%</td></tr>"
                 for y, g in sh.groupby(sh.f.dt.year))
    g10, g20, n10, n20 = gap_loss(ev, 0.10).max(), gap_loss(ev, 0.20).max(), gap_loss(ev2, 0.10).max(), gap_loss(ev2, 0.20).max()
    a, b, c = st(ov), st(nk), st(e0)
    f2 = lambda s: f"{s['cagr'] * 100:.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:.2f}"
    desc = f"""<p><b>Idea.</b> While the live QQQ wheel holds shares, also sell a weekly put below the price (a "covered strangle": short call above, short put below).
That doubles the bet on QQQ, so a crash would hit twice. """ + ("""This tab is the naked version: no insurance put, so a gap down has no floor.</p>
<p><b>Rule.</b> Every 7-day cycle in which the wheel holds shares (with or without a call open), at the close: sell a ~{dl:.2f}-delta 7-day put,
{m:.0f} put per 100 shares held.""" if naked else """The safer version shown here buys a cheaper put further down as insurance: a bull put spread.
The most a week can lose is the gap between the two strikes minus the credit.</p>
<p><b>Rule.</b> Every 7-day cycle in which the wheel holds shares (with or without a call open), at the close: sell a ~{dl:.2f}-delta 7-day put and buy a ~{wg:.2f}-delta
put of the same expiry, {m:.0f} spread per 100 shares held.""") + f""" Held to expiry, settled at intrinsic. Mid fills, $0.65 per contract. Cash days: nothing.</p>
<p><b>Result (CAGR / Sharpe / DD).</b> Wheel {f2(c)}. + spread {dl:.2f}/{wg:.2f}: {f2(a)}. + naked {dl:.2f} put (no insurance): {f2(b)}.</p>
<p><b>Crash check.</b> Next-day gap, priced at 1.5x IV, loss on the put leg alone (the shares lose about the same again):
spread -10% gap {g10:.1f}% of equity, -20% gap {g20:.1f}%; naked put -10% {n10:.1f}%, -20% {n20:.1f}%. The sample starts 2020-03 and holds no crash while the wheel held shares.</p>
<p><b>Why only share weeks.</b> Selling the put only in weeks a call is sold gave just 20 trades; random weeks of the same put did almost as well (placebo median Sharpe 1.85 vs 1.90),
so the edge is the put premium itself, not the timing.</p>
<p><b>By year.</b></p><table><tr><th>year</th><th>{'puts' if naked else 'spreads'}</th><th>P&amp;L</th><th>win</th><th>worst week</th></tr>{yr}</table>
<p><b>Not modelled.</b> Assignment (losses paid in cash at expiry), margin with the wheel, natural fills.</p>
<p>Source: <code>engine/experiments/wheel_strangle.py page</code>, RESEARCH_LOG 2026-12-16 covered strangle. Status: candidate, not in live.</p>"""
    _dst = f"engine/reports/qqq_wheel_{'naked' if naked else 'strangle'}_chart.json"
    _tmp = str(_dst) + ".tmp"
    json.dump(dict(desc=desc, title=f"QQQ wheel + naked {dl:.2f}-delta put while holding shares (covered strangle, 7d, {m:.0f} per 100 shares, mid fills, 2020-03 to now)" if naked else
                   f"QQQ wheel + bull put spread while holding shares ({dl:.2f}/{wg:.2f} delta, 7d, {m:.0f} per 100 shares, mid fills, 2020-03 to now)",
                   note=f"{len(sh)} {'puts' if naked else 'spreads'}. Marker = put opened at its short strike.",
                   stats={"wheel + spread": a, "wheel": c, "wheel + naked put": b},
                   dates=[str(d.date()) for d in e0.index],
                   equity={"wheel + spread": list(ov.values), "wheel": list(e0.values), "wheel + naked put": list(nk.values)},
                   names={"QQQ": dict(px=list(S.values), trades=tr, shade=[0] * len(S), panels=[])}),
              open(_tmp, "w"), default=float)
    os.replace(_tmp, _dst)


def nakedpage(e0, log):   # superseded by naked(): page(naked=True) wrote the same JSON as "candidate", over the refuted tab
    naked(e0, log)


def naked(e0, log, dl=0.20):
    """Page tab: wheel + naked 7d put every share-phase week, every wheel trade and every put listed."""
    import json
    from engine import indicators as ind
    _, ph = cc_starts(log)
    n_of = {a: log[max(j for j, l in enumerate(log) if l[1] == "sold P" and l[0] <= a)][5] for a, _ in ph}
    p, ev = book(e0, weekly(e0, ph, dl, n_of), dl)
    nk = B.overlay(e0, p)
    ns = dict(log=log, e=nk, sess=list(e0.index), S=B.S, x=B.T.ind, b=B.T.bars, e50=ind.ema(B.T.ind.adj, 50),
              d=lambda v: str(v)[:10], PD=0.20, DTE=7, CD=0.50)
    exec("\n".join(open("engine/reports/qqq_chart.py").read().splitlines()[27:62]), ns)   # its wheel trade rows
    tr = [r[:6] + ["Wheel: " + r[6]] for r in ns["rows"]]
    tr += [[str(r.f.date()), "sold P", float(r.K), float(r.credit), str(r.exp.date()), float(nk[B.exp_s(r.exp)]),
            f"Naked put: holding {r.k * 100:.0f} shares, sold 7d put {r.K:g} ({r.K / r.S * 100 - 100:+.1f}%), credit {r.credit:.2f}/share at mid. "
            f"Expired {r.exp.date()}: ${r.pnl:+,.0f} ({r.pnl / r['eq'] * 100:+.2f}% of equity)."] for _, r in ev.iterrows()]
    tr.sort(key=lambda r: r[0])
    st = WH.stats   # its 2020-22 / 2023+ halves start from the prior year-end close
    a, c = st(nk), st(e0)
    f2 = lambda s: f"{s['cagr'] * 100:.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:.2f}"
    n10, n20 = gap_loss(ev, 0.10).max(), gap_loss(ev, 0.20).max()
    desc = f"""<p><b>Rule.</b> Every 7-day cycle in which the wheel holds shares: sell a ~{dl:.2f}-delta 7-day put, 1 per 100 shares held, no insurance put.
Held to expiry, settled at intrinsic. Mid fills, $0.65 per contract.</p>
<p><b>Result (CAGR / Sharpe / DD).</b> Wheel {f2(c)}. Wheel + naked put {f2(a)}. {len(ev)} puts, win {(ev.pnl > 0).mean() * 100:.0f}%.</p>
<p><b>Caveat.</b> Optimistic: mid fills and the older base wheel. With fees + slip on the live wheel (wheel_combo_full S0) it is 37.59 / 1.91 / -14.54,
edge -4.94 vs plain leverage at the same DD. Next-day gap at 1.5x IV, put leg alone: -10% gap {n10:.1f}% of equity, -20% {n20:.1f}% (shares lose about the same again).</p>
<p>Source: <code>engine/experiments/wheel_strangle.py naked</code>. Status: refuted on realistic fills, not in live.</p>"""
    _tmp = str("engine/reports/qqq_wheel_naked_chart.json") + ".tmp"
    json.dump(dict(desc=desc, title=f"QQQ wheel + naked {dl:.2f}-delta 7d put while holding shares (mid fills, 2020-03 to now)",
                   note=f"{len(tr)} trades: wheel + every naked put. Marker = strike.",
                   stats={"wheel + naked put": a, "wheel": c}, dates=[str(d.date()) for d in e0.index],
                   equity={"wheel + naked put": list(nk.values), "wheel": list(e0.values)},
                   names={"QQQ": dict(px=list(B.S.reindex(e0.index).values), trades=tr, shade=[0] * len(e0), panels=[])}),
              open(_tmp, "w"), default=float)
    os.replace(_tmp, "engine/reports/qqq_wheel_naked_chart.json")
    print("naked", f2(a), "wheel", f2(c), len(tr))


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
    what = sys.argv[1:] or ["events", "grid", "every", "spread", "placebo"]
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
