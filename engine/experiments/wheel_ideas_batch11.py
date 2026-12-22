"""Batch 11: nine add-ons / setups on the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra,
+roll, exp_same, mega-cap earnings skip, tie rule, mid fills), 2020-03 to 2026-12.
  dte45    puts sold at 45 DTE (0.20 delta) and bought back at 21 calendar days left (or held to expiry); same
           collateral and earnings skip; calls unchanged.
  stall    held shares 20+ sessions with no call open: write one 7d call at a higher delta (0.60-0.80).
  two      put built in two steps: a 10-delta put on a share of the lots, the rest added at that strike/expiry once
           its delta reaches 0.20 (cash for both reserved); share 0 = wait for 0.20 delta, then the full position.
  post     first session after an earnings blackout: 14d 0.50/0.25-delta call spread vs the usual 7d 0.20 put (events).
  hedge    assignment -> buy a 30d put 3% under spot; sell the 8%-under put later once its bid >= x of the hedge
           cost; vs the spread opened up front and vs the plain put.
  half     assignment -> sell half the lots' shares, buy a 30d ATM / +w call spread on them; calls on the rest.
  pause    two put losses (assigned) in a row -> skip one weekly entry; placebo = skip after a random call-away.
  strip    standalone 30d ATM 2 puts + 1 call vs straddle vs long put per $ debit, by setup.
SQQQ call spread vs QQQ put spread: untestable (no SQQQ option chains cached, ThetaData terminal down).
Legs added here are marked at mid (intrinsic without a quote) and filled at mid (fill 0.5), no fees.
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

FLAGS = dict(PDTE=None, CLOSE=None, STALL=None, TWO=None, TWO_D=0.10, HEDGE=None, HALF=None, PSKIP=None, PRAND=0.0, RNG=None)
SRC = inspect.getsource(WH.wheel)
REP = [
    ("cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0",
     "cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0; stall = 0; PO = []; hz = []"),
    ("xp = rt = False; rx = None", "xp = rt = asg = ca = False; rx = None"),
    ('if short["right"] == "P" and S[d] < k:', 'if short["right"] == "P" and S[d] < k and n:'),
    ('basis = k - short["bid"]; xp = False', 'basis = k - short["bid"]; xp = False; PO.append(1); asg = True'),
    ('log.append((d, "called away")); xp = False', 'log.append((d, "called away")); xp = False; ca = True'),
    ("            short = None\n        opt = 0.0",
     "            PO.append(0) if short[\"right\"] == \"P\" and S[d] >= k else None\n            short = None\n        opt = 0.0"),
    ('short["n"] == int(short["n"]) and (roll_if', 'short["n"] == int(short["n"]) and short["n"] > 0 and (roll_if'),
    ('short = None; log.append((d, "rolled")); xp = xp or roll_same', 'short = None; log.append((d, "rolled")); xp = xp or roll_same; PO.append(0)'),
    ("        if exit is not None and sh and short is None",
     "        cash, sh, short, rt, stall, cool = extra(t, bt, d, i, sess, S, cash, sh, short, rt, stall, cool, hz, PO, asg, ca, log, fill, calls)\n"
     "        if exit is not None and sh and short is None"),
    ("if sess_dte and right == \"P\" else dte, (dl - 0.1", "if sess_dte and right == \"P\" else (PDTE or dte) if right == \"P\" else dte, (dl - 0.1"),
    ("                rd = (pd.Timestamp(rx) - f).days",
     "                dl = TWO_D if right == \"P\" and TWO is not None else dl\n                rd = (pd.Timestamp(rx) - f).days"),
    ("                    if n:\n                        k = np.searchsorted",
     "                    add = 0\n                    if right == \"P\" and TWO is not None:\n                        add = n - int(round(TWO * n)); n -= add\n"
     "                    if n or add:\n                        k = np.searchsorted"),
    ("iv=row.iv, day=f)", "iv=row.iv, day=f, add=add)"),
    ('* 100 * long["n"] if long else 0)\n', '* 100 * long["n"] if long else 0) + hzval(t, bt, d, hz)\n'),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
mid = lambda r: (r.bid + r.ask) / 2
EV = []                       # event log of the add-ons


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def legs(t, bt, d, dte, tol=7):
    p, c = t.surface(d, "P", bt.rate[d]), t.surface(d, "C", bt.rate[d])
    if p is None or c is None or p.empty or c.empty:
        return None
    u = p.dte.unique(); e = u[np.argmin(np.abs(u - dte))]
    if abs(e - dte) > tol:
        return None
    return p[(p.dte == e) & (p.bid > 0)].set_index("strike"), c[(c.dte == e) & (c.bid > 0)].set_index("strike")


def near(g, k):
    return g.iloc[np.abs(g.index - k).argmin()]


def intr(leg, s):
    return max(leg["strike"] - s, 0) if leg["right"] == "P" else max(s - leg["strike"], 0)


def hzval(t, bt, d, hz):
    v = 0.0
    for g in hz:
        q = WH.quote(t, bt, d, g) if d < g["exp_s"] else None
        v += g["n"] * 100 * (mid(q) if q is not None and np.isfinite(q.ask) and q.bid > 0 else intr(g, t.close[d]))
    return v


def leg(row, right, n, sess, i):
    k = np.searchsorted(sess, row.expiration, side="right") - 1
    return dict(right=right, strike=row.name, expiration=row.expiration, n=n, exp_s=sess[min(max(k, i + 2), len(sess) - 1)])


def extra(t, bt, d, i, sess, S, cash, sh, short, rt, stall, cool, hz, PO, asg, ca, log, fill, calls):
    nxt = sess[i + 1] if i + 1 < len(sess) else None
    ok = nxt is not None and nxt not in t.splits
    for g in [g for g in hz if d >= g["exp_s"]]:                      # add-on legs settle on their expiry close
        cash += g["n"] * 100 * intr(g, S[d]); hz.remove(g)
    if CLOSE and short and short["right"] == "P" and ok and (pd.Timestamp(short["expiration"]) - d).days <= CLOSE:
        qf = WH.fquote(t, bt, nxt, short)
        if qf is not None:
            cash -= (qf.ask - fill * (qf.ask - qf.bid)) * 100 * short["n"]; PO.append(int(mid(qf) > short["bid"])); short = None; log.append((d, "closed21"))
    if TWO is not None and short and short["right"] == "P" and short.get("add") and ok:
        q = WH.quote(t, bt, d, short)
        if q is not None and abs(q.delta) >= 0.20:
            qf = WH.fquote(t, bt, nxt, short)
            if qf is not None and qf.bid > 0:
                a, n = short["add"], short["n"]
                cash += (qf.bid + fill * (qf.ask - qf.bid)) * 100 * a
                short["bid"] = (short["bid"] * n + qf.bid * a) / (n + a); short["n"] = n + a; short["add"] = 0
                EV.append(("add", d, n, a))
    stall = stall + 1 if sh and short is None else 0
    if STALL and stall >= STALL and not calls.get(d, False):
        rt = True; stall = 0; log.append((d, "stall"))
    if HEDGE and ok:
        w1, w2, x, dte = HEDGE
        if asg and not hz:
            L = legs(t, bt, nxt, dte)
            if L is not None:
                n = sh // 100; p1 = near(L[0], S[nxt] * (1 - w1)); cost = mid(p1)
                cash -= cost * 100 * n; hz.append(leg(p1, "P", n, sess, i + 1) | dict(cost=cost, k2=S[nxt] * (1 - w2)))
                if x == 0:                                             # spread up front
                    p2 = near(L[0][L[0].index < p1.name], S[nxt] * (1 - w2)); cash += mid(p2) * 100 * n
                    hz.append(leg(p2, "P", -n, sess, i + 1)); EV.append(("hedge", d, cost, mid(p2)))
                else:
                    EV.append(("hedge", d, cost, 0.0))
        elif hz and not sh:                                            # shares gone: sell the hedge
            for g in list(hz):
                qf = WH.fquote(t, bt, nxt, g)
                cash += g["n"] * 100 * (mid(qf) if qf is not None and qf.bid > 0 else intr(g, S[nxt])); hz.remove(g)
        elif x and len(hz) == 1 and hz[0]["n"] > 0:                    # convert to a spread once the lower put pays x of the cost
            h = hz[0]; L = legs(t, bt, d, (pd.Timestamp(h["expiration"]) - d).days, tol=0)
            if L is not None and len(L[0][L[0].index < h["strike"]]):
                p2 = near(L[0][L[0].index < h["strike"]], h["k2"])
                if p2.bid >= x * h["cost"]:
                    g = dict(right="P", strike=p2.name, expiration=h["expiration"], n=-h["n"], exp_s=h["exp_s"])
                    qf = WH.fquote(t, bt, nxt, g)
                    if qf is not None and qf.bid > 0:
                        cash += mid(qf) * 100 * h["n"]; hz.append(g); EV.append(("convert", d, h["cost"], mid(qf)))
    if HALF and asg and ok and sh >= 200:
        w, dte = HALF
        L = legs(t, bt, nxt, dte)
        if L is not None:
            m = sh // 200; c1 = near(L[1], S[nxt]); c2 = near(L[1][L[1].index > c1.name], S[nxt] * (1 + w))
            cash += m * 100 * S[nxt] - (mid(c1) - mid(c2)) * 100 * m; sh -= m * 100
            hz += [leg(c1, "C", m, sess, i + 1), leg(c2, "C", -m, sess, i + 1)]; EV.append(("half", d, m, mid(c1) - mid(c2)))
    if PSKIP and sh == 0 and short is None:
        if PSKIP == "rule" and PO[-2:] == [1, 1]:
            cool = i + 5; PO.append(None); EV.append(("skip", d))
        elif PSKIP == "rand" and ca and RNG.random() < PRAND:
            cool = i + 5; EV.append(("skip", d))
    return cash, sh, short, rt, stall, cool


def run(bt, name, quiet=False, croll_to=None, **kw):
    WH.__dict__.update(FLAGS | kw)
    globals().update(FLAGS | kw)
    EV.clear()
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~BLK, fill=0.5, croll_to=croll_to)
    if not quiet:
        s = WH.stats(e)
        n = {k: sum(l[1] == k for l in log) for k in ("assigned", "rolled", "called away", "closed21", "stall")}
        yrs = {y: e[str(y)].iloc[-1] / e[:str(y - 1)].iloc[-1] - 1 for y in (2022, 2024)}
        print(f"{name:36s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} {s['cagr 2023+'] * 100:6.2f} "
              f"{yrs[2022] * 100:6.1f} {yrs[2024] * 100:6.1f} {n}", flush=True)
    return e, log


def stall_report(bt, log):
    S, sess = bt.t["QQQ"].close, list(bt.sessions)
    rows = []
    for j, l in enumerate(log):
        if l[1] != "stall":
            continue
        s = next((x for x in log[j + 1:] if x[1] == "sold C"), None)
        if s is None:
            continue
        k, prem, ex = s[2], s[3], pd.Timestamp(s[4])
        if ex > S.index[-1]:                                                # expiry past the data end: outcome unknown
            continue
        se = S[S.index <= ex].iloc[-1]
        i = S.index.get_loc(S[S.index <= ex].index[-1])                     # position in S (its history can start before the sessions)
        later = S.iloc[i:i + 21].max() if se > k else np.nan
        rows.append(dict(away=se > k, prem=prem / k, cap=max(se - k, 0) / k, miss20=(later / k - 1) if se > k else np.nan))
    r = pd.DataFrame(rows)
    if len(r):
        print(f"    {len(r)} stall calls, called away {r.away.mean() * 100:.0f}%, premium {r.prem.mean() * 100:.2f}% of strike, "
              f"upside above strike at expiry {r.cap.mean() * 100:.2f}%, after call-away QQQ max next 20d {r.miss20.mean() * 100:+.2f}% over strike")


def post_blackout(bt):
    """Event study: first non-blackout session after each blackout; 7d 0.20 put vs 14d 0.50/0.25 call spread at mid."""
    t, S, sess = bt.t["QQQ"], bt.t["QQQ"].close, list(bt.sessions)
    first = [d for a, d in zip(sess, sess[1:]) if BLK.get(a, False) and not BLK.get(d, False)]
    rows = []
    for d in first:
        L7, L14 = legs(t, bt, d, 7, 3), legs(t, bt, d, 14, 4)
        if L7 is None or L14 is None:
            continue
        p = L7[0].iloc[(L7[0].delta.abs() - 0.20).abs().argmin()]
        c1 = L14[1].iloc[(L14[1].delta - 0.50).abs().argmin()]; c2 = L14[1].iloc[(L14[1].delta - 0.25).abs().argmin()]
        if c2.name <= c1.name or max(pd.Timestamp(p.expiration), pd.Timestamp(c1.expiration)) > S.index[-1]:   # no settlement past the data end
            continue
        sp, sc = S[S.index <= p.expiration].iloc[-1], S[S.index <= c1.expiration].iloc[-1]
        put = (mid(p) - max(p.name - sp, 0)) / p.name                      # per $ collateral
        deb = mid(c1) - mid(c2)
        cs = (min(max(sc - c1.name, 0), c2.name - c1.name) - deb) / deb    # per $ debit
        rows.append(dict(d=d, put=put, cs=cs, deb=deb / S[d], q7=sp / S[d] - 1, q14=sc / S[d] - 1))
    r = pd.DataFrame(rows)
    print(f"  {len(r)} first post-blackout sessions; QQQ next 7d {r.q7.mean() * 100:+.2f}%, 14d {r.q14.mean() * 100:+.2f}%")
    print(f"  7d 0.20 put: {r.put.mean() * 1e4:+.1f} bp of collateral/trade, t {tstat(r.put):.2f}, win {(r.put > 0).mean() * 100:.0f}%, worst {r.put.min() * 100:+.2f}%")
    print(f"  14d call spread: {r.cs.mean() * 100:+.1f}% of debit/trade, t {tstat(r.cs):.2f}, win {(r.cs > 0).mean() * 100:.0f}%, debit {r.deb.mean() * 100:.2f}% of spot")
    b = -r.put.min()                                                  # debit = the put's worst loss per $ collateral
    print(f"  risk-matched (debit = put's worst loss {b * 100:.2f}% of collateral): call spread {r.cs.mean() * b * 1e4:+.1f} bp/trade, "
          f"sum {r.cs.sum() * b * 100:+.2f}% vs put sum {r.put.sum() * 100:+.2f}%")
    print("  by year (put bp / cs % debit): " + "; ".join(f"{y} {g.put.mean() * 1e4:+.0f}/{g.cs.mean() * 100:+.0f} n{len(g)}" for y, g in r.groupby(r.d.dt.year)))


def strip(bt):
    """Standalone: 30d ATM long put, straddle, 2P+1C, entries non-overlapping, held to expiry; per $ debit."""
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    r5, sma = S.pct_change(5), S.rolling(50).mean()
    setups = {"every expiry": pd.Series(True, S.index), "QQQ 5d <= -3%": r5 <= -0.03, "QQQ < SMA50": S < sma}
    for fills in ("mid", "natural"):
        for nm, on in setups.items():
            rows, busy = [], pd.Timestamp(0)
            for d in bt.sessions:
                if d <= busy or not on.get(d, False):
                    continue
                L = legs(t, bt, d, 30, 5)
                if L is None:
                    continue
                k = L[0].index[np.abs(L[0].index - S[d]).argmin()]
                if k not in L[1].index or pd.Timestamp(L[0].loc[k].expiration) > S.index[-1]:   # no settlement past the data end
                    continue
                p, c = L[0].loc[k], L[1].loc[k]
                px = (lambda r: mid(r)) if fills == "mid" else (lambda r: r.ask)
                se = S[S.index <= p.expiration].iloc[-1]
                P, C = max(k - se, 0), max(se - k, 0)
                rows.append(dict(d=d, put=P / px(p) - 1, strad=(P + C) / (px(p) + px(c)) - 1, strip=(2 * P + C) / (2 * px(p) + px(c)) - 1))
                busy = p.expiration
            r = pd.DataFrame(rows)
            print(f"  [{fills}] {nm}: n {len(r)} " + "  ".join(
                f"{c} {r[c].mean() * 100:+.1f}% t {tstat(r[c]):.2f} win {(r[c] > 0).mean() * 100:.0f}%" for c in ("put", "strad", "strip")))
            if fills == "mid" and nm != "every expiry":
                print("      by year strip: " + "; ".join(f"{y} {g.strip.mean() * 100:+.0f}% n{len(g)}" for y, g in r.groupby(r.d.dt.year)))


BLK = PICK = None
HDR = f"{'run':36s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}"


def main():
    global BLK, PICK
    what = sys.argv[1:] or ["dte45", "stall", "two", "post", "hedge", "half", "pause", "strip"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    PICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    WH.__dict__.update(extra=extra, hzval=hzval, **FLAGS)
    print(HDR)
    run(bt, "base")
    if "dte45" in what:
        print("-- 2 45 DTE put, scheduled close")
        run(bt, "45d put, close at 21 days left", PDTE=45, CLOSE=21)
        run(bt, "45d put, hold to expiry", PDTE=45)
        run(bt, "30d put, close at 14 days left", PDTE=30, CLOSE=14)
    if "stall" in what:
        print("-- 3 stalled assignment: one higher-delta call after 20 sessions")
        for dl in (0.60, 0.70, 0.80):
            _, log = run(bt, f"stall 20 -> 7d {dl:.2f} call", STALL=20, croll_to=(dl, 7))
            stall_report(bt, log)
        run(bt, "stall 10 -> 7d 0.70 call", STALL=10, croll_to=(0.70, 7))
    if "two" in what:
        print("-- 4 two-step put (10 delta, add at 0.20)")
        for a in (1 / 3, 0.5, 0.0):
            run(bt, f"two-step, first lot {a:.0%}", TWO=a)
            adds = [x for x in EV if x[0] == "add"]
            print(f"    adds {len(adds)}")
    if "post" in what:
        print("-- 5 first session after the earnings blackout")
        post_blackout(bt)
    if "hedge" in what:
        print("-- 6 protective put on assigned shares -> spread")
        run(bt, "hedge: 30d put -3%, kept", HEDGE=(0.03, 0.08, None, 30))
        run(bt, "hedge: spread -3/-8% up front", HEDGE=(0.03, 0.08, 0, 30))
        for x in (0.3, 0.5, 0.75):
            run(bt, f"hedge: sell -8% once bid >= {x:.0%} cost", HEDGE=(0.03, 0.08, x, 30))
            ev = [e for e in EV if e[0] == "convert"]
            print(f"    hedges {sum(e[0] == 'hedge' for e in EV)}, converted {len(ev)}, recovered {np.mean([e[3] / e[2] for e in ev]) * 100 if ev else 0:.0f}% of cost")
    if "half" in what:
        print("-- 8 half the assigned shares -> call spread")
        for w in (0.05, 0.10):
            run(bt, f"half -> 30d ATM/+{w:.0%} call spread", HALF=(w, 30))
    if "pause" in what:
        print("-- 9 pause one week after two losing puts")
        e1, _ = run(bt, "pause after 2 losses (rule)", PSKIP="rule")
        k = sum(x[0] == "skip" for x in EV)
        _, log0 = run(bt, "base", quiet=True)
        p = k / max(sum(l[1] == "called away" for l in log0), 1)
        s1 = WH.stats(e1)
        cs, sh = [], []
        for seed in range(20):
            e, _ = run(bt, "", quiet=True, PSKIP="rand", PRAND=p, RNG=np.random.default_rng(seed))
            s = WH.stats(e); cs.append(s["cagr"]); sh.append(s["sharpe"])
        print(f"    rule skips {k}; random skip after call-away (p {p:.2f}, 20 seeds): CAGR {np.mean(cs) * 100:.2f} "
              f"[{np.min(cs) * 100:.2f}..{np.max(cs) * 100:.2f}], Sharpe {np.mean(sh):.2f}; rule rank {np.mean(np.array(sh) >= s1['sharpe']):.2f} (share of seeds >= rule)")
    if "strip" in what:
        print("-- 10 strip (2P+1C) vs straddle vs long put, standalone")
        strip(bt)


if __name__ == "__main__":
    main()
