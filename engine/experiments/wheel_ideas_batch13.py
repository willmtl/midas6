"""Nine add-ons to the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap
earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12. Base = wheel_ideas_batch6.run.
  1 pull    put only on days QQQ's low fell half the implied daily move (prior close ATM IV / sqrt 252) under the prior
            close; strike re-picked at the fill close (no intraday QQQ quotes); counts days the pullback never came.
  2 crdown  call in profit, call signal still on, QQQ x% under the call's sale spot: buy it back and sell a 0.50-delta call
            in the same expiry (lower strike); extra credit and earlier call-aways vs upside lost.
  3 cdte    call DTE by signal persistence: ~2 sessions on a new signal, 7 days after N straight signal closes; vs all 2d / all 7d.
  4 buffer  add a put lot only if cash covers the bigger count x (1 + b) (keep the old count on bare collateral); vs plain
            delever lev = 1 / (1 + b).
  5 roll3   after two +rolls in one decline (no expiry in between), the third needs QQQ y% under the put's sale spot.
  6 bps     put stop (ask >= m x premium, cool c sessions), then cash vs a 7d 0.40/0.20 bear put spread while QQQ falls.
  7 wide    standalone monthly 30d put spreads: one wide (3% OTM / -11%) vs two narrow (3% / -7%) at the same debit,
            payout by QQQ decline bucket.
  8 widen   0.5x 30d 3%/-10% put spread hedge on the wheel; when QQQ nears the short strike: hold, close and bank, or
            widen (buy back the short, sell one 5% lower, same expiry).
  9 ndx     Nasdaq-100 addition call spreads: untestable (no point-in-time announcement dates; chains cached for ~100 names).
"""
import dataclasses
import inspect
import math
import sys

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FEE = 0.65
FLAGS = dict(CRD=None, CDT=None, BUF=None, RTH3=None, PSTOP=None, BPS=None)
ST = WH.ST = {}
SRC = inspect.getsource(WH.wheel)
REP = [
    ("S[d] < short[\"spot\"] * (1 - roll_th) and short[\"n\"] == int(short[\"n\"]) and",
     "S[d] < short[\"spot\"] * (1 - (RTH3 if RTH3 is not None and ST['nroll'] >= 2 else roll_th)) and short[\"n\"] == int(short[\"n\"]) and"),
    ('short = None; log.append((d, "rolled")); xp = xp or roll_same',
     'short = None; log.append((d, "rolled")); xp = xp or roll_same; ST["nroll"] += 1'),
    ("            short = None\n        opt = 0.0", "            short = None; ST['nroll'] = 0\n        opt = 0.0"),
    ("        if exit is not None and sh and short is None",
     "        cash, short, cool = extra(t, bt, sess, i, d, S, calls, cash, short, cool, log)\n"
     "        if exit is not None and sh and short is None"),
    ('croll_to[1] if rt else cdte if cdte and right == "C" else', "croll_to[1] if rt else cdte_(d, calls) if right == 'C' else"),
    ("int((lev.get(d, 1.0) if isinstance(lev, pd.Series) else lev) * cash // (row.strike * 100))",
     "nput((lev.get(d, 1.0) if isinstance(lev, pd.Series) else lev) * cash, row.strike)"),
    ('* 100 * long["n"] if long else 0)\n', '* 100 * long["n"] if long else 0) + bpv(S[d])\n'),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
mid = lambda r: (r.bid + r.ask) / 2
BLK = PICK = CALLS = None
STREAK = None


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def bpv(s):
    b = ST.get("bps")
    return (max(b["k1"] - s, 0) - max(b["k2"] - s, 0)) * 100 * b["n"] if b else 0.0


def nput(c, k):
    n = int(c // (k * 100))
    if WH.BUF is None:
        return n
    last = ST.get("nlast", 0)
    if n > last:                                   # adding lots needs the buffer
        n = max(last, int(c / (1 + WH.BUF) // (k * 100)))
    ST.setdefault("nhist", []).append(n); ST["nlast"] = n
    return n


def cdte(d, calls):
    if WH.CDT is None:
        return 7
    if WH.CDT == "2d":
        return 3
    return 3 if STREAK.get(d, 0) < WH.CDT else 7


def legs(t, bt, d, right, dte, tol=4):
    g = t.surface(d, right, bt.rate[d])
    if g is None or g.empty:
        return None
    u = g.dte.unique(); e = u[np.argmin(np.abs(u - dte))]
    g = g[(g.dte == e) & (g.bid > 0)]
    return g if abs(e - dte) <= tol and len(g) else None


def extra(t, bt, sess, i, d, S, calls, cash, short, cool, log):
    nxt = sess[i + 1] if i + 1 < len(sess) and sess[i + 1] not in t.splits else None
    b = ST.get("bps")
    if b and d >= b["exp_s"]:
        pay = bpv(S[d]); cash += pay; ST.setdefault("bpslog", []).append(dict(b, pay=pay, s1=S[d])); ST["bps"] = None
    if nxt is None:
        return cash, short, cool
    if WH.RTH3 is not None and short and short["right"] == "P" and ST["nroll"] >= 2 and short["spot"] * (1 - WH.RTH3) <= S[d] < short["spot"]:
        q = WH.quote(t, bt, d, short)
        if q is not None and q.ask < short["bid"]:
            ST.setdefault("blocked", []).append(d)
    if WH.CRD is not None and short and short["right"] == "C" and calls.get(d, False) and S[d] < short["spot"] * (1 - WH.CRD) and nxt < short["exp_s"]:
        q, qf = WH.fquote(t, bt, d, short), WH.fquote(t, bt, nxt, short)
        g = t.surface(nxt, "C", bt.rate[nxt])
        g = g[(g.expiration == short["expiration"]) & (g.bid > 0) & (g.strike < short["strike"])] if g is not None else []
        if q is not None and q.ask < short["bid"] and qf is not None and len(g):
            r = g.iloc[(g.delta - 0.5).abs().argmin()]
            if r.strike < short["strike"]:
                cr = (mid(r) - mid(qf)) * 100 * short["n"] - 2 * FEE * short["n"]
                cash += cr
                ST.setdefault("crd", []).append(dict(d=nxt, k0=short["strike"], k1=r.strike, cr=cr, n=short["n"], exp_s=short["exp_s"]))
                short = dict(short, strike=r.strike, bid=r.bid, spot=S[nxt]); log.append((d, "rolled C down"))
    if WH.PSTOP and short and short["right"] == "P":
        q = WH.quote(t, bt, d, short)
        if q is not None and q.ask >= WH.PSTOP[0] * short["bid"]:
            qf = WH.fquote(t, bt, nxt, short)
            if qf is not None:
                cash -= mid(qf) * 100 * short["n"]; log.append((d, "stopped P"))
                short = None; cool = i + 1 + WH.PSTOP[1]
    if WH.BPS and short is None and not ST.get("bps") and i < cool and S[d] < S[sess[max(i - 5, 0)]]:
        g = legs(t, bt, nxt, "P", 7)
        if g is not None:
            a, c = g.iloc[(g.delta.abs() - 0.40).abs().argmin()], g.iloc[(g.delta.abs() - 0.20).abs().argmin()]
            deb = mid(a) - mid(c) + 2 * FEE / 100
            if c.strike < a.strike and deb > 0 and pd.Timestamp(a.expiration) <= sess[-1]:   # no spread settled at intrinsic past the data end
                n = max(1, int(WH.BPS * cash / (deb * 100)))
                k = np.searchsorted(sess, a.expiration, side="right") - 1
                ST["bps"] = dict(k1=a.strike, k2=c.strike, n=n, deb=deb * 100 * n, exp_s=sess[min(max(k, i + 2), len(sess) - 1)], s0=S[nxt])
                cash -= deb * 100 * n
    return cash, short, cool


def run(bt, name, lev=1.0, quiet=False, puts=None, **kw):
    WH.__dict__.update(FLAGS | kw); ST.clear(); ST["nroll"] = 0
    e, log = WH.wheel(bt, "QQQ", CALLS, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~BLK if puts is None else puts, fill=0.5, lev=lev)
    if not quiet:
        pr(name, e, log)
    return e, log


def pr(name, e, log=()):
    s = WH.stats(e)
    n = {k: sum(l[1] == k for l in log) for k in ("assigned", "rolled", "called away")}
    yrs = {y: e[str(y)].iloc[-1] / e[:str(y - 1)].iloc[-1] - 1 for y in (2022, 2024)}
    print(f"{name:44s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} {s['cagr 2023+'] * 100:6.2f} "
          f"{yrs[2022] * 100:6.1f} {yrs[2024] * 100:6.1f} {n}", flush=True)


def atm_iv(bt):
    t, out = bt.t["QQQ"], {}
    for d in bt.sessions:
        g = legs(t, bt, d, "P", 7)
        if g is not None and (g.iv > 0).any():
            g = g[g.iv > 0]
            out[d] = g.iloc[(g.delta.abs() - 0.5).abs().argmin()].iv
    return pd.Series(out)


def pull_test(bt, e0, log0):
    t = bt.t["QQQ"]; S, lo = t.close, t.bars.low.reindex(t.close.index)
    iv = atm_iv(bt).reindex(S.index).ffill()
    m = S.shift() * iv.shift() / 252 ** .5                     # prior close's implied 1-day move
    for k in (0.25, 0.5, 1.0):
        g = lo <= S.shift() - k * m
        _, l = run(bt, f"put only after low <= prior close - {k:.2f} x move", puts=~BLK & g)
        flat = sum(1 for x in l if x[1] == "sold P")
        print(f"    pullback days {g[bt.sessions[0]:].mean() * 100:.0f}% of sessions; {flat} puts sold vs "
              f"{sum(1 for x in log0 if x[1] == 'sold P')} base")
        g2 = S <= S.shift() - k * m
        run(bt, f"put only after close <= prior close - {k:.2f} x move", puts=~BLK & g2)


def wide_test(bt):
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    sess = [d for d in bt.sessions if d in S.index]
    rows = []
    for i in range(0, len(sess) - 1, 21):
        d = sess[i]
        g = legs(t, bt, d, "P", 30, 7)
        if g is None or pd.Timestamp(g.expiration.iloc[0]) > S.index[-1]:   # expiry past the data end: no settlement close
            continue
        g = g.set_index("strike"); nr = lambda k: g.iloc[np.abs(g.index - k).argmin()]
        k1, kw, kn = nr(0.97 * S[d]), nr(0.89 * S[d]), nr(0.93 * S[d])
        if not (k1.name > kn.name > kw.name):
            continue
        dw = mid(k1) - mid(kw) + 2 * FEE / 100; dn = mid(k1) - mid(kn) + 2 * FEE / 100
        se = S[S.index <= g.expiration.iloc[0]].iloc[-1]
        pw = max(k1.name - se, 0) - max(kw.name - se, 0); pn = max(k1.name - se, 0) - max(kn.name - se, 0)
        rows.append(dict(d=d, q=se / S[d] - 1, w=pw / dw - 1, n=pn / dn - 1, dw=dw / S[d], dn=dn / S[d]))
    df = pd.DataFrame(rows)
    print(f"  {len(df)} monthly entries, debit/spot wide {df.dw.mean() * 1e4:.0f} bp, narrow {df.dn.mean() * 1e4:.0f} bp "
          f"(same spend = {df.dw.mean() / df.dn.mean():.2f}x narrow lots)")
    print(f"  all: wide {df.w.mean() * 100:+.1f}%/debit (t {tstat(df.w):.2f}), narrow {df.n.mean() * 100:+.1f}% (t {tstat(df.n):.2f})")
    for lab, a, b in (("QQQ > -3%", -0.03, 9), ("-3..-7%", -0.07, -0.03), ("-7..-11%", -0.11, -0.07), ("< -11%", -9, -0.11)):
        x = df[(df.q > a) & (df.q <= b)]
        if len(x):
            print(f"    {lab:10s} n {len(x):3d}: payout/debit wide {x.w.mean() + 1:.2f}x, narrow {x.n.mean() + 1:.2f}x")
    print(f"    by year wide {df.groupby(df.d.dt.year).w.mean().round(2).to_dict()}")
    print(f"    by year narrow {df.groupby(df.d.dt.year).n.mean().round(2).to_dict()}")


def widen_test(bt, e0):
    """0.5x notional monthly 30d 3%/10% OTM put spread, marked at mid; near the cap (QQQ <= 1.01 x short strike):
    hold / close / widen once (short leg moved 5% lower, same expiry)."""
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    sess = [d for d in bt.sessions if d in S.index]

    def val(d, k, exp):
        g = t.surface(d, "P", bt.rate[d])
        q = g[(g.strike == k) & (g.expiration == exp)] if g is not None else []
        return (mid(q.iloc[0]) if len(q) else max(k - S[d], 0)), (q.iloc[0] if len(q) else None)

    def sim(mode):
        out, h, ev = {}, None, []
        for i, d in enumerate(sess):
            pnl = 0.0
            if h is not None and d < h["exp"] and t.surface(d, "P", bt.rate[d]) is None:   # quote gap (e.g. 2023-12-27/28): carry the last mark
                out[d] = 0.0
                continue
            if h is not None:
                v1, _ = val(d, h["k1"], h["exp"]); v2, q2 = val(d, h["k2"], h["exp"])
                v = v1 - v2; pnl = (v - h["v"]) * h["u"]; h["v"] = v
                if d >= h["exp"]:
                    h = None
                elif mode != "hold" and not h["done"] and S[d] <= 1.01 * h["k2"]:
                    if mode == "close":
                        pnl -= 2 * FEE / 100 * h["u"]; ev.append(v); h = None
                    else:
                        g = t.surface(d, "P", bt.rate[d]); g = g[(g.expiration == h["exp"]) & (g.bid > 0)] if g is not None else []
                        if len(g):
                            r = g.iloc[(g.strike - 0.95 * h["k2"]).abs().argmin()]
                            if r.strike < h["k2"]:
                                cost = v2 - mid(r)                  # buy back short, sell lower
                                ev.append(cost); h.update(k2=r.strike, v=v1 - mid(r), done=True)
                                pnl -= 2 * FEE / 100 * h["u"]
            if h is None and (i % 21 == 0 or not out):
                g = legs(t, bt, d, "P", 30, 7)
                if g is not None:
                    g = g.set_index("strike"); nr = lambda k: g.iloc[np.abs(g.index - k).argmin()]
                    a, b = nr(0.97 * S[d]), nr(0.90 * S[d])
                    if a.name > b.name:
                        h = dict(k1=a.name, k2=b.name, exp=pd.Timestamp(g.expiration.iloc[0]), v=mid(a) - mid(b), u=1 / S[d], done=False)
                        pnl -= 2 * FEE / 100 * h["u"]
            out[d] = pnl
        return pd.Series(out), ev

    r = e0.pct_change().fillna(0)
    for mode in ("hold", "close", "widen"):
        h, ev = sim(mode)
        extra = f", {len(ev)} events, mean {'value banked' if mode == 'close' else 'net cost'} {np.mean(ev) if ev else 0:.2f} $/sh" if mode != "hold" else ""
        pr(f"wheel + 0.5x put spread, {mode}{extra}", (1 + r + 0.5 * h.reindex(r.index).fillna(0)).cumprod())


def main():
    global BLK, PICK, CALLS, STREAK
    what = sys.argv[1:] or ["pull", "crdown", "cdte", "buffer", "roll3", "bps", "wide", "widen"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    PICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    CALLS = WH.rules(bt, "QQQ")["down+intra"]
    c = CALLS.astype(int); STREAK = c.groupby((c == 0).cumsum()).cumsum()
    WH.__dict__.update(extra=extra, bpv=bpv, nput=nput, cdte_=cdte, ST=ST, **FLAGS)
    S = bt.t["QQQ"].close
    print(f"{'run':44s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")
    e0, log = run(bt, "base")
    if "pull" in what:
        print("-- 1 put after a pullback of k x implied move")
        pull_test(bt, e0, log)
    if "crdown" in what:
        print("-- 2 roll a profitable call down, same expiry, while the signal is on")
        for x in (0.0, 0.01, 0.02, 0.03):
            _, l = run(bt, f"call roll-down after QQQ -{x * 100:.0f}%", CRD=x)
            c = pd.DataFrame(ST.get("crd", []))
            if len(c):
                gone = sum(1 for z in c.itertuples() if S[z.exp_s] > z.k1)
                lost = sum(max(min(S[z.exp_s], z.k0) - z.k1, 0) * 100 * z.n for z in c.itertuples())
                print(f"    {len(c)} roll-downs, extra credit ${c.cr.sum():,.0f}, called away at the lower strike {gone}, "
                      f"upside lost at expiry (min(S, old K) - new K) ${lost:,.0f}")
    if "cdte" in what:
        print("-- 3 call DTE by signal persistence")
        print(f"  signal streak at call-signal days: 1 = {(STREAK[CALLS] == 1).mean() * 100:.0f}%")
        run(bt, "all calls ~2 sessions (3 cal days)", CDT="2d")
        for n in (2, 3, 5):
            run(bt, f"2-session call until {n} straight signal closes, then 7d", CDT=n)
    if "buffer" in what:
        print("-- 4 add a put lot only with a cash buffer")
        for b in (0.02, 0.05, 0.10):
            run(bt, f"buffer {b:.0%} to add a lot", BUF=b)
            h = np.array(ST.get("nhist", []))
            print(f"    lot changes {int((np.diff(h) != 0).sum())}, up-then-down within 2 puts "
                  f"{int(sum(1 for j in range(len(h) - 2) if h[j + 1] > h[j] and h[j + 2] < h[j + 1]))}")
            run(bt, f"  plain delever lev {1 / (1 + b):.3f}", lev=1 / (1 + b))
        run(bt, "no buffer (count only)", BUF=0.0)
        h = np.array(ST.get("nhist", []))
        print(f"    lot changes {int((np.diff(h) != 0).sum())}, up-then-down within 2 puts "
              f"{int(sum(1 for j in range(len(h) - 2) if h[j + 1] > h[j] and h[j + 2] < h[j + 1]))}")
    if "roll3" in what:
        print("-- 5 third roll in one decline needs a bigger drop")
        for y in (0.01, 0.02, 0.03, 0.05):
            run(bt, f"3rd+ roll needs QQQ -{y * 100:.0f}% under sale", RTH3=y)
            print(f"    blocked roll days {len(set(ST.get('blocked', [])))}")
    if "bps" in what:
        print("-- 6 put stop, then cash vs bear put spread")
        for m in (2.0, 3.0):
            for c in (3, 5):
                run(bt, f"stop {m:.0f}x, cool {c}, cash", PSTOP=(m, c))
                for b in (0.005, 0.01):
                    run(bt, f"stop {m:.0f}x, cool {c}, BPS debit {b:.1%}", PSTOP=(m, c), BPS=b)
                    x = pd.DataFrame(ST.get("bpslog", []))
                    if len(x):
                        r = x.pay / x.deb - 1
                        print(f"      {len(x)} spreads, mean {r.mean() * 100:+.0f}%/debit (t {tstat(r):.2f}), win {(r > 0).mean() * 100:.0f}%, "
                              f"QQQ to expiry {(x.s1 / x.s0 - 1).mean() * 100:+.2f}%")
    if "wide" in what:
        print("-- 7 one wide vs two narrow put spreads (standalone, same debit)")
        wide_test(bt)
    if "widen" in what:
        print("-- 8 widen a put spread hedge near its cap")
        widen_test(bt, e0)


if __name__ == "__main__":
    main()
