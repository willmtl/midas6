"""Seven add-ons to the final wheel (QQQ, 7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same,
mega-cap earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12. Each is judged against the final wheel
at the constant leverage with the same max drawdown (edge = CAGR minus that frontier CAGR).
  sess5   put expiry = the one nearest 5 trading sessions ahead instead of 7 calendar days (differs in holiday weeks)
  prob    put strike by the chain's implied P(finish ITM) = slope of neighbouring put mids, (P(K+) - P(K-)) / (K+ - K-),
          instead of |delta|; target swept so the assignment count matches the delta rule
  call1/2 calls on signal days expire 1 / 2 sessions ahead instead of 7 days (puts unchanged)
  front   put goes 14 days out when the 7-day ATM variance share of the 14-day total (iv7^2 T7 / iv14^2 T14) is above
          its trailing 252-day q-quantile
  collar  shares closing up `up` from the net basis with no call open: buy the put nearest basis x (1 + prot) and sell a
          `cd`-delta call, both ~30 days, same expiry (cd 0 = put only); repeats while the condition holds
  fly     short put with <= `n` sessions left and QQQ within `near` of its strike: buy put butterflies K-w / 2K / K+w
          (w = width x K) centred on the strike, `k` per short put, held to expiry, settled at intrinsic
  bps10   bull put spreads (short sd / long ld delta, back to back, bid/ask fills) only while a covered call is open,
          overlay as in wheel_held_spread.py; stress = extra loss on a -20% gap (spread width x k per 100 shares)
  deck-stack exec backend -- python -m engine.experiments.wheel_batch4 [idea ...]
"""
import dataclasses
import inspect
import sys

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

DT = lambda d, f, right, dte: dte          # expiry target override (calendar days) per idea
COL = FLY = None
SRC = inspect.getsource(WH.wheel)
PX = "px = lambda r, s=1: r.ask - fill * (r.ask - r.bid) if s > 0 else r.bid + fill * (r.ask - r.bid)\n"
REP = [
    ("cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0",
     "cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0; fl = []; " + PX.strip()),
    ("for o in (short, long):", "for o in (short, long, *fl):"),
    ('''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None\n''',
     '''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None
        for h in [h for h in fl if d >= h["exp_s"]]:
            fl.remove(h); cash += max(h["strike"] - S[d], 0) * 100 * h["n"]
'''),
    ("        if short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:   # no fills on a split day\n",
     '''        if FLY and short and short["right"] == "P" and not short.get("fly") and i + 1 < len(sess) and sess[i + 1] not in t.splits \\
                and np.searchsorted(sess, short["exp_s"]) - i <= FLY[0] and abs(S[d] / short["strike"] - 1) <= FLY[1]:
            f = sess[i + 1]; w = t.surface(f, "P", bt.rate[f]); short["fly"] = True
            w = w[(w.expiration == short["expiration"]) & np.isfinite(w.ask) & (w.ask > 0)] if w is not None else []
            if len(w):
                K = short["strike"]; legs = [(w.iloc[(w.strike - K * (1 + s * FLY[2])).abs().argmin()], m) for s, m in ((-1, 1), (0, -2), (1, 1))]
                if len({r.strike for r, _ in legs}) == 3:
                    n = max(1, round(FLY[3] * short["n"]))
                    for r, m in legs:
                        cash -= m * px(r, m) * 100 * n; fl.append(dict(strike=r.strike, n=m * n, exp_s=short["exp_s"]))
                    log.append((f, "fly"))
        if COL and sh and short is None and long is None and S[d] >= basis * (1 + COL[0]) and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            f = sess[i + 1]; ps = t.surface(f, "P", bt.rate[f])
            cr = pick(t.surface(f, "C", bt.rate[f]), COL[2], COL[3], (COL[2] - 0.1, COL[2] + 0.1), bt.cfg.costs) if COL[2] else None
            if ps is not None and (cr is not None or not COL[2]):
                ex = cr.expiration if cr is not None else ps.expiration.iloc[(ps.dte - COL[3]).abs().argmin()]
                w = ps[(ps.expiration == ex) & np.isfinite(ps.ask) & (ps.ask > 0) & (ps.strike < S[f])]
                if len(w):
                    w0 = w.iloc[(w.strike - basis * (1 + COL[1])).abs().argmin()]; n = sh // 100
                    k = np.searchsorted(sess, ex, side="right") - 1; xs = sess[min(max(k, i + 2), len(sess) - 1)]
                    cash -= px(w0) * 100 * n; long = dict(strike=w0.strike, n=n, exp_s=xs); log.append((f, "collar"))
                    if cr is not None:
                        short = dict(right="C", strike=cr.strike, expiration=ex, n=n, exp_s=xs, bid=cr.bid, spot=S[f]); cash += px(cr, -1) * 100 * n
        if short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:   # no fills on a split day
'''),
    ("else dte, (dl - 0.1, dl + 0.1)", "else DT(d, f, right, dte), (dl - 0.1, dl + 0.1)"),
    ('''* 100 * long["n"] if long else 0)\n''',
     '''* 100 * long["n"] if long else 0) + sum(max(h["strike"] - S[d], 0) * 100 * h["n"] for h in fl)\n'''),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
TIE = tied(lambda a, b: a if spread(a) <= spread(b) else b)
WH.pick = TIE
T = bt.t["QQQ"]
SESS = pd.DatetimeIndex([d for d in bt.sessions if d in T.close.index])
BLK = WH.earnings_block(SESS)
CALL = WH.rules(bt, "QQQ")["down+intra"]
IS, OOS = slice(None, "2023-12-31"), slice("2023-12-29", None)   # from the 2023 year-end close


def run(lev=1.0, dt=None, col=None, fly=None):
    WH.DT, WH.COL, WH.FLY = dt or (lambda d, f, right, dte: dte), col, fly
    return WH.wheel(bt, "QQQ", CALL, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, puts=~BLK, fill=0.5, lev=lev)


def sess_ahead(f, n):
    """Calendar days from fill session f to the session n trading sessions later."""
    j = SESS.searchsorted(f) + n
    return (SESS[min(j, len(SESS) - 1)] - f).days if j < len(SESS) else 7 * n // 5


GRID = {}


def frontier():
    for L in np.round(np.arange(1.0, 1.61, 0.1), 2):
        GRID[L] = WH.stats(run(L)[0])
    print("frontier: " + "  ".join(f"{L} {s['cagr'] * 100:.2f}/{s['sharpe']:.2f}/{s['max_dd'] * 100:.2f}" for L, s in GRID.items()))


def edge(s):
    dd, cg = np.array([-g["max_dd"] for g in GRID.values()]), np.array([g["cagr"] for g in GRID.values()])
    o = np.argsort(dd)   # np.interp needs ascending x
    return (s["cagr"] - np.interp(-s["max_dd"], dd[o], cg[o])) * 100


def show(name, e, log, extra=""):
    s = WH.stats(e)
    si, so = WH.stats(e[IS]), WH.stats(e[OOS])
    na = sum(l[1] == "assigned" for l in log)
    print(f"{name:34s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} | IS {si['cagr'] * 100:6.2f}/{si['sharpe']:.2f} "
          f"OOS {so['cagr'] * 100:6.2f}/{so['sharpe']:.2f} | edge {edge(s):+6.2f} | assigned {na:3d} {extra}", flush=True)
    return s


def puts_of(log):
    return pd.DataFrame([(l[0], l[2], l[3], pd.Timestamp(l[4])) for l in log if l[1] == "sold P"], columns=["f", "k", "bid", "exp"])


def idea_sess5(base):
    e, log = run(dt=lambda d, f, right, dte: sess_ahead(f, 5) if right == "P" else dte)
    show("sess5 puts (5 sessions)", e, log)
    a, b = puts_of(base[1]).set_index("f"), puts_of(log).set_index("f")
    j = a.join(b, rsuffix="5", how="inner")
    hol = np.asarray(j.index.map(lambda f: sess_ahead(f, 5) != 7), bool)
    diff = j.exp != j.exp5
    print(f"  common sale days {len(j)}, holiday-window sales {hol.sum()}, different expiry {diff.sum()} "
          f"(of which holiday {(diff & hol).sum()}); premium/day there: 7cd {(j.bid / (j.exp - j.index).dt.days)[diff].mean():.3f} "
          f"vs 5s {(j.bid5 / (j.exp5 - j.index).dt.days)[diff].mean():.3f}")
    for nm, m in (("holiday weeks", hol), ("normal weeks", ~hol)):
        print(f"  {nm}: sales {m.sum()}, mean bid 7cd {j.bid[m].mean():.3f} vs 5s {j.bid5[m].mean():.3f}, mean days 7cd "
              f"{(j.exp - j.index).dt.days[m].mean():.2f} vs 5s {(j.exp5 - j.index).dt.days[m].mean():.2f}")


def implied_prob(g):
    """|delta| replaced by the put-spread estimate of P(S_T < K), per expiry, from neighbouring mids."""
    out = []
    for _, h in g.groupby("expiration"):
        h = h.sort_values("strike"); m = ((h.bid + h.ask) / 2).values; k = h.strike.values
        p = np.full(len(h), np.nan)
        if len(h) >= 3:
            p[1:-1] = (m[2:] - m[:-2]) / (k[2:] - k[:-2])
        out.append(h.assign(delta=-np.clip(p, 0, 1)))
    return pd.concat(out).dropna(subset=["delta"])


def idea_prob(base):
    na0 = sum(l[1] == "assigned" for l in base[1])
    for tgt in (0.14, 0.16, 0.18, 0.20, 0.22, 0.24):
        def pk(surf, target, dte, rng, *a, **k):
            if surf is not None and not surf.empty and surf.right.iloc[0] == "P" and abs(target - 0.20) < 1e-9:
                surf = implied_prob(surf); target, rng = tgt, (tgt - 0.1, tgt + 0.1)
            return TIE(surf, target, dte, rng, *a, **k)
        WH.pick = pk
        e, log = run()
        WH.pick = TIE
        show(f"prob put target {tgt:.2f}", e, log, f"(delta rule {na0})")


def idea_calls(base):
    for n in (1, 2):
        e, log = run(dt=lambda d, f, right, dte: sess_ahead(f, n) if right == "C" else dte)
        nc = sum(l[1] == "sold C" for l in log); ca = sum(l[1] == "called away" for l in log)
        cb = np.mean([l[3] for l in log if l[1] == "sold C"])
        show(f"calls {n} session(s)", e, log, f"calls {nc} called away {ca} mean bid {cb:.2f}")
    nc = sum(l[1] == "sold C" for l in base[1]); cb = np.mean([l[3] for l in base[1] if l[1] == "sold C"])
    print(f"  base: calls {nc} called away {sum(l[1] == 'called away' for l in base[1])} mean bid {cb:.2f}")


def atm_iv(d, dte):
    s = bt.t["QQQ"].surface(d, "P", bt.rate.get(d, 0))
    if s is None or s.empty:
        return np.nan, np.nan
    ex = s.dte.unique(); b = ex[np.argmin(np.abs(ex - dte))]
    if abs(b - dte) > 3:
        return np.nan, np.nan
    g = s[s.dte == b]; r = g.iloc[(g.strike - g.spot).abs().argmin()]
    return r.iv, r["T"]


def put_stats(log, e):
    p = puts_of(log)
    days = sum((min(x, SESS[-1]) - f).days for f, x in zip(p.f, p.exp))
    return f"puts {len(p)} premium sum {p.bid.sum():.1f} cal-days at risk {days}"


def idea_front(base):
    sh = {}
    for d in SESS:
        a, b = atm_iv(d, 7), atm_iv(d, 14)
        sh[d] = a[0] ** 2 * a[1] / (b[0] ** 2 * b[1]) if np.isfinite(a[0] * b[0]) and b[1] > a[1] else np.nan
    sh = pd.Series(sh)
    print(f"  7d variance share of 14d: median {sh.median():.3f}, p90 {sh.quantile(.9):.3f}, missing {sh.isna().mean():.1%}")
    print(f"  base {put_stats(base[1], base[0])}")
    for q in (0.7, 0.8, 0.9):
        hi = sh > sh.rolling(252, min_periods=60).quantile(q).shift(1)
        e, log = run(dt=lambda d, f, right, dte: 14 if right == "P" and hi.get(d, False) else dte)
        show(f"front-week share > q{q:.1f}: 14d put", e, log, put_stats(log, e) + f" signal days {int(hi.sum())}")


def idea_collar(base):
    for up in (0.05, 0.08, 0.12):
        for prot in (0.0, 0.04):
            for cd in (0.0, 0.15, 0.25):
                if prot >= up:
                    continue
                e, log = run(col=(up, prot, cd, 30))
                show(f"collar up {up:.2f} put {prot:.2f} call {cd:.2f}", e, log, f"collars {sum(l[1] == 'collar' for l in log)}")


def idea_fly(base):
    for n, near in ((1, 0.01), (2, 0.01), (2, 0.02)):
        for width in (0.01, 0.02):
            for k in (0.25, 0.5):
                e, log = run(fly=(n, near, width, k))
                show(f"fly <= {n}s near {near:.2f} w {width:.2f} x{k}", e, log, f"flies {sum(l[1] == 'fly' for l in log)}")


def idea_bps10(base):
    from engine.backtest import pick
    e, log = base
    S = T.close.reindex(SESS)
    e = e.reindex(SESS).ffill()
    cov = pd.Series(False, SESS)
    for l in log:
        if l[1] == "sold C":
            cov[l[0]:pd.Timestamp(l[4])] = True
    print(f"  covered-call sessions {int(cov.sum())} of {len(SESS)}")
    for sd, ld in ((0.10, 0.02), (0.20, 0.10), (0.30, 0.10), (0.30, 0.15)):
        for dte in (7, 14):
            out, busy = [], None
            for d in SESS[cov.values]:
                if busy is not None and d <= busy:
                    continue
                surf = T.surface(d, "P", bt.rate.get(d, 0))
                o = pick(surf, sd, dte, (sd - 0.05, sd + 0.05), bt.cfg.costs)
                w = pick(surf, ld, dte, (max(ld - 0.04, 0.01), ld + 0.04), bt.cfg.costs)
                if o is None or w is None or w.expiration != o.expiration or w.strike >= o.strike or pd.Timestamp(o.expiration) > SESS[-1]:
                    continue
                xs = SESS[SESS.searchsorted(pd.Timestamp(o.expiration), side="right") - 1]; busy = xs; sx = S[xs]
                out.append((d, xs, o.bid - max(o.strike - sx, 0) - (w.ask - max(w.strike - sx, 0)), (o.strike - w.strike) / S[d]))
            for k in (1, 2):
                f = pd.Series(1.0, SESS)
                for d, xs, p, _ in out:
                    f[xs:] *= 1 + k * p * (e[d] / S[d]) / e[xs]
                g = e * f
                st = max((k * wd for *_, wd in out), default=0)
                show(f"bps on covered call {sd:.2f}/{ld:.2f} {dte}d x{k}", g, log,
                     f"spreads {len(out)} win {np.mean([p > 0 for _, _, p, _ in out]):.0%} stress -20% gap extra {st:.1%} of equity")


def main():
    ideas = sys.argv[1:] or ["sess5", "prob", "calls", "front", "collar", "fly", "bps10"]
    frontier()
    base = run()
    show("final wheel", *base)
    for i in ideas:
        print(f"\n== {i}")
        globals()[f"idea_{i}"](base)


if __name__ == "__main__":
    main()
