"""Ten add-ons to the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap
earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12. Base = wheel_ideas_batch6.run.
  1 cwait   no call for W sessions after a put assignment, then the normal signal.
  2 anchor  first put after a call-away at the old call strike if its delta is inside a band, else the usual 0.20.
  3 cback   buy back an OTM call once the call signal is off, only while ask < x premium.
  4 touch   intraday strike touch before expiry vs assignment and loss; RV-based touch odds as a predictor and gate.
  5 breadth 30d 0.40/0.20 bear put spread when QQQ is near its high but QQQE/QQQ falls, vs after QQQ itself falls.
  6 bcs     put stop (ask >= m x premium) then cash vs a 7d 0.30/0.15 bear call spread while QQQ keeps falling.
  7 hurdle  put only if mid credit - fee >= m x T-bill yield on the strike over the days to expiry.
  8 ndelta  covered calls sized to a target net delta vs all lots and a fixed half.
  9 vega    0.5x 3% OTM 30d protective put: replace when vega < v x entry vega vs a fixed 21-session roll, same budget.
 10 wsell   wheel with a -3%/-5% wing; sell the wing once the short put is under 10 delta and the wing has a bid.
"""
import dataclasses
import inspect
import sys

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FEE = 0.65
FLAGS = dict(CWAIT=0, ANCH=None, CBACK=None, HURD=None, NDT=None, WSELL=None, PSTOP=None, BCS=None)
L = WH.L = {}
SRC = inspect.getsource(WH.wheel)
REP = [
    ("cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0",
     "cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0; aw = -99; ck = None; bcs = None"),
    ('basis = k - short["bid"]; xp = False', 'basis = k - short["bid"]; xp = False; aw = i'),
    ('log.append((d, "called away")); xp = False', 'log.append((d, "called away")); xp = False; ck = k'),
    ("        if exit is not None and sh and short is None",
     "        cash, short, long, bcs, cool = extra(t, bt, sess, i, d, S, calls, cash, short, long, bcs, cool, log)\n"
     "        if exit is not None and sh and short is None"),
    ('"C" if (rt or calls.get(d, False)) and', '"C" if (rt or calls.get(d, False)) and i >= aw + CWAIT and'),
    ("                if row is not None:\n                    n = ch[1] if ch is not None else sh // 100 if right == \"C\" else",
     "                if row is not None and right == \"P\":\n"
     "                    row, ck = phook(t, bt, f, row, ck)\n"
     "                if row is not None:\n"
     "                    n = ch[1] if ch is not None else (sh // 100 if NDT is None else ncalls(sh, row)) if right == \"C\" else"),
    ('long = dict(strike=w.strike, n=n, exp_s=short["exp_s"])',
     'long = dict(strike=w.strike, n=n, exp_s=short["exp_s"], expiration=w.expiration, right="P")'),
    ('* 100 * long["n"] if long else 0)\n',
     '* 100 * long["n"] if long else 0) - (bval(S[d], bcs) if bcs else 0)\n'),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
mid = lambda r: (r.bid + r.ask) / 2
ncdf = lambda x: 0.5 * (1 + np.vectorize(__import__("math").erf)(np.asarray(x, float) / 2 ** .5))
npdf = lambda x: np.exp(-x * x / 2) / (2 * np.pi) ** .5
BLK = PICK = None


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def bval(s, b):
    return (max(s - b["k1"], 0) - max(s - b["k2"], 0)) * 100 * b["n"]


def phook(t, bt, f, row, ck):
    """Put sale hook: anchor the first put after a call-away (2), cash-yield hurdle (7)."""
    if WH.ANCH and ck is not None:
        g = t.surface(f, "P", bt.rate[f]); g = g[(g.expiration == row.expiration) & (g.bid > 0)]
        a = g.iloc[(g.strike - ck).abs().argmin()] if len(g) else None
        ok = a is not None and abs(a.strike - ck) < 0.51 and WH.ANCH[0] <= abs(a.delta) <= WH.ANCH[1]
        L.setdefault("anch", []).append(dict(f=f, ck=ck, ok=ok, k0=row.strike, p0=mid(row) / row.strike, d0=abs(row.delta),
                                             k1=a.strike if ok else np.nan, p1=mid(a) / a.strike if ok else np.nan,
                                             d1=abs(a.delta) if ok else np.nan, exp=row.expiration, spot=row.spot))
        if ok:
            row = a
    if WH.HURD is not None:
        days = max((pd.Timestamp(row.expiration) - f).days, 1)
        if mid(row) - FEE / 100 < WH.HURD * row.strike * bt.rate[f] * days / 365:
            L.setdefault("hskip", []).append(f)
            return None, ck
    return row, None


def ncalls(sh, row):
    lots = sh // 100
    if WH.NDT == "half":
        return lots // 2
    return int(min(lots, max(0, round((1 - WH.NDT) * sh / (100 * abs(row.delta))))))


def extra(t, bt, sess, i, d, S, calls, cash, short, long, bcs, cool, log):
    nxt = sess[i + 1] if i + 1 < len(sess) and sess[i + 1] not in t.splits else None
    if bcs and d >= bcs["exp_s"]:                                       # bear call spread settles on its expiry close
        cash -= bval(S[d], bcs); L.setdefault("bcs", []).append(dict(bcs, pnl=bcs["cr"] - bval(S[d], bcs), s1=S[d])); bcs = None
    if nxt is None:
        return cash, short, long, bcs, cool
    if WH.CBACK is not None and short and short["right"] == "C" and not calls.get(d, False) and S[d] < short["strike"]:
        q = WH.quote(t, bt, d, short)
        if q is not None and q.ask < WH.CBACK * short["bid"]:
            qf = WH.fquote(t, bt, nxt, short)
            if qf is not None:
                cash -= mid(qf) * 100 * short["n"]; log.append((d, "bought C")); L.setdefault("cb", []).append((d, short["strike"], short["exp_s"]))
                short = None
    if WH.WSELL is not None and long and short and short["right"] == "P" and d < short["exp_s"]:
        q, ql = WH.quote(t, bt, d, short), WH.quote(t, bt, nxt, long)
        if q is not None and abs(q.delta) < WH.WSELL and ql is not None and ql.bid > 0:
            cash += ql.bid * 100 * long["n"]
            L.setdefault("ws", []).append(dict(d=d, bid=ql.bid * 100 * long["n"], k=long["strike"], n=long["n"], exp_s=long["exp_s"]))
            log.append((d, "sold wing")); long = None
    if WH.PSTOP and short and short["right"] == "P":
        q = WH.quote(t, bt, d, short)
        if q is not None and q.ask >= WH.PSTOP[0] * short["bid"]:
            qf = WH.fquote(t, bt, nxt, short)
            if qf is not None:
                cash -= mid(qf) * 100 * short["n"]; L.setdefault("stop", []).append(d); log.append((d, "stopped P"))
                short = None; cool = i + 1 + WH.PSTOP[1]
    if WH.BCS and short is None and bcs is None and i < cool and S[d] < S[sess[max(i - 5, 0)]]:
        c = t.surface(nxt, "C", bt.rate[nxt])
        if c is not None and len(c):
            u = c.dte.unique(); e = u[np.argmin(np.abs(u - 7))]
            g = c[(c.dte == e) & (c.bid > 0)]
            if abs(e - 7) <= 3 and len(g):
                a, b = g.iloc[(g.delta - 0.30).abs().argmin()], g.iloc[(g.delta - 0.15).abs().argmin()]
                if b.strike > a.strike and pd.Timestamp(a.expiration) <= sess[-1]:   # expiry past the data end: skip (no settle at the last close)
                    n = max(1, int(WH.BCS * cash / ((b.strike - a.strike) * 100)))     # max loss = BCS x cash
                    cr = (mid(a) - mid(b)) * 100 * n - 2 * FEE * n
                    k = np.searchsorted(sess, a.expiration, side="right") - 1
                    bcs = dict(k1=a.strike, k2=b.strike, n=n, cr=cr, exp_s=sess[min(max(k, i + 2), len(sess) - 1)], d=nxt, s0=S[nxt])
                    cash += cr
    return cash, short, long, bcs, cool


def run(bt, name, lev=1.0, wing=None, quiet=False, puts=None, **kw):
    WH.__dict__.update(FLAGS | kw); L.clear()
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~BLK if puts is None else puts, fill=0.5, lev=lev, wing=wing)
    if not quiet:
        pr(name, e, log)
    return e, log


def pr(name, e, log=()):
    s = WH.stats(e)
    n = {k: sum(l[1] == k for l in log) for k in ("assigned", "rolled", "called away")}
    yrs = {y: e[str(y)].iloc[-1] / e[:str(y - 1)].iloc[-1] - 1 for y in (2022, 2024)}
    print(f"{name:40s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} {s['cagr 2023+'] * 100:6.2f} "
          f"{yrs[2022] * 100:6.1f} {yrs[2024] * 100:6.1f} {n}", flush=True)


def puts_of(log):
    """Base put trades: sale day, strike, expiry, premium, outcome (assigned / rolled / expired)."""
    out, cur = [], None
    for l in log:
        if l[1] == "sold P":
            cur = dict(f=l[0], k=l[2], bid=l[3], exp=pd.Timestamp(l[4]), out="expired"); out.append(cur)
        elif cur and l[1] in ("assigned", "rolled"):
            cur["out"], cur["end"] = l[1], l[0]; cur = None
        elif l[1].startswith("sold"):
            cur = None
    return pd.DataFrame(out)


def touch_test(bt, log):
    t = bt.t["QQQ"]; S, lo = t.close, t.bars.low
    p = puts_of(log)
    r20 = S.pct_change().rolling(20).std() * 252 ** .5
    rows = []
    for _, x in p.iterrows():
        if x.exp > S.index[-1]:                                         # expiry past the data end: outcome unknown
            continue
        end =x.get("end") if isinstance(x.get("end"), pd.Timestamp) else x.exp
        w = lo[(lo.index > x.f) & (lo.index <= end)]
        se = S[S.index <= x.exp].iloc[-1]
        T = max((x.exp - x.f).days, 1) / 365
        sg = r20.asof(x.f)
        # reflection-principle touch odds with 20d RV in place of IV
        pt = min(1.0, 2 * float(ncdf(np.log(x.k / S.asof(x.f)) / (sg * T ** .5)))) if sg > 0 else np.nan
        rows.append(dict(f=x.f, touch=len(w) > 0 and w.min() <= x.k, itm=x.out != "rolled" and se < x.k, out=x.out,
                         loss=max(x.k - se, 0) / x.k if x.out != "rolled" else 0, prem=x.bid / x.k, pt=pt))
    df = pd.DataFrame(rows)
    print(f"  {len(df)} puts: touched {df.touch.mean() * 100:.1f}%, expired ITM {df.itm.mean() * 100:.1f}%, rolled "
          f"{(df.out == 'rolled').mean() * 100:.1f}%; touched -> ITM {df[df.touch].itm.mean() * 100:.0f}%, "
          f"loss/strike if touched {df[df.touch].loss.mean() * 1e4:.0f} bp vs untouched {df[~df.touch].loss.mean() * 1e4:.1f} bp")
    df["q"] = pd.qcut(df.pt, 3, labels=["low", "mid", "high"])
    for q, g in df.groupby("q", observed=True):
        net = (g.prem - g.loss) * 1e4
        print(f"    RV touch odds {q:4s} (mean {g.pt.mean():.2f}): n {len(g)}, touched {g.touch.mean() * 100:.0f}%, ITM {g.itm.mean() * 100:.0f}%, "
              f"premium {g.prem.mean() * 1e4:.1f} bp, loss {g.loss.mean() * 1e4:.1f} bp, net {net.mean():+.1f} bp (t {tstat(net):.2f})")
    hi = pd.Series(False, bt.t["QQQ"].close.index)
    cut = df.pt.quantile(2 / 3)
    sig = pd.Series(2 * ncdf(np.log(1 - 0.012) / (r20 * (7 / 365) ** .5)), r20.index)     # day-level odds at a typical 0.20-delta 1.2% OTM strike
    cx = df.set_index("f").pt.expanding(20).quantile(2 / 3).shift(1)                   # gate cutoff from earlier puts only
    cx = cx[~cx.index.duplicated(keep="last")].reindex(sig.index, method="ffill")
    hi |= (sig > cx).reindex(hi.index, fill_value=False)
    print(f"  gate: top-tercile cutoff {cut:.2f} = 20d RV above {(sig > cut).groupby(sig > cut).size().get(True, 0)} sessions")
    return hi


def breadth_test(bt, e0):
    S = bt.t["QQQ"].close
    eq = data.bars("QQQE", "2019-01-01")["adj_close"].reindex(S.index).ffill()
    rel = (eq / S).pct_change(20)
    near_hi = S >= 0.98 * S.rolling(252).max()
    sigs = {"breadth: QQQ <=2% off high, QQQE/QQQ 20d <= -2%": near_hi & (rel <= -0.02),
            "breadth: QQQ <=2% off high, QQQE/QQQ 20d <= -3%": near_hi & (rel <= -0.03),
            "QQQ falling: first close 3% under 20d high": (S < 0.97 * S.rolling(20).max()) & (S.shift() >= 0.97 * S.rolling(20).max().shift()),
            "QQQ falling: close under 50d SMA (cross)": (S < S.rolling(50).mean()) & (S.shift() >= S.rolling(50).mean().shift()),
            "placebo: every 21st session": pd.Series(np.arange(len(S)) % 21 == 0, S.index)}
    t, sess = bt.t["QQQ"], [d for d in bt.sessions if d in S.index]
    for name, sg in sigs.items():
        tr, busy = [], None
        for i, d in enumerate(sess[:-1]):
            if not sg.get(d, False) or (busy is not None and d < busy):
                continue
            f = sess[i + 1]
            g = t.surface(f, "P", bt.rate[f])
            if g is None or g.empty:
                continue
            u = g.dte.unique(); e = u[np.argmin(np.abs(u - 30))]
            g = g[(g.dte == e) & (g.bid > 0)]
            if abs(e - 30) > 7 or len(g) < 4:
                continue
            a, b = g.iloc[(g.delta.abs() - 0.40).abs().argmin()], g.iloc[(g.delta.abs() - 0.20).abs().argmin()]
            if b.strike >= a.strike or pd.Timestamp(a.expiration) > S.index[-1]:   # no settlement past the data end
                continue
            deb =mid(a) - mid(b) + 2 * FEE / 100
            se = S[S.index <= a.expiration].iloc[-1]
            pay = max(a.strike - se, 0) - max(b.strike - se, 0)
            tr.append(dict(d=f, r=pay / deb - 1, q=se / S[f] - 1, end=a.expiration)); busy = pd.Timestamp(a.expiration)
        df = pd.DataFrame(tr)
        if df.empty:
            print(f"  {name}: no trades"); continue
        yr = df.groupby(df.d.dt.year).r.mean().round(2).to_dict()
        print(f"  {name}: n {len(df)}, mean {df.r.mean() * 100:+.1f}%/debit (t {tstat(df.r):.2f}), win {(df.r > 0).mean() * 100:.0f}%, "
              f"QQQ to expiry {df.q.mean() * 100:+.2f}%; by year {yr}")
        # overlay: 1% of equity per trade on the wheel
        r = e0.pct_change().fillna(0)
        add = pd.Series(0.0, e0.index)
        for x in df.itertuples():
            k = e0.index.searchsorted(pd.Timestamp(x.end), side="right") - 1
            add.iloc[k] += 0.01 * x.r
        pr(f"    wheel + 1%/trade overlay", (1 + r + add).cumprod())


def vega_test(bt, e0):
    """Protective 3% OTM ~30d put on 0.5x the wheel's equity, marked at mid daily, bought/sold at mid + fee."""
    t, S = bt.t["QQQ"], bt.t["QQQ"].close
    sess = [d for d in bt.sessions if d in S.index]

    def vega(r, s):
        T = max(r.dte, 1) / 365; sg = r.iv
        d1 = (np.log(s / r.strike) + 0.5 * sg ** 2 * T) / (sg * T ** .5)
        return s * npdf(d1) * T ** .5

    def sim(mode, v):
        """Daily hedge return per $ of notional, and premium spent per $ of notional."""
        out, spent, h = {}, 0.0, None
        for i, d in enumerate(sess):
            pnl = 0.0
            if h is not None:
                g = t.surface(d, "P", bt.rate[d])
                q = g[(g.strike == h["k"]) & (g.expiration == h["exp"])] if g is not None else []
                if not len(q) and d < h["exp"]:                           # quote gap before expiry (e.g. 2023-12-27/28 adjusted-only chain): hold, carry the last mark
                    out[d] = 0.0
                    continue
                val = mid(q.iloc[0]) if len(q) else max(h["k"] - S[d], 0)
                pnl = (val - h["val"]) * h["u"]; h["val"] = val
                exp = d >= h["exp"] or len(q) == 0
                swap = exp or (mode == "fixed" and i - h["i"] >= v) or (mode == "vega" and len(q) and q.iloc[0].iv > 0 and vega(q.iloc[0], S[d]) < v * h["v0"])
                if swap:
                    pnl -= FEE / 100 * h["u"] * (not exp); h = None
            if h is None:
                g = t.surface(d, "P", bt.rate[d])
                if g is not None and len(g):
                    u = g.dte.unique(); e = u[np.argmin(np.abs(u - 30))]
                    g = g[(g.dte == e) & (g.bid > 0) & (g.iv > 0)]
                    if len(g):
                        r = g.iloc[(g.strike - 0.97 * S[d]).abs().argmin()]
                        uu = 1 / S[d]                                       # units per $ of notional
                        h = dict(k=r.strike, exp=pd.Timestamp(r.expiration), val=mid(r), u=uu, i=i, v0=vega(r, S[d]))
                        spent += (mid(r) + FEE / 100) * uu; pnl -= FEE / 100 * uu
            out[d] = pnl
        return pd.Series(out), spent / (len(sess) / 252)

    r = e0.pct_change().fillna(0)
    base, b0 = sim("fixed", 21)
    print(f"  fixed 21-session roll: {b0 * 100:.2f}% of notional per year")
    pr("    wheel + 0.5x fixed roll", (1 + r + 0.5 * base.reindex(r.index).fillna(0)).cumprod())
    for v in (0.4, 0.5, 0.6, 0.7, 0.8):
        h, b = sim("vega", v)
        x = 0.5 * b0 / b                                                    # same annual premium budget
        print(f"  vega < {v:.1f} x entry: {b * 100:.2f}%/yr per notional, sized {x:.2f}x to match")
        pr(f"    wheel + vega {v:.1f} refresh", (1 + r + x * h.reindex(r.index).fillna(0)).cumprod())
    for n in (10, 15):
        h, b = sim("fixed", n); x = 0.5 * b0 / b
        pr(f"    wheel + fixed {n}-session roll ({x:.2f}x)", (1 + r + x * h.reindex(r.index).fillna(0)).cumprod())


def main():
    global BLK, PICK
    what = sys.argv[1:] or ["cwait", "anchor", "cback", "touch", "breadth", "bcs", "hurdle", "ndelta", "vega", "wsell"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    PICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    WH.__dict__.update(extra=extra, phook=phook, ncalls=ncalls, bval=bval, L=L, **FLAGS)
    S = bt.t["QQQ"].close
    print(f"{'run':40s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")
    e0, log = run(bt, "base")
    if "cwait" in what:
        print("-- 1 wait after assignment")
        ad = [l[0] for l in log if l[1] == "assigned"]
        calls = WH.rules(bt, "QQQ")["down+intra"]
        for h in (1, 2, 3):
            r = (S.shift(-h) / S - 1).reindex(ad)
            print(f"  QQQ {h} sessions after assignment: mean {r.mean() * 100:+.2f}% (t {tstat(r.dropna()):.2f}), "
                  f"call signal on the assignment day {calls.reindex(ad).mean() * 100:.0f}%")
        for w in (1, 2, 3, 5):
            _, l = run(bt, f"wait {w} sessions", CWAIT=w)
    if "anchor" in what:
        print("-- 2 first put after call-away at the old call strike")
        for band in ((0.15, 0.30), (0.10, 0.35), (0.10, 0.50)):
            _, l = run(bt, f"anchor, delta band {band}", ANCH=band)
            a = pd.DataFrame(L.get("anch", []))
            ok = a[a.ok]
            se = np.array([S[S.index <= pd.Timestamp(x)].iloc[-1] for x in ok.exp])
            print(f"    {len(a)} call-aways, {len(ok)} in band; premium {ok.p1.mean() * 1e4:.1f} bp vs 0.20 put {ok.p0.mean() * 1e4:.1f} bp, "
                  f"delta {ok.d1.mean():.2f} vs {ok.d0.mean():.2f}; assigned (back in at the exit strike) {(se < ok.k1).mean() * 100:.0f}% "
                  f"vs 0.20 put {(se < ok.k0).mean() * 100:.0f}%")
    if "cback" in what:
        print("-- 3 buy back OTM calls when the call signal clears")
        for x in (1.0, 0.75, 0.5, 0.25):
            _, l = run(bt, f"buyback ask < {x:.2f} x premium", CBACK=x)
            print(f"    {len(L.get('cb', []))} buybacks")
    if "touch" in what:
        print("-- 4 strike touch")
        hi = touch_test(bt, log)
        run(bt, "skip puts on top-tercile RV touch odds", puts=~BLK & ~hi)
    if "breadth" in what:
        print("-- 5 bear put spread on breadth vs on QQQ falling")
        breadth_test(bt, e0)
    if "bcs" in what:
        print("-- 6 put stop, then cash vs bear call spread")
        for m in (2.0, 3.0):
            for c in (3, 5):
                run(bt, f"stop {m:.0f}x, cool {c}, cash", PSTOP=(m, c))
                for b in (0.01, 0.02):
                    run(bt, f"stop {m:.0f}x, cool {c}, BCS max loss {b:.0%}", PSTOP=(m, c), BCS=b)
                    x = pd.DataFrame(L.get("bcs", []))
                    if len(x):
                        reb = x.s1 / x.s0 - 1 > 0.02
                        print(f"      {len(x)} spreads, P&L ${x.pnl.sum():,.0f}, win {(x.pnl > 0).mean() * 100:.0f}%, "
                              f"rebounds > 2%: {reb.sum()} costing ${x[reb].pnl.sum():,.0f}")
    if "hurdle" in what:
        print("-- 7 cash-yield hurdle")
        for m in (1, 2, 3, 4, 6):
            run(bt, f"credit >= {m}x T-bill yield", HURD=m)
            print(f"    {len(L.get('hskip', []))} skipped put days")
    if "ndelta" in what:
        print("-- 8 covered calls to a target net delta")
        for nd in (0.6, 0.7, 0.8, "half"):
            run(bt, f"net delta target {nd}", NDT=nd)
    if "vega" in what:
        print("-- 9 hedge refresh on vega vs fixed roll")
        vega_test(bt, e0)
    if "wsell" in what:
        print("-- 10 sell the wing when the short put is under 10 delta")
        on = pd.Series(True, S.index)
        for w in (0.03, 0.05):
            run(bt, f"wing -{w * 100:.0f}% held", wing=(w, on))
            for th in (0.10, 0.05):
                run(bt, f"wing -{w * 100:.0f}%, sold under {th:.2f} delta", wing=(w, on), WSELL=th)
                ws = pd.DataFrame(L.get("ws", []))
                if len(ws):
                    lost = sum(max(x.k - S[x.exp_s], 0) * 100 * x.n for x in ws.itertuples() if x.exp_s in S.index)   # expiry past the data end: still open, not counted
                    print(f"      {len(ws)} wings sold, recovered ${ws.bid.sum():,.0f}, payout given up ${lost:,.0f}")


if __name__ == "__main__":
    main()
