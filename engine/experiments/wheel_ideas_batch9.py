"""Wheel ideas batch 9: seven more options add-ons tested against the final QQQ wheel
(32.63 CAGR / 1.83 Sharpe / -10.78% DD). Helpers, base run and fills come from wheel_ideas_batch8;
add-on legs pay $0.65 per contract per trade, mid fills, marked at EOD mid (intrinsic at expiry).
  4 cheapcall  when the put's 7d ATM IV < k x HAR-RV forecast (past data only), buy a 0.50/0.25 call spread
               in the same expiry instead of the put, contracts matched to the put's starting dollar delta.
               Both legs held to expiry; per event and as an overlay (replace = add spread, remove put).
  5 lowivput   0.5x notional 5% OTM ~45d put held to 15d left, bought always vs only while its IV is in the
               bottom 20% / 33% of the past 252 sessions; every hedge day charged.
  6 strangle   in share phases sell a 0.20-delta put in the same expiry as each covered call (covered strangle)
               vs the plain wheel levered to the same max DD.
  7 fedfly     FOMC days: 2% wing iron fly on the nearest weekly at 15:15 (after the presser), closed 15:55 or
               next day 15:55; only when the 15:15 ATM IV scaled to the last 45 min beats the mean late move on
               past FOMC days. Per $ max loss, 8 x $0.65.
  8 vix1d      batch 8's 10:00 -> 15:55 7d 0.20/0.10 put spread split by the prior close VIX1D / VIX
               (2022-05+), plus whether VIX1D / VIX predicts QQQ's and SPY's 10:00 -> 15:55 move.
  9 recycle    puts held to expiry still quoted at ask <= x one session before: buy back, sell the next 0.20
               put a session early; P&L = buyback + avoided expiry loss + the early put's first day.
 10 upcall     on each covered call buy a 2% / 4% higher call, same expiry vs one week later (held to expiry).
  deck-stack exec backend -- python -m engine.experiments.wheel_ideas_batch9 [cheapcall lowivput strangle fedfly vix1d recycle upcall]"""
import dataclasses
import re
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from engine import vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments import wheel_ideas_batch8 as B
from engine.live.tiebreak import spread, tied

FEE, buy, sell, mid = B.FEE, B.buy, B.sell, B.mid
FOMC = pd.to_datetime(re.search(r'FOMC = """(.*?)"""', (Path(__file__).parent / "event_straddles.py").read_text(), re.S).group(1).split())


def intr(right, K, s):
    return max(K - s, 0) if right == "P" else max(s - K, 0)


def leg(pnl, d0, right, K, exp, q, d1=None):
    """Adds one option leg's daily $ P&L to pnl (q contracts, + long). Returns its total $ P&L or None if unquoted."""
    T, S = B.T, B.S
    es = B.exp_s(exp); d1 = min(d1 or es, es)
    qt = T.quote(d0, right, K, exp)
    if qt is None or d1 < d0 or (d1 == es and pd.Timestamp(exp) > B.SESS[-1]):   # held to an expiry past the data
        return None
    cost = prev = q * (buy(qt) if q > 0 else sell(qt)) + abs(q) * FEE / 100
    for d in B.SESS[B.SESS.get_loc(d0):B.SESS.get_loc(d1) + 1]:
        q1 = None if d == es else T.quote(d, right, K, exp)
        if d == es or q1 is None:
            v = q * intr(right, K, S[d])
        elif d == d1:
            v = q * (sell(q1) if q > 0 else buy(q1)) - abs(q) * FEE / 100
        else:
            v = q * mid(q1)
        pnl[d] += (v - prev) * 100; prev = v
    return (v - cost) * 100


def at_exp(d, right, exp):
    """EOD surface rows of one expiry."""
    s = B.T.surface(d, right, B.BT.rate[d])
    return None if s is None else s[s.expiration == exp]


def ser(p):
    return pd.Series(p, dtype=float)


# ------------------------------------------------------------------ 4 cheap weekly IV: call spread instead of the put
def cheapcall(e0, log):
    B.head("4 call spread (0.50/0.25, matched dollar delta) instead of the put when 7d ATM IV < k x HAR-RV forecast")
    B.row("base", e0)
    fc = vol.har_rv_forecast(B.S).fillna(vol.ewma_vol(B.S))
    ev = []
    for p in B.puts(log):
        f = p["f"]; gp, gc = at_exp(f, "P", p["exp"]), at_exp(f, "C", p["exp"])
        if gp is None or gc is None or len(gc) < 3:
            continue
        atm = B.nearest(gc, "delta", 0.5)
        c1, c2 = atm, B.nearest(gc, "delta", 0.25)
        dp = abs(B.nearest(gp, "strike", p["K"]).delta)
        if c2.strike <= c1.strike:
            continue
        m = p["n"] * dp / (c1.delta - c2.delta)
        sp, pp = defaultdict(float), defaultdict(float)
        a, b = leg(sp, f, "C", c1.strike, p["exp"], m), leg(sp, f, "C", c2.strike, p["exp"], -m)
        pu = leg(pp, f, "P", p["K"], p["exp"], -p["n"])
        if None in (a, b, pu):
            continue
        ev.append(dict(f=f, ratio=atm.iv / fc[f], spread=a + b, put=pu, sp=sp, pp=pp, notional=p["K"] * 100 * p["n"],
                       down=B.S[p["es"]] < B.S[f]))
    ev = pd.DataFrame(ev)
    print(f"  puts {len(ev)}, IV / forecast median {ev.ratio.median():.2f}")
    for k in (0.8, 0.9, 1.0):
        x = ev[ev.ratio < k]
        if len(x) < 3:
            print(f"  k {k}: n {len(x)}"); continue
        d = (x.spread - x.put) / x.notional
        dn = x[x.down]
        B.summary(f"k {k}: spread - put, % of put notional", d,
                  f"spread ${x.spread.sum() / 1e3:.0f}k put ${x.put.sum() / 1e3:.0f}k | QQQ down n {len(dn)} "
                  f"spread ${dn.spread.sum() / 1e3:.0f}k put ${dn.put.sum() / 1e3:.0f}k")
        p = defaultdict(float)
        for r in x.itertuples():
            for dd, v in r.sp.items():
                p[dd] += v
            for dd, v in r.pp.items():
                p[dd] -= v
        B.row(f"  overlay k {k} (spread in, put out; path approx)", B.overlay(e0, ser(p)))


# ------------------------------------------------------------------ 5 long put bought when its IV is low
def lowivput(e0):
    B.head("5 0.5x notional 5% OTM ~45d put held to 15d left: always vs only when its IV is low (bottom q of 252d)")
    B.row("base", e0)
    iv, rw = {}, {}
    for d in B.SESS:
        g = B.surf_at(d, "P", 45, 30, 60)
        if g is not None:
            r = B.nearest(g, "strike", B.S[d] * 0.95); iv[d], rw[d] = r.iv, r
    iv = ser(iv)
    pct = iv.rolling(252, 126).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    for q in (None, 0.33, 0.20):
        p, held, nb = defaultdict(float), 0, 0
        d = B.SESS[0]
        while d is not None and d < B.SESS[-15]:
            r = rw.get(d)
            if r is None or (q is not None and not pct.get(d, 1) <= q):
                d = B.nxt(d); continue
            d1 = B.SESS[max(np.searchsorted(B.SESS, r.expiration - pd.Timedelta(days=15)) - 1, B.SESS.get_loc(d) + 1)]
            if leg(p, d, "P", r.strike, r.expiration, 0.5 * e0[d] / (100 * B.S[d]), d1) is not None:
                held += B.SESS.get_loc(d1) - B.SESS.get_loc(d); nb += 1
            d = B.nxt(d1) if q is not None else d1
        pnl = ser(p)
        B.row("always" if q is None else f"IV pct <= {q:.0%}", B.overlay(e0, pnl),
              f"buys {nb} sessions hedged {held / len(B.SESS):.0%} hedge P&L ${pnl.sum() / 1e3:.0f}k")


# ------------------------------------------------------------------ 6 covered strangle
def strangle(e0, log):
    B.head("6 covered strangle: 0.20-delta put next to each covered call vs plain wheel levered")
    B.row("base", e0)
    ph = B.phases(log)
    calls = [l for l in log if l[1] == "sold C" and any(a <= l[0] < z for a, z in ph)]
    for dl in (0.20, 0.10):
        p, n, ev = defaultdict(float), 0, []
        for f, _, _, _, exp, k in calls:
            g = at_exp(f, "P", exp)
            if g is None or g.empty:
                continue
            r = B.nearest(g.assign(ad=g.delta.abs()), "ad", dl)
            v = leg(p, f, "P", r.strike, exp, -k)
            if v is not None:
                n += 1; ev.append(v / (r.strike * 100 * k))
        B.summary(f"  {dl:.2f} put P&L % of strike notional", ev, f"worst {min(ev) * 100:.2f}%")
        B.row(f"+ {dl:.2f} put on covered-call weeks", B.overlay(e0, ser(p)), f"puts {n} P&L ${ser(p).sum() / 1e3:.0f}k")
    for lv in (1.1, 1.2, 1.3):
        B.row(f"plain wheel lev {lv}", B.run(lev=lv)[0])


# ------------------------------------------------------------------ 7 post-Fed iron fly
def fedfly(e0):
    print("\n== 7 FOMC iron fly (2% wings, nearest weekly) at 15:15, per $ max loss, 8 x $0.65")
    ev = []
    for d in FOMC[(FOMC >= B.SESS[0]) & (FOMC < B.SESS[-1])]:
        fs = [p for p in B.c5_files(d) if (pd.Timestamp(p.stem[9:]) - d).days >= 1]
        b, n1 = B.bars5(d), B.nxt(d)
        if not fs or b is None or "15:10" not in b.index:
            continue
        exp = pd.Timestamp(fs[0].stem[9:]); q = B.c5(d, exp); S0 = b.loc["15:10"].close
        ks = np.sort(q.strike.unique())
        k0 = ks[np.argmin(abs(ks - S0))]; kp = ks[np.argmin(abs(ks - k0 * 0.98))]; kc = ks[np.argmin(abs(ks - k0 * 1.02))]
        legs = (("P", k0, -1), ("C", k0, -1), ("P", kp, 1), ("C", kc, 1))
        o = [B.q5(q, "15:15", r, k) for r, k, _ in legs]
        if None in o:
            continue
        cr = -sum(s * (buy(x) if s > 0 else sell(x)) for (_, _, s), x in zip(legs, o))
        Ty = ((exp + pd.Timedelta(hours=16)) - (d + pd.Timedelta(hours=15, minutes=15))).total_seconds() / vol.YEAR_SECONDS
        ivs = vol.implied_vol(mid(o[0]), S0, k0, Ty, "P")
        imp = float(ivs) * np.sqrt(45 / (390 * 252))
        r = dict(d=d, imp=imp, late=abs(b.close.iloc[-1] / S0 - 1))
        for lab, dd in (("same", d), ("next", n1)):
            qq = q if lab == "same" else B.c5(n1, exp) if n1 and n1 <= exp else None
            c = None if qq is None else [B.q5(qq, "15:55", rr, k) for rr, k, _ in legs]
            if c is None or None in c:
                continue
            close = sum(s * (sell(x) if s > 0 else buy(x)) for (_, _, s), x in zip(legs, c))
            mx = max(k0 - kp, kc - k0) - cr
            r[lab] = (cr + close - 8 * FEE / 100) / mx
        ev.append(r)
    ev = pd.DataFrame(ev)
    ev["past"] = ev.late.expanding().mean().shift()
    print(f"  FOMC days {len(ev)}, implied last-45-min move median {ev.imp.median() * 100:.2f}% realised mean {ev.late.mean() * 100:.2f}%")
    for lab in ("same", "next"):
        if lab not in ev:
            continue
        B.summary(f"{lab}: every FOMC day", ev[lab])
        for k in (1.0, 1.5):
            B.summary(f"{lab}: implied > {k} x past late move", ev[lab][ev.imp > k * ev.past])


# ------------------------------------------------------------------ 8 VIX1D / VIX filter for the intraday spread
def vix1d(e0):
    print("\n== 8 10:00 -> 15:55 7d 0.20/0.10 put spread by prior close VIX1D / VIX (mid, 4 x $0.65)")
    cb = {k: pd.read_csv(B.CACHE / "cboe" / f"{k}.csv", index_col=0, parse_dates=True).CLOSE for k in ("VIX1D", "VIX")}
    ratio = (cb["VIX1D"] / cb["VIX"]).shift()                    # yesterday's close: known at 10:00
    ev = []
    for d in B.SESS[B.SESS >= "2022-05-16"]:
        fs = [(abs((pd.Timestamp(p.stem[9:]) - d).days - 7), p) for p in B.c5_files(d) if 5 <= (pd.Timestamp(p.stem[9:]) - d).days <= 10]
        b = B.bars5(d)
        if not fs or b is None or "09:55" not in b.index or d not in ratio.index:
            continue
        f = B.CACHE / "bars5m" / "SPY" / f"{d:%Y-%m-%d}.parquet"
        sp = pd.read_parquet(f) if f.exists() else None
        r = dict(d=d, ratio=ratio[d], qqq=abs(b.close.iloc[-1] / b.loc["09:55"].close - 1),
                 spy=abs(sp.close.iloc[-1] / sp.close.iloc[5] - 1) if sp is not None and len(sp) > 70 else np.nan)
        exp = pd.Timestamp(min(fs)[1].stem[9:]); q = B.c5(d, exp)
        ks = B.spread_at(q, "10:00", b.loc["09:55"].close, d, exp, B.BT.rate[d])
        if ks is not None:
            o = [B.q5(q, "10:00", "P", k) for k in ks]; c = [B.q5(q, "15:55", "P", k) for k in ks]
            if None not in o and None not in c:
                cr = sell(o[0]) - buy(o[1])
                r["pnl"] = (cr - (buy(c[0]) - sell(c[1])) - 4 * FEE / 100) / (ks[0] - ks[1] - cr)
        ev.append(r)
    ev = pd.DataFrame(ev).dropna(subset=["ratio"])
    print(f"  days {len(ev)}; corr(ratio, |10:00-15:55 move|) QQQ {ev.ratio.corr(ev.qqq):.2f} SPY {ev.ratio.corr(ev.spy):.2f}"
          f" | corr(QQQ move, SPY move) {ev.qqq.corr(ev.spy):.2f}")
    ev["qt"] = pd.qcut(ev.ratio, 4, labels=False)
    for k in range(4):
        x = ev[ev.qt == k]
        B.summary(f"ratio quartile {k + 1} ({x.ratio.min():.2f}-{x.ratio.max():.2f})", x.pnl,
                  f"|QQQ| {x.qqq.mean() * 100:.2f}% |SPY| {x.spy.mean() * 100:.2f}%")
    B.summary("all days", ev.pnl)
    h = ev[ev.d < "2024-07-01"]; med = h.ratio.median()      # threshold from the first half only
    o = ev[ev.d >= "2024-07-01"]
    B.summary(f"OOS 2024-07+: ratio > {med:.2f} (1st-half median)", o.pnl[o.ratio > med])
    B.summary(f"OOS 2024-07+: ratio <= {med:.2f}", o.pnl[o.ratio <= med])


# ------------------------------------------------------------------ 9 recycle nearly worthless puts a session early
def recycle(e0, log):
    B.head("9 buy back puts quoted <= x a session before expiry, sell the next 0.20 put a session early")
    B.row("base", e0)
    for x in (0.03, 0.05, 0.10):
        p, ev = defaultdict(float), []
        for u in B.puts(log):
            if u["how"] != "expiry" or pd.Timestamp(u["exp"]) > B.SESS[-1] or B.nxt(u["es"], -1) is None or B.nxt(u["es"], -1) <= u["f"]:
                continue
            d, es, n = B.nxt(u["es"], -1), u["es"], u["n"]
            qt = B.T.quote(d, "P", u["K"], u["exp"])
            if qt is None or qt[1] > x:
                continue
            g = B.surf_at(d, "P", (es - d).days + 7, 5, 12)
            if g is None:
                continue
            r = B.nearest(g.assign(ad=g.delta.abs()), "ad", 0.20)
            q2 = B.T.quote(es, "P", r.strike, r.expiration)
            if q2 is None:
                continue
            v = (-(buy(qt) + FEE / 100) + intr("P", u["K"], B.S[es]) + sell((r.bid, r.ask)) - FEE / 100 - mid(q2)) * 100 * n
            p[es] += v; ev.append(v)
        B.row(f"recycle at ask <= ${x:.2f}", B.overlay(e0, ser(p)),
              f"n {len(ev)} P&L ${sum(ev) / 1e3:.1f}k win {np.mean(np.array(ev) > 0) * 100 if ev else 0:.0f}% worst ${min(ev, default=0) / 1e3:.1f}k")


# ------------------------------------------------------------------ 10 upside call past a call-away
def upcall(e0, log):
    B.head("10 long higher-strike call on each covered call: same expiry vs one week later (held to expiry)")
    B.row("base", e0)
    calls = [l for l in log if l[1] == "sold C"]
    for otm in (0.02, 0.04):
        for wk in (0, 7):
            p, n = defaultdict(float), 0
            for f, _, K, _, exp, k in calls:
                g = at_exp(f, "C", exp + pd.Timedelta(days=wk))
                if g is None or g.empty:
                    continue
                r = B.nearest(g, "strike", K * (1 + otm))
                n += leg(p, f, "C", r.strike, r.expiration, k) is not None
            B.row(f"+{otm:.0%} call, {'same expiry' if not wk else '+1 week'}", B.overlay(e0, ser(p)),
                  f"calls {n} P&L ${ser(p).sum() / 1e3:.0f}k")


def main():
    what = sys.argv[1:] or ["cheapcall", "lowivput", "strangle", "fedfly", "vix1d", "recycle", "upcall"]
    B.BT = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    B.T = B.BT.t["QQQ"]; B.S = B.T.close
    B.SESS = pd.DatetimeIndex([d for d in B.BT.sessions if d in B.S.index])
    B.BASEPICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    B.BLK = WH.earnings_block(B.SESS)
    B.CALLS = WH.rules(B.BT, "QQQ")["down+intra"]
    e0, log = B.run()
    for w in what:
        globals()[w](*((e0, log) if w in ("cheapcall", "strangle", "recycle", "upcall") else (e0,)))


if __name__ == "__main__":
    main()
