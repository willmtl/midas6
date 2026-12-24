"""Monthly crash put next to the final QQQ wheel, half sold when its bid reaches k x cost: is the take real?
Put bought at the ask on each month's first session (~dte days, strike nearest (1-otm) x QQQ, ratio x wheel equity in
notional), marked at its bid, sold at the bid at the next month's first session (or settled at expiry). Take: frac of
the lots sold at the bid on the first close where bid >= k x cost (delay: one session later at that day's bid).
Checks: (1) hedge alone vs take, k/frac/otm/dte/ratio grid; (2) each take: date, QQQ drawdown, take vs hold;
(3) placebo: sell frac after the same number of sessions as the real takes, in random months; (4) windows that drop
March 2020 (start 2020-06, 2021) with their own leverage frontier; (5) walk-forward of (k, frac, otm) by year.
Edge = CAGR minus the plain wheel at the constant leverage (0.5..1.6) with the same max DD, per window.
  deck-stack exec backend -- python -W ignore -m engine.experiments.wheel_crash_take
"""
import numpy as np
import pandas as pd

from engine.experiments import wheel as WH
from engine.experiments import wheel_batch4 as B

SESS, T, bt = B.SESS, B.T, B.bt
S = T.close.reindex(SESS)
FIRST = set(pd.Series(SESS, SESS).groupby(SESS.to_period("M")).first())
LEVS = np.round(np.arange(0.5, 1.61, 0.1), 2)
CURVES = {L: B.run(L)[0].reindex(SESS).ffill() for L in LEVS}
E0 = CURVES[1.0]
WINDOWS = {"all": "2020-03-02", "ex-Mar20": "2020-05-29", "2021+": "2020-12-31"}   # windows from the prior close (CAGR base)
SURF = {}


def surf(d):
    if d not in SURF:
        SURF[d] = T.surface(d, "P", bt.rate.get(d, 0))
    return SURF[d]


def edge(e, start):
    s = WH.stats(e[start:])
    f = [WH.stats(CURVES[L][start:]) for L in LEVS]
    dd, cg = np.array([-g["max_dd"] for g in f]), np.array([g["cagr"] for g in f])
    o = np.argsort(dd)
    return s, (s["cagr"] - np.interp(-s["max_dd"], dd[o], cg[o])) * 100


def overlay(otm=0.05, dte=30, ratio=0.5, k=None, frac=0.5, delay=0, at=None):
    """Dollar P&L curve of the crash put; at = {buy day: sessions after buy to take} replaces the k trigger (placebo)."""
    pnl, pos, prev, takes = pd.Series(0.0, SESS), None, 0.0, []
    for i, d in enumerate(SESS):
        s = surf(d)
        mark = 0.0
        if pos is not None:
            if d >= pos["exp"]:
                pnl[d] += max(pos["k"] - S[d], 0) * 100 * pos["n"] - prev; pos = None; prev = 0.0
            else:
                m = s[(s.strike == pos["k"]) & (s.expiration == pos["exp"])] if s is not None else []
                bid = m.iloc[0].bid if len(m) else None
                mark = bid * 100 * pos["n"] if bid is not None else prev
                if d in FIRST:
                    pnl[d] += mark - prev; pos = None; prev = mark = 0.0
                elif bid is not None and not pos["took"]:
                    if pos["hit"] is None and (k and bid >= k * pos["cost"] or at and i - pos["i"] == at.get(pos["d"], -1)):
                        pos["hit"] = i
                    if pos["hit"] is not None and i - pos["hit"] >= delay:
                        cut = max(1, round(frac * pos["n"])); pos["took"] = True
                        hold = max(pos["k"] - S[:min(pos["exp"], min(x for x in FIRST if x > d) if any(x > d for x in FIRST) else SESS[-1])].iloc[-1], 0)   # last session on/before (holiday expiry)
                        takes.append(dict(buy=pos["d"], take=d, sessions=i - pos["i"], mult=bid / pos["cost"], qqq_dd=S[d] / S[:d].iloc[-60:].max() - 1,
                                          take_usd=bid * 100 * cut, dollars_per_lot_vs_hold=(bid - hold) * 100))
                        pos["n"] -= cut; pnl[d] += mark - prev; prev = mark = bid * 100 * pos["n"]
                        if not pos["n"]:
                            pos = None
        if d in FIRST and pos is None and s is not None:
            c = s[(s.dte - dte).abs() == (s.dte - dte).abs().min()]
            c = c.iloc[(c.strike - (1 - otm) * S[d]).abs().argmin()]
            n = max(1, round(ratio * E0[d] / (100 * S[d])))
            pos = dict(k=c.strike, exp=c.expiration, n=n, cost=c.ask, took=False, hit=None, d=d, i=i)
            pnl[d] -= c.ask * 100 * n
            mark = c.bid * 100 * n
        if pos is not None:
            pnl[d] += mark - prev; prev = mark
    return E0 + pnl.cumsum(), takes


def line(name, e, takes):
    out = [f"{name:40s} takes {len(takes):3d}"]
    for w, st in WINDOWS.items():
        s, ed = edge(e, st)
        out.append(f"{w} {s['cagr'] * 100:5.2f}/{s['sharpe']:.2f}/{s['max_dd'] * 100:6.2f} e{ed:+5.2f}")
    print(" | ".join(out), flush=True)
    return e


def main():
    line("final wheel", E0, [])
    print("\n== 1. hedge alone vs take (30d, x0.5)")
    for otm in (0.03, 0.05, 0.08):
        line(f"{otm:.0%} OTM no take", *overlay(otm))
        for k in (1.5, 2, 2.5, 3, 4):
            for frac in (0.5, 1.0):
                line(f"{otm:.0%} OTM take {frac:.0%} at {k}x", *overlay(otm, k=k, frac=frac))
    print("\n== dte / ratio / delay at 2x and 3x, half")
    for otm in (0.03, 0.05):
        for k in (2, 3):
            for dte in (45, 60):
                line(f"{otm:.0%} {dte}d take 50% at {k}x", *overlay(otm, dte, k=k))
            for ratio in (0.25, 1.0):
                line(f"{otm:.0%} x{ratio} take 50% at {k}x", *overlay(otm, ratio=ratio, k=k))
            line(f"{otm:.0%} take 50% at {k}x, +1 session", *overlay(otm, k=k, delay=1))
    print("\n== 2. each take, 3% OTM 50% at 2x")
    e, tk = overlay(0.03, k=2)
    print(pd.DataFrame(tk).round(3).to_string())
    print("\n== 3. placebo: same holding sessions, random months (50% sold), 200 draws, 3% OTM")
    rng = np.random.default_rng(0)
    buys = sorted(FIRST)
    for k in (2, 3):
        er, tk = overlay(0.03, k=k)
        real = {w: edge(er, st)[1] for w, st in WINDOWS.items()}
        pl = {w: [] for w in WINDOWS}
        for _ in range(200):
            at = {buys[j]: t["sessions"] for j, t in zip(rng.choice(len(buys), len(tk), replace=False), tk)}
            ep = overlay(0.03, at=at)[0]
            for w, st in WINDOWS.items():
                pl[w].append(edge(ep, st)[1])
        print(f"  {k}x: " + " | ".join(f"{w} real {real[w]:+.2f} placebo mean {np.mean(pl[w]):+.2f} p {np.mean(np.array(pl[w]) >= real[w]):.3f}" for w in WINDOWS), flush=True)
    print("\n== 5. walk-forward: each year from 2021, the (k, frac, otm) with best Sharpe on all earlier days")
    cand = {(k, fr, o): overlay(o, k=k, frac=fr)[0] for o in (0.03, 0.05, 0.08) for k in (None, 1.5, 2, 3, 4) for fr in ((0.5, 1.0) if k else (0,))}
    cand[("none",)] = E0
    rets = {c: v.pct_change().fillna(0) for c, v in cand.items()}
    oos = []
    for y in range(2021, SESS[-1].year + 1):
        past = {c: WH.stats(v[:f"{y - 1}-12-31"])["sharpe"] for c, v in cand.items()}
        c = max(past, key=past.get)
        oos.append(rets[c][str(y)])
        print(f"  {y}: {c}")
    wf = (1 + pd.concat([pd.Series(0.0, [E0[:"2020"].index[-1]])] + oos)).cumprod()   # $1 base at the 2020 year-end close
    s, ed = edge(wf * E0["2020-12-31":].iloc[0], "2020-12-31")
    s0 = WH.stats(E0["2020-12-31":])
    print(f"  walk-forward 2021+ {s['cagr'] * 100:.2f}/{s['sharpe']:.2f}/{s['max_dd'] * 100:.2f} edge {ed:+.2f} vs wheel {s0['cagr'] * 100:.2f}/{s0['sharpe']:.2f}/{s0['max_dd'] * 100:.2f}")


if __name__ == "__main__":
    main()
