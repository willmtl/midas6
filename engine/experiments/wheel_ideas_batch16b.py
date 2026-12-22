"""Wheel ideas batch 16: ten add-ons vs the final QQQ wheel (32.63 CAGR / 1.83 Sharpe / -10.78% DD), 2020-03 to 2026-12.
Helpers, base run and fills from wheel_ideas_batch8; add-on legs pay $0.65 per contract per trade, mid fills, marked at
EOD mid (intrinsic at expiry).
  1 trail     put whose close ask fell to <= a x premium, then rebounds to >= b x premium (no +roll): buy back next session
              (mid + fee), then resell as usual or wait to the old expiry; vs hold and vs take at a x at once.
  2 tieup     which put setups leave shares held >= 20 sessions after assignment (below 50d SMA, 20d DD > 5%, RV high);
              puts sized lo on those days, hi elsewhere, same mean exposure on put-decision days as fixed 1x.
  3 disagree  paper wheels at 0.19 / 0.21 delta; when one holds shares and the other is flat, new put at x size;
              vs a constant size with the same mean exposure.
  4 upcall    QQQ up >= 1 / 1.5% and 7d 3% OTM call IV up vs flat/down: buy 7d 0.50/0.25 call spread, hold to expiry.
  5 auction   NOII imbalance history not available; proxy: QQQ 15:30 -> 15:55 move on base put-sale days, same contract
              sold at 15:30 / 15:45 / 15:55 (5-min chain mid) vs the close mid.
  6 fund      single-name 30d 0.25-delta put IV / QQQ's in the top third of its past: QQQ 3%/10% OTM bear put spread
              part-funded (50% of debit) by put spreads (0.25 delta / 5% lower) on the 3 richest of 6 mega caps.
  7 oil       USO 20d >= +10% and TLT 20d <= -3%: USO 30d 0.40/0.15 call spread vs QQQ 30d 0.30/0.10 put spread, held
              to expiry, vs the wheel's P&L over the same window.
  8 callearn  covered call spanning a mega-cap report: same debit (20% of the call premium) on that name's 0.40/0.15
              call spread vs a QQQ call 2% above our strike, same expiry; recovery on positive reactions.
  9 gamma     QQQ 30d ATM IV in its bottom 20% (past 252): long 14d ATM straddle, delta-hedged at the close when |delta|
              > band (shares $0.01/sh all-in) vs untouched.
 10 replay    for 1-3: snapshot the base state (cash, shares, open option) before each put decision, run base and new
              rule 40 sessions from it, compare end equity per cycle (all and non-overlapping).
  deck-stack exec backend -- python -m engine.experiments.wheel_ideas_batch16b [trail tieup disagree upcall auction fund oil callearn gamma]"""
import dataclasses
import sys
from collections import defaultdict

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments import wheel_ideas_batch8 as B
from engine.live.tiebreak import spread, tied

FEE, buy, sell, mid = B.FEE, B.buy, B.sell, B.mid
MEGA = ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
SRC = B.SRC
REP = [
    ('''    cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0''',
     '''    cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0
    if INIT is not None:
        cash, sh, short, basis = INIT[0], INIT[1], dict(INIT[2]) if INIT[2] else None, INIT[3]'''),
    ('''        xp = rt = False; rx = None''',
     '''        xp = rt = False; rx = None
        if SNAP is not None:
            SNAP[d] = (cash, sh, dict(short) if short else None, basis)'''),
    ('''        if take and short and short["right"] in take_rights''',
     '''        if TRAIL and short and short["right"] == "P" and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            q = quote(t, bt, d, short)
            if q is not None:
                short["lo"] = min(short.get("lo", np.inf), q.ask)
                qf = fquote(t, bt, sess[i + 1], short) if short["lo"] <= TRAIL[0] * short["bid"] and q.ask >= TRAIL[1] * short["bid"] else None
                if qf is not None:
                    cash -= (qf.ask - fill * (qf.ask - qf.bid) + FEE / 100) * 100 * short["n"]; log.append((d, "trail"))
                    cool = max(cool, sess.index(short["exp_s"]) if TRAIL[2] and short["exp_s"] in sess else 0); short = None
        if take and short and short["right"] in take_rights'''),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
WH.__dict__.update(TRAIL=None, INIT=None, SNAP=None)
X = SNAPS = None            # X: Backtest with the extra tickers (items 4-9 legs); SNAPS: base state before each session


def run(trail=None, **kw):
    WH.TRAIL = trail
    try:
        return B.run(**kw)
    finally:
        WH.TRAIL = None


def T_(tk):
    return X.t[tk]


def surf(tk, d, right, dte, lo, hi):
    s = T_(tk).surface(d, right, X.rate[d])
    if s is None or s.empty:
        return None
    u = np.sort(s.dte.unique()); e = u[np.argmin(np.abs(u - dte))]
    return None if e < lo or e > hi else s[s.dte == e].assign(ad=lambda g: g.delta.abs())


def legx(tk, pnl, d0, right, K, exp, q):
    """One option leg on tk held to expiry: adds its daily $ P&L to pnl (q contracts, + long); returns (total $, entry $)."""
    T = T_(tk); S = T.close
    es = B.exp_s(exp); qt = T.quote(d0, right, K, exp)
    if qt is None or es <= d0 or pd.Timestamp(exp) > B.SESS[-1]:   # expiry past the data end: no settlement close
        return None
    cost = q * (buy(qt) if q > 0 else sell(qt)) + abs(q) * FEE / 100
    v = prev = q * mid(qt)                                 # entry marked at mid: day-0 P&L = mid - fill - fee
    pnl[d0] += (prev - cost) * 100
    for d in B.SESS[B.SESS.get_loc(d0) + 1:B.SESS.get_loc(es) + 1]:
        if d not in S.index:
            continue
        q1 = None if d == es else T.quote(d, right, K, exp)
        if q1 is None and d != es:   # quote gap before expiry (e.g. 2023-12-27/28): carry the last mark, not intrinsic
            continue
        v = q *(WH_intr(right, K, S[d]) if q1 is None else mid(q1))
        pnl[d] += (v - prev) * 100; prev = v
    return (v - cost) * 100, cost * 100


def WH_intr(right, K, s):
    return max(K - s, 0) if right == "P" else max(s - K, 0)


def spread2(tk, d, right, rows, qs, scale=1.0):
    """Multi-leg package from surface rows held to expiry; returns ($ pnl Series, total P&L, net debit) for scale lots."""
    pnl, tot, deb = defaultdict(float), 0.0, 0.0
    for r, q in zip(rows, qs):
        o = legx(tk, pnl, d, right, r.strike, r.expiration, q * scale)
        if o is None:
            return None
        tot += o[0]; deb += o[1]
    return pd.Series(pnl, dtype=float).sort_index(), tot, deb


def fix_leg_entry():
    """legx marks day 0 at mid: first-day P&L = mid - fill - fee (the loop starts the day after)."""


def overlay_rows(e0, ev, label, frac):
    """Overlay of event P&L scaled so each event's debit = frac x base equity on its entry day."""
    tot = pd.Series(0.0, index=e0.index)
    for d, p, deb in ev:
        if deb > 0:
            tot = tot.add(p * frac * e0[d] / deb, fill_value=0)
    B.row(label, B.overlay(e0, tot))


def hold_state(log):
    v = pd.Series(np.nan, B.SESS)
    for l in log:
        if l[1] == "assigned":
            v[l[0]] = 1
        elif l[1] in ("called away", "sold", "stopped"):
            v[l[0]] = 0
    return v.ffill().fillna(0).astype(bool)


def decisions(log):
    """Session before each base put fill (the put-decision day)."""
    return [B.nxt(l[0], -1) for l in log if l[1] == "sold P" and B.nxt(l[0], -1) is not None]


def matched(mask, dec, x):
    """lev x on mask days, the rest set so the mean lev over decision days stays 1."""
    p = mask.reindex(dec).fillna(False).mean()
    hi = (1 - p * x) / (1 - p) if p < 1 else 1
    return pd.Series(np.where(mask, x, hi), B.SESS), p, hi


# ------------------------------------------------------------------ 10 replay from identical state
class Sub:
    def __init__(s, ss):
        s.t, s.rate, s.cfg, s.sessions = B.BT.t, B.BT.rate, B.BT.cfg, ss


def replay(label, kw, starts, H=40):
    out = []
    for d0 in starts:
        if d0 not in SNAPS:
            continue
        i = B.SESS.get_loc(d0); ss = list(B.SESS[i:i + H])
        if len(ss) < H:
            continue
        r = []
        for k in ({}, kw):
            WH.INIT, WH.TRAIL = SNAPS[d0], k.get("trail")
            try:
                e, _ = WH.wheel(Sub(ss), "QQQ", B.CALLS, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~B.BLK,
                                fill=0.5, **{a: b for a, b in k.items() if a != "trail"})
            finally:
                WH.INIT = WH.TRAIL = None
            r.append(e.iloc[-1] / e.iloc[0])
        out.append(dict(d=d0, x=np.log(r[1] / r[0])))
    x = pd.DataFrame(out).set_index("d").x
    nz = x[x.abs() > 1e-9]
    no, last = [], None
    for d in x.index:
        if last is None or B.SESS.get_loc(d) - B.SESS.get_loc(last) >= H:
            no.append(d); last = d
    xn = x[no]
    top = nz.abs().sort_values().index[-1] if len(nz) else None
    print(f"  replay {label:34s} cycles {len(x):3d} differ {len(nz):3d} win {(nz > 0).mean() * 100 if len(nz) else 0:3.0f}% "
          f"mean {x.mean() * 1e4:6.1f}bp t {B.tstat(x):5.2f} | non-overlap n {len(xn)} mean {xn.mean() * 1e4:6.1f}bp t {B.tstat(xn):5.2f} "
          f"| 20-22 {x[:'2022'].mean() * 1e4:6.1f} 23+ {x['2023':].mean() * 1e4:6.1f} | top cycle {top.date() if top is not None else '-'} "
          f"{(nz[top] / nz.sum() * 100 if top is not None and nz.sum() else 0):4.0f}% of sum", flush=True)


# ------------------------------------------------------------------ 1 trailing buyback
def trail(e0, log):
    B.head("1 trailing buyback on profitable puts (mid + $0.65/contract), +roll first")
    B.row("base", e0)
    dec = decisions(log)
    for lab, tr in (("trail 0.60 -> 0.80, resell", (0.6, 0.8, False)), ("trail 0.60 -> 0.80, wait to old expiry", (0.6, 0.8, True)),
                    ("trail 0.50 -> 0.70, resell", (0.5, 0.7, False)), ("trail 0.70 -> 0.85, resell", (0.7, 0.85, False)),
                    ("trail 0.40 -> 0.60, resell", (0.4, 0.6, False)),
                    ("take at 0.60 at once, resell", (0.6, 0.0, False)), ("take at 0.60 at once, wait", (0.6, 0.0, True))):
        e, lg = run(trail=tr)
        B.row(lab, e, f"events {sum(l[1] == 'trail' for l in lg)}")
        replay(lab, dict(trail=tr), dec)


# ------------------------------------------------------------------ 2 tie-up risk sizing
def tieup(e0, log):
    S = B.S
    B.head("2 size puts by tie-up risk (shares still held 20 sessions after assignment)")
    sma = S.rolling(50).mean(); rv = S.pct_change().rolling(20).std()
    F = {"below 50d SMA": S < sma, "20d DD > 5%": S / S.rolling(20).max() - 1 < -0.05,
         "RV20 > past-yr median": rv > rv.rolling(252, min_periods=60).median()}
    F["below SMA or DD"] = F["below 50d SMA"] | F["20d DD > 5%"]
    ends = [(l[0]) for l in log if l[1] in ("called away", "sold", "stopped")]
    rows = []
    for p in B.puts(log):
        d = B.nxt(p["f"], -1)
        if d is None:
            continue
        long_ = False
        if p["how"] == "assigned":
            a = p["es"]; c = next((x for x in ends if x >= a), B.SESS[-1])
            long_ = B.SESS.get_loc(c) - B.SESS.get_loc(a) >= 20
        rows.append(dict(d=d, long=long_, ass=p["how"] == "assigned", **{k: bool(v.get(d, False)) for k, v in F.items()}))
    r = pd.DataFrame(rows).set_index("d")
    print(f"  put decisions {len(r)}, assigned {r.ass.sum()}, tie-up >= 20 sessions {r.long.sum()} ({r.long.mean() * 100:.1f}%)")
    for k in F:
        for h, sl in (("all", slice(None)), ("20-22", slice(None, "2022")), ("23+", slice("2023", None))):
            x = r.loc[sl]
            print(f"   {k:24s} {h:5s} on {x[k].mean() * 100:4.0f}% of puts | P(tie-up) on {x[x[k]].long.mean() * 100:5.1f}% "
                  f"off {x[~x[k]].long.mean() * 100:5.1f}% (n on {x[k].sum()}, tie-ups on {x[x[k]].long.sum()} / off {x[~x[k]].long.sum()})")
    dec = list(r.index)
    for k in ("below 50d SMA", "20d DD > 5%", "below SMA or DD"):
        for x in (0.5, 0.75):
            lev, p, hi = matched(F[k].reindex(B.SESS).fillna(False), dec, x)
            e, _ = run(lev=lev)
            B.row(f"{k} x{x} else x{hi:.2f}", e, f"(on {p * 100:.0f}% of decisions)")
            replay(f"{k} x{x}", dict(lev=lev), dec)
        lev, p, hi = matched(~F[k].reindex(B.SESS).fillna(False), dec, 0.5)
        B.row(f"placebo: x0.5 when NOT {k}", run(lev=lev)[0])
    # Sharpe up but CAGR down: compare levered to the base's CAGR / DD against constant leverage
    B.head("2b below 50d SMA sizing levered up vs constant leverage (Sharpe at matched CAGR / DD)")
    for x in (0.5, 0.75):
        lev = matched(F["below 50d SMA"].reindex(B.SESS).fillna(False), dec, x)[0]
        for k in (1.0, 1.25, 1.5, 1.75):
            B.row(f"below 50d x{x} rule, all x{k}", run(lev=lev * k)[0])
    for k in (0.75, 1.0, 1.15, 1.25, 1.5):
        B.row(f"constant lev {k}", run(lev=k)[0])


# ------------------------------------------------------------------ 3 0.19 / 0.21 disagreement
def disagree(e0, log):
    B.head("3 paper wheels at 0.19 / 0.21 delta: smaller put when one holds shares and the other is flat")
    B.row("base 0.20", e0)
    e19, l19 = B.run.__wrapped__(pd_=0.19) if hasattr(B.run, "__wrapped__") else WH.wheel(B.BT, "QQQ", B.CALLS, True, pd_=0.19, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~B.BLK, fill=0.5)
    e21, l21 = WH.wheel(B.BT, "QQQ", B.CALLS, True, pd_=0.21, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~B.BLK, fill=0.5)
    B.row("paper 0.19", e19); B.row("paper 0.21", e21)
    D = hold_state(l19) != hold_state(l21)
    dec = decisions(log)
    print(f"  disagree on {D.mean() * 100:.1f}% of sessions, {D.reindex(dec).mean() * 100:.1f}% of put decisions")
    for x in (0.0, 0.5, 0.75):
        lev, p, _ = matched(D, dec, x)
        lev = pd.Series(np.where(D, x, 1.0), B.SESS); c = 1 - (1 - x) * p
        B.row(f"x{x} on disagreement", run(lev=lev)[0])
        B.row(f"constant x{c:.3f} (same mean)", run(lev=c)[0])
        replay(f"disagree x{x} vs base", dict(lev=lev), dec)
        replay(f"disagree x{x} vs const {c:.3f}", dict(lev=lev), dec) if False else None
    # random placebo with the same frequency
    rng = np.random.default_rng(0); res = []
    for _ in range(20):
        m = pd.Series(rng.random(len(B.SESS)) < D.mean(), B.SESS)
        res.append(WH.stats(run(lev=pd.Series(np.where(m, 0.5, 1.0), B.SESS))[0])["sharpe"])
    print(f"  random-day x0.5 placebo Sharpe mean {np.mean(res):.3f} sd {np.std(res):.3f}")


# ------------------------------------------------------------------ 4 call spread when QQQ and call IV rise together
def upcall(e0):
    B.head("4 7d 0.50/0.25 call spread after strong up days, by change in 7d 3% OTM call IV")
    S = X.t["QQQ"].close
    ev, busy = [], None
    for d in B.SESS[1:]:
        p = B.nxt(d, -1); r = S[d] / S[p] - 1
        if r < 0.01 or (busy is not None and d <= busy):   # one spread open at a time: non-overlapping t-stats
            continue
        s, s0 = surf("QQQ", d, "C", 7, 4, 12), surf("QQQ", p, "C", 7, 4, 12)
        if s is None or s0 is None:
            continue
        iv = lambda g, spot: B.nearest(g.assign(m=g.strike / spot), "m", 1.03).iv
        div = (iv(s, S[d]) - iv(s0, S[p])) * 100
        a, b = B.nearest(s, "ad", 0.50), B.nearest(s, "ad", 0.25)
        o = spread2("QQQ", d, "C", [a, b], [1, -1])
        if o is None or a.strike >= b.strike or o[2] <= 0:
            continue
        ev.append(dict(d=d, r=r, div=div, ret=o[1] / o[2], p=o[0], deb=o[2])); busy = B.exp_s(a.expiration)
    ev = pd.DataFrame(ev)
    for th in (0.01, 0.015):
        x = ev[ev.r >= th]
        B.summary(f"QQQ >= {th * 100:.1f}%: all", x.ret)
        B.summary(f"  call IV up > 0.5 pt", x[x["div"] > 0.5].ret)
        B.summary(f"  call IV flat/down <= 0", x[x["div"] <= 0].ret)
        for h, sl in (("20-22", slice(None, "2022")), ("23+", slice("2023", None))):
            y = x.set_index("d").loc[sl]
            B.summary(f"    {h} up / flat", y[y["div"] > 0.5].ret, f"vs {y[y['div'] <= 0].ret.mean() * 100:.1f}%")
    B.row("base", e0)
    for th in (0.01, 0.015):
        x = ev[(ev.r >= th) & (ev["div"] > 0.5)]
        overlay_rows(e0, list(zip(x.d, x.p, x.deb)), f"overlay IV-up >= {th * 100:.1f}% debit 1%", 0.01)
        x = ev[(ev.r >= th) & (ev["div"] <= 0)]
        overlay_rows(e0, list(zip(x.d, x.p, x.deb)), f"overlay IV-flat >= {th * 100:.1f}% debit 1%", 0.01)


# ------------------------------------------------------------------ 5 auction proxy
def auction(e0, log):
    B.head("5 closing-auction proxy: same put sold at 15:30 / 15:45 / 15:55 vs the close (mid), % of premium")
    print("  Nasdaq NOII imbalance history: not in the cache and not free -> untestable; stock move used as the proxy")
    ev = []
    for l in log:
        if l[1] != "sold P":
            continue
        f, K, exp = l[0], l[2], l[4]
        c, b, q = B.c5(f, exp), B.bars5(f), B.T.quote(f, "P", K, exp)
        if c is None or b is None or q is None or "15:50" not in b.index or "15:25" not in b.index:
            continue
        mv = b.close["15:50"] / b.close["15:25"] - 1
        row = dict(d=f, mv=mv)
        for hm in ("15:30", "15:45", "15:55"):
            qq = B.q5(c, hm, "P", K)
            row[hm] = (mid(qq) - mid(q)) / mid(q) if qq is not None and mid(q) > 0 else np.nan
        ev.append(row)
    ev = pd.DataFrame(ev)
    print(f"  base put sales with 5-min quotes {len(ev)}; > 0 = selling at that time beats the close")
    for lab, m in (("all", ev.mv == ev.mv), ("QQQ 15:30-15:55 <= -0.25%", ev.mv <= -0.0025), ("QQQ 15:30-15:55 <= -0.5%", ev.mv <= -0.005),
                   ("QQQ 15:30-15:55 >= +0.25%", ev.mv >= 0.0025)):
        for hm in ("15:30", "15:45", "15:55"):
            B.summary(f"{lab} sell {hm}", ev[m][hm])


# ------------------------------------------------------------------ 6 constituent-funded QQQ hedge
def fund(e0):
    B.head("6 QQQ 3%/10% bear put spread, 50% funded by 0.25-delta / 5%-lower put spreads on the 3 richest mega caps")
    rat = {}
    for d in B.SESS:
        q = surf("QQQ", d, "P", 30, 20, 45)
        if q is None:
            continue
        ivq = B.nearest(q, "ad", 0.25).iv; ivs = {}
        for k in MEGA:
            if d in T_(k).close.index:
                s = surf(k, d, "P", 30, 20, 45)
                if s is not None:
                    ivs[k] = B.nearest(s, "ad", 0.25).iv / ivq
        if len(ivs) >= 4:
            rat[d] = ivs
    R = pd.Series({d: np.mean(list(v.values())) for d, v in rat.items()})
    hi = R > R.expanding(120).quantile(2 / 3).shift()
    S = X.t["QQQ"].close
    ev, busy = [], None
    for d in R.index:
        if busy is not None and d <= busy:
            continue
        q = surf("QQQ", d, "P", 30, 20, 45)
        a, b = B.nearest(q, "strike", 0.97 * S[d]), B.nearest(q, "strike", 0.90 * S[d])
        hq = spread2("QQQ", d, "P", [a, b], [1, -1])
        if hq is None or hq[2] <= 0:
            continue
        busy = B.exp_s(a.expiration)
        names = sorted(rat[d], key=rat[d].get)[-3:]; legs, ok = [], True
        for k in names:
            s = surf(k, d, "P", 30, 20, 45); sp = T_(k).close[d]
            sa = B.nearest(s, "ad", 0.25); lb = B.nearest(s, "strike", sa.strike * 0.95)
            o = spread2(k, d, "P", [sa, lb], [-1, 1]) if lb.strike < sa.strike else None
            if o is None or o[2] >= 0:
                ok = False; break
            gap = (max(sa.strike - sp * 0.8, 0) - max(lb.strike - sp * 0.8, 0)) * 100 + o[2]   # 20% gap loss per lot
            legs.append((o, gap))
        if not ok:
            continue
        cr = -sum(o[2] for o, _ in legs); sc = 0.5 * hq[2] / cr
        npnl = sum(o[1] for o, _ in legs) * sc
        p_all = hq[0]
        for o, _ in legs:
            p_all = p_all.add(o[0] * sc, fill_value=0)
        gap = max(g for _, g in legs) * sc
        es = busy
        ev.append(dict(d=d, sig=bool(hi.get(d, False)), alone=hq[1] / hq[2], pkg=(hq[1] + npnl) / hq[2], names=npnl / hq[2],
                       gap=gap / hq[2], wheel=e0[es] / e0[d] - 1 if d in e0.index and es in e0.index else np.nan,
                       p_alone=hq[0], p_pkg=p_all, deb=hq[2], net=0.5 * hq[2]))
    ev = pd.DataFrame(ev)
    for lab, m in (("rich (top third)", ev.sig), ("not rich", ~ev.sig)):
        x = ev[m]
        B.summary(f"{lab}: QQQ spread alone /$ debit", x.alone)
        B.summary(f"{lab}: package /$ QQQ debit", x.pkg)
        B.summary(f"{lab}: name spreads /$ QQQ debit", x.names, f"worst {x.names.min() * 100:.0f}%")
        print(f"    one-name -20% gap stress: worst {x.gap.max() * 100:.0f}% of the QQQ debit; package net debit 50%")
        if m.sum() > 3:
            print(f"    corr with wheel window return: alone {x.alone.corr(x.wheel):.2f} package {x.pkg.corr(x.wheel):.2f}; "
                  f"wheel-down windows n {(x.wheel < 0).sum()} alone {x[x.wheel < 0].alone.mean() * 100:.0f}% pkg {x[x.wheel < 0].pkg.mean() * 100:.0f}%")
    B.row("base", e0)
    x = ev[ev.sig]
    overlay_rows(e0, list(zip(x.d, x.p_alone, x.deb)), "QQQ spread alone, rich, debit 1%", 0.01)
    overlay_rows(e0, list(zip(x.d, x.p_pkg, x.deb)), "package, rich, QQQ debit 1%", 0.01)


# ------------------------------------------------------------------ 7 oil shock hedge
def oil(e0):
    B.head("7 oil + yields up (USO 20d >= +10%, TLT 20d <= -3%): USO call spread vs QQQ put spread")
    U, L = X.t["USO"].close, X.t["TLT"].close
    sig = (U.pct_change(20) >= 0.10) & (L.pct_change(20) <= -0.03)
    sig = sig[sig.index >= "2020-07-01"]
    print(f"  signal sessions {int(sig.sum())}")
    ev, busy = [], None
    for d in sig[sig].index:
        if d not in B.SESS or (busy is not None and d <= busy):
            continue
        u, q = surf("USO", d, "C", 30, 20, 45), surf("QQQ", d, "P", 30, 20, 45)
        if u is None or q is None:
            continue
        ua, ub = B.nearest(u, "ad", 0.40), B.nearest(u, "ad", 0.15)
        qa, qb = B.nearest(q, "ad", 0.30), B.nearest(q, "ad", 0.10)
        ou = spread2("USO", d, "C", [ua, ub], [1, -1]) if ua.strike < ub.strike else None
        oq = spread2("QQQ", d, "P", [qa, qb], [1, -1]) if qa.strike > qb.strike else None
        if ou is None or oq is None or ou[2] <= 0 or oq[2] <= 0:
            continue
        busy = max(B.exp_s(ua.expiration), B.exp_s(qa.expiration))
        es = B.exp_s(qa.expiration)
        w = e0[es] - e0[d]
        ev.append(dict(d=d, uso=ou[1] / ou[2], qqq=oq[1] / oq[2], wheel=w / e0[d], hu=ou[1] / ou[2] * 0.01 * e0[d],
                       hq=oq[1] / oq[2] * 0.01 * e0[d], w=w, pu=ou[0], pq=oq[0], du=ou[2], dq=oq[2]))
    ev = pd.DataFrame(ev)
    if ev.empty:
        print("  no episodes"); return
    print(ev[["d", "uso", "qqq", "wheel"]].round(3).to_string(index=False))
    B.summary("USO call spread /$ debit", ev.uso); B.summary("QQQ put spread /$ debit", ev.qqq)
    lo = ev[ev.w < 0]
    if len(lo):
        print(f"  wheel-loss episodes {len(lo)}: wheel lost ${-lo.w.sum():,.0f}; at 1% debit USO offset {lo.hu.sum() / -lo.w.sum() * 100:.0f}% "
              f"QQQ offset {lo.hq.sum() / -lo.w.sum() * 100:.0f}%")
    print(f"  all episodes at 1% debit: USO ${ev.hu.sum():,.0f} QQQ ${ev.hq.sum():,.0f}, wheel ${ev.w.sum():,.0f}")
    B.row("base", e0)
    overlay_rows(e0, list(zip(ev.d, ev.pu, ev.du)), "USO call spread 1% debit", 0.01)
    overlay_rows(e0, list(zip(ev.d, ev.pq, ev.dq)), "QQQ put spread 1% debit", 0.01)


# ------------------------------------------------------------------ 8 covered call over a mega-cap report
def callearn(e0, log):
    B.head("8 covered call spanning a mega-cap report: name 0.40/0.15 call spread vs QQQ call 2% above, debit 20% of call premium")
    ev = {k: pd.to_datetime(data.earnings(k).report_date) for k in MEGA}
    S = X.t["QQQ"].close; out = []
    for l in log:
        if l[1] != "sold C":
            continue
        f, K, bid, exp, n = l[0], l[2], l[3], l[4], l[5]; es = B.exp_s(exp)
        hit = [(k, r) for k in MEGA for r in ev[k] if f <= r < es]
        if not hit:
            continue
        k, r = hit[0]
        C = T_(k).close
        if f not in C.index:
            continue
        s = surf(k, f, "C", (es - f).days + 3, (es - f).days, (es - f).days + 14)
        q = X.t["QQQ"].surface(f, "C", X.rate[f]); q = q[q.expiration == exp] if q is not None else None
        if s is None or q is None or q.empty:
            continue
        a, b = B.nearest(s, "ad", 0.40), B.nearest(s, "ad", 0.15)
        w = B.nearest(q, "strike", K * 1.02)
        on = spread2(k, f, "C", [a, b], [1, -1]) if a.strike < b.strike else None
        oq = spread2("QQQ", f, "C", [w], [1])
        if on is None or oq is None or on[2] <= 0 or oq[2] <= 0:
            continue
        budget = 0.2 * bid * 100 * n
        rb, ra = C[:r - pd.Timedelta(days=1)], C[r + pd.Timedelta(days=1):]
        if rb.empty or ra.empty:
            continue
        react = ra.iloc[0] / rb.iloc[-1] - 1
        lost = max(S[es] - K, 0) * 100 * n
        out.append(dict(d=f, k=k, react=react, name=on[1] / on[2], qqq=oq[1] / oq[2], rn=on[1] / on[2] * budget,
                        rq=oq[1] / oq[2] * budget, lost=lost, pn=on[0] * budget / on[2], pq=oq[0] * budget / oq[2]))
    x = pd.DataFrame(out)
    if x.empty:
        print("  no calls over reports"); return
    print(f"  covered calls spanning a report: {len(x)} (positive reactions {(x.react > 0).sum()})")
    for lab, m in (("all", x.react == x.react), ("reaction > 0", x.react > 0), ("reaction > +3%", x.react > 0.03), ("reaction <= 0", x.react <= 0)):
        y = x[m]
        B.summary(f"{lab}: name call spread /$", y.name)
        B.summary(f"{lab}: QQQ upside wing /$", y.qqq)
        if y.lost.sum() > 0:
            print(f"    call-away loss above strike ${y.lost.sum():,.0f}; recovered name {y.rn.sum() / y.lost.sum() * 100:.0f}% QQQ {y.rq.sum() / y.lost.sum() * 100:.0f}%")
    B.row("base", e0)
    for lab, col in (("name call spread", "pn"), ("QQQ upside wing", "pq")):
        tot = pd.Series(0.0, index=e0.index)
        for p in x[col]:
            tot = tot.add(p, fill_value=0)
        B.row(f"overlay {lab}", B.overlay(e0, tot))


# ------------------------------------------------------------------ 9 delta-hedged long straddle
def gamma(e0):
    B.head("9 long 14d ATM QQQ straddle in low IV (30d ATM IV bottom 20% of past 252), hedged at the close vs untouched")
    T = X.t["QQQ"]; S = T.close
    atm = {}
    for d in B.SESS:
        s = surf("QQQ", d, "C", 30, 20, 45)
        if s is not None:
            atm[d] = B.nearest(s, "strike", S[d]).iv
    A = pd.Series(atm)
    low = A <= A.rolling(252, min_periods=120).quantile(0.2).shift()
    res, busy = [], None
    for regime, msk in (("low IV", low), ("every 10th session (control)", pd.Series(np.arange(len(A)) % 10 == 0, A.index))):
        busy = None
        for d in msk[msk].index:
            if busy is not None and d <= busy:
                continue
            c, p = surf("QQQ", d, "C", 14, 10, 21), surf("QQQ", d, "P", 14, 10, 21)
            if c is None or p is None:
                continue
            K = B.nearest(c, "strike", S[d]).strike; exp = B.nearest(c, "strike", S[d]).expiration
            qc, qp = T.quote(d, "C", K, exp), T.quote(d, "P", K, exp)
            if qc is None or qp is None:
                continue
            if pd.Timestamp(exp) > B.SESS[-1]:        # expiry past the data end: no settlement close
                continue
            es = B.exp_s(exp); busy = es
            deb = (buy(qc) + buy(qp)) * 100 + 2 * FEE
            days = B.SESS[B.SESS.get_loc(d):B.SESS.get_loc(es) + 1]
            payoff = abs(S[es] - K) * 100
            row = dict(d=d, regime=regime, plain=(payoff - deb) / deb)
            for band in (0.0, 0.05, 0.10, 0.20):
                h, hp, cost = 0.0, 0.0, 0.0
                for j, dd in enumerate(days[:-1]):
                    sc, sp = surf("QQQ", dd, "C", (exp - dd).days, 0, 60), surf("QQQ", dd, "P", (exp - dd).days, 0, 60)
                    rc = sc[(sc.strike == K) & (sc.expiration == exp)] if sc is not None else []
                    rp = sp[(sp.strike == K) & (sp.expiration == exp)] if sp is not None else []
                    if len(rc) and len(rp):
                        dlt = (rc.delta.iloc[0] + rp.delta.iloc[0]) * 100
                        if abs(dlt + h) > band * 100:
                            cost += abs(-dlt - h) * 0.01; h = -dlt
                    hp += h * (S[days[j + 1]] - S[dd] + T.divs.get(days[j + 1], 0.0))   # shares held over an ex-date get / pay the cash dividend
                cost += abs(h) * 0.01
                row[f"b{band}"] = (payoff - deb + hp - cost) / deb
            res.append(row)
    r = pd.DataFrame(res)
    for regime in r.regime.unique():
        x = r[r.regime == regime]
        B.summary(f"{regime}: untouched /$", x.plain)
        for band in (0.0, 0.05, 0.10, 0.20):
            B.summary(f"{regime}: hedged band {band:.2f} /$", x[f"b{band}"])


def main():
    global X, SNAPS
    what = sys.argv[1:] or ["trail", "tieup", "disagree", "upcall", "auction", "fund", "oil", "callearn", "gamma"]
    B.BT = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    B.T = B.BT.t["QQQ"]; B.S = B.T.close
    B.SESS = pd.DatetimeIndex([d for d in B.BT.sessions if d in B.S.index])
    B.BASEPICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    B.BLK = WH.earnings_block(B.SESS)
    B.CALLS = WH.rules(B.BT, "QQQ")["down+intra"]
    WH.SNAP = SNAPS = {}
    e0, log = B.run()
    WH.SNAP = None
    if set(what) - {"trail", "tieup", "disagree", "auction"}:
        X = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ", "USO", "TLT") + MEGA), "2020-03-02")
    for w in what:
        globals()[w](*((e0, log) if w in ("trail", "tieup", "disagree", "auction", "callearn") else (e0,)))


if __name__ == "__main__":
    main()
