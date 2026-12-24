"""Ten add-ons to the final QQQ wheel (7-day 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same, mega-cap
earnings skip, tighter-spread tie rule, mid fills), 2020-03 to 2026-12. Fees: $0.65/contract where noted (the base has none).
  1 eff      put = highest strike whose effective buy price (strike - premium + fee) is >= m below QQQ, vs 0.20 delta.
  2 cbasis   call strike raised to the nearest liquid one where strike + premium >= the cycle's cost basis (plain:
             strike - put premium; adj: also minus the cycle's call premiums); block: no call instead.
  3 package  ITM call with time value <= x of spot: buy it back and sell the shares together at the close (then puts).
  4 hedge    ATM / -w put spread bought at the assignment close, closed at mid after H sessions.
  5 wingsel  put wing = the lower strike that cuts the most loss at QQQ -X% at expiry within a debit cap (x put premium),
             or the most per dollar; vs a fixed % wing. Wings at mid.
  6 dcal     7d 0.25-delta put + call sold, same strikes bought ~30d, all closed at the first expiry; quiet weeks = QQQ
             20d RV under its 1-year median. Standalone per $ debit and as an overlay on the wheel.
  7 xcs      cash-settled call spread (XND, priced off the QQQ chain) instead of the covered call, delta matched; the
             shares stay.
  8 earn     mega-cap report: ATM/-5% stock put spread vs ATM/-3% QQQ put spread, per $ of debit, vs QQQ's move.
  9 zebra    from an assignment: shares vs ZEBRA (2 x 0.70-delta long, 1 ATM short, ~60d) vs 0.90-delta call, same delta.
  10 cap     after a put expires worthless with QQQ up >= x since its sale, the next put's strike <= the old strike.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore -m engine.experiments.wheel_ideas_batch6 [tests]
"""
import os
import dataclasses
import json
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
FLAGS = dict(EFF=None, CB=None, PKG=None, HEDGE=None, WSEL=None, XCS=None, CAP=None)
SRC = inspect.getsource(WH.wheel)
REP = [
    ("cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0",
     "cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0; badj = 0; hz = []; lastP = None"),
    ('''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None\n''',
     '''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None
        for h in [h for h in hz if d >= h["exit"]]:
            hz.remove(h); cash += hexit(t, d, h)
        if PKG and short and short["right"] == "C" and "k2" not in short and S[d] > short["strike"] and d < short["exp_s"] and sh == 100 * short["n"]:
            q = t.quote(d, "C", short["strike"], short["expiration"])
            if q is not None and (q[0] + q[1]) / 2 - (S[d] - short["strike"]) <= PKG * S[d]:
                cash += sh * S[d] - (q[1] - fill * (q[1] - q[0])) * 100 * short["n"]; sh = 0; xp = True
                log.append((d, "packaged", int(np.searchsorted(sess, short["exp_s"])) - i)); short = None
'''),
    ('''            if short["right"] == "P" and S[d] < k:
                cash -= k * 100 * n; sh += 100 * n; log.append((d, "assigned")); basis = k - short["bid"]; xp = False''',
     '''            if "k2" in short:
                cash -= (max(S[d] - k, 0) - max(S[d] - short["k2"], 0)) * 100 * n
            elif short["right"] == "P" and S[d] < k:
                cash -= k * 100 * n; sh += 100 * n; log.append((d, "assigned")); basis = k - short["bid"]; xp = False; badj = basis
                if HEDGE:
                    c_, h_ = hedge(t, bt, d, sh, sess, i); cash -= c_; hz += h_'''),
    ('''            short = None\n        opt = 0.0''',
     '''            lastP = (k, short["spot"], S[d]) if short["right"] == "P" and S[d] >= k else None
            short = None\n        opt = 0.0'''),
    ("row = pick(t.surface(f, right, bt.rate[f]), dl,", "row = choose6(right, basis, badj, lastP, t.surface(f, right, bt.rate[f]), dl,"),
    ('''log.append((f, "sold " + right, row.strike, row.bid, row.expiration))''',
     '''log.append((f, "sold " + right, row.strike, row.bid, row.expiration)); lastP = None if right == "P" else lastP
                        badj -= (row.bid + fill * (row.ask - row.bid)) * 100 * n / sh if right == "C" else 0
                        if right == "C" and XCS:
                            short, c_ = xcs(t, bt, f, row, short, fill); cash += c_'''),
    ('''                            w = w.iloc[(w.strike - (1 - wing[0]) * row.strike).abs().argmin()]
                            if long:                                 # a roll left the old wing open: cash it at intrinsic (shortcut: no bid)
                                cash += max(long["strike"] - S[f], 0) * 100 * long["n"]
                            cash -= w.ask * 100 * n; long = dict(strike=w.strike, n=n, exp_s=short["exp_s"])''',
     '''                            w = wsel(w, row, wing)
                            if w is not None:
                                if long:                             # a roll left the old wing open: cash it at intrinsic (shortcut: no bid)
                                    cash += max(long["strike"] - S[f], 0) * 100 * long["n"]
                                cash -= (w.ask - fill * (w.ask - w.bid)) * 100 * n; long = dict(strike=w.strike, n=n, exp_s=short["exp_s"])'''),
    ('''* 100 * long["n"] if long else 0)\n''',
     '''* 100 * long["n"] if long else 0) + (max(S[d] - short["k2"], 0) * 100 * short["n"] if short and "k2" in short else 0) + sum(hval(t, d, h) for h in hz)\n'''),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)
mid = lambda r: (r.bid + r.ask) / 2
EFFLOG, CAPLOG, HZLOG = [], [], []


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def legs(t, bt, d, dte=7, tol=3):
    """Day's puts and calls (surface, by strike) at the expiry nearest dte, or None."""
    p, c = t.surface(d, "P", bt.rate[d]), t.surface(d, "C", bt.rate[d])
    if p is None or c is None or p.empty or c.empty:
        return None
    u = p.dte.unique(); e = u[np.argmin(np.abs(u - dte))]
    if abs(e - dte) > tol:
        return None
    return p[p.dte == e].set_index("strike"), c[c.dte == e].set_index("strike")


def near(g, k):
    return g.iloc[np.abs(g.index - k).argmin()]


def choose(right, basis, badj, lastP, surf, *a):
    row = PICK(surf, *a)
    if row is None:
        return None
    g = surf[(surf.expiration == row.expiration) & (surf.bid > 0)]
    if right == "P" and WH.EFF is not None:
        c = g[(g.strike - mid(g) + FEE / 100 <= g.spot * (1 - WH.EFF)) & (g.delta.abs() <= 0.5)]
        row = c.loc[c.strike.idxmax()] if len(c) else None
    elif right == "P" and WH.CAP is not None and lastP and lastP[2] / lastP[1] - 1 >= WH.CAP and row.strike > lastP[0]:
        c = g[g.strike <= lastP[0]]
        new = c.loc[c.strike.idxmax()] if len(c) else None
        CAPLOG.append(dict(k0=row.strike, k1=np.nan if new is None else new.strike, exp=row.expiration,
                           dprem=(mid(row) - (0 if new is None else mid(new))) / row.strike))
        row = new
    elif right == "C" and WH.CB is not None:
        b = badj if WH.CB.startswith("adj") else basis
        if row.strike + mid(row) < b:
            c = g[(g.strike > row.strike) & (g.strike + mid(g) >= b) & (g.ask - g.bid <= 0.5 * mid(g)) & (g.delta >= 0.05)]
            row = None if WH.CB.endswith("block") or not len(c) else c.loc[c.strike.idxmin()]
    if right == "P" and row is not None:
        EFFLOG.append(1 - (row.strike - mid(row) + FEE / 100) / row.spot)
    return row


def wsel(w, row, wing):
    if WH.WSEL is None:
        return w.iloc[(w.strike - (1 - wing[0]) * row.strike).abs().argmin()]
    cap, drop, how = WH.WSEL
    w = w[(w.strike < row.strike) & (w.ask > 0)]
    w = w[mid(w) <= cap * mid(row)]
    red = (w.strike - row.spot * (1 - drop)).clip(lower=0)
    if not len(w) or red.max() <= 0:
        return None
    return w.loc[red.idxmax() if how == "max" else (red / mid(w)).idxmax()]


def xcs(t, bt, f, row, short, fill):
    g = t.surface(f, "C", bt.rate[f])
    g = g[(g.expiration == row.expiration) & (g.strike > row.strike) & (g.delta > 0)]
    if not len(g):
        return short, 0
    w = g.iloc[(g.strike - row.strike * (1 + WH.XCS)).abs().argmin()]
    if w.delta >= row.delta:
        return short, 0
    n = short["n"]; m = max(1, round(n * row.delta / (row.delta - w.delta)))
    p1, c2 = row.bid + fill * (row.ask - row.bid), w.ask - fill * (w.ask - w.bid)
    return short | dict(n=m, k2=w.strike), ((m - n) * p1 - m * c2) * 100


def hedge(t, bt, d, sh, sess, i):
    w, H, dte = WH.HEDGE
    L = legs(t, bt, d, dte)
    if L is None:
        return 0, []
    p = L[0]; k1, k2 = near(p, t.close[d]), near(p, t.close[d] * (1 - w))
    if k2.name >= k1.name:
        return 0, []
    k = min(np.searchsorted(sess, k1.expiration, side="right") - 1, len(sess) - 1)
    n = sh // 100; cost = (mid(k1) - mid(k2)) * 100 * n + 2 * FEE * n
    xe = pd.Timestamp(k1.expiration)   # past the data end: exited at the last close at its quote, not settled at intrinsic
    return cost, [dict(k1=k1.name, k2=k2.name, exp=k1.expiration, exp_s=xe if xe > sess[-1] else sess[k], exit=sess[min(i + H, k)], n=n, cost=cost, d0=d)]


def hval(t, d, h):
    """Put spread at mid (intrinsic without a quote or on/after expiry)."""
    S, v = t.close[d], 0.0
    for k, sg in ((h["k1"], 1), (h["k2"], -1)):
        q = t.quote(d, "P", k, h["exp"]) if d < h["exp_s"] else None
        if q is None and d < h["exp_s"] and "v" in h:   # quote gap before expiry (e.g. 2023-12-27/28): carry the last mark
            return h["v"]
        v += sg * (max(k - S, 0) if q is None else (q[0] + q[1]) / 2)
    h["v"] = v * 100 * h["n"]
    return h["v"]


def hexit(t, d, h):
    v = hval(t, d, h) - (2 * FEE * h["n"] if d < h["exp_s"] else 0)
    HZLOG.append(dict(d0=h["d0"], d1=d, pnl=v - h["cost"], qqq=(t.close[d] / t.close[h["d0"]] - 1) * 100 * h["n"] * t.close[h["d0"]]))
    return v


def run(bt, name, lev=1.0, wing=None, quiet=False, **kw):
    WH.__dict__.update(FLAGS | kw)
    EFFLOG.clear(); CAPLOG.clear(); HZLOG.clear()
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~BLK, fill=0.5, lev=lev, wing=wing)
    if not quiet:
        s = WH.stats(e)
        n = {k: sum(l[1] == k for l in log) for k in ("assigned", "rolled", "called away", "packaged")}
        yrs = {y: e[str(y)].iloc[-1] / e[:str(y - 1)].iloc[-1] - 1 for y in (2022, 2024)}
        print(f"{name:36s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f} {s['cagr 2020-22'] * 100:6.2f} {s['cagr 2023+'] * 100:6.2f} "
              f"{yrs[2022] * 100:6.1f} {yrs[2024] * 100:6.1f} {n}", flush=True)
    return e, log


def wheel_runs(bt, what):
    print(f"{'run':36s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")
    e0, log = run(bt, "base")
    print(f"  base puts: effective discount (strike - premium + fee vs QQQ) mean {np.mean(EFFLOG) * 100:.2f}% "
          f"p10/50/90 {np.percentile(EFFLOG, 10) * 100:.2f}/{np.percentile(EFFLOG, 50) * 100:.2f}/{np.percentile(EFFLOG, 90) * 100:.2f}%")
    if "eff" in what:
        print("-- 1 effective price floor")
        for m in (0.01, 0.015, 0.02, 0.025, 0.03, 0.04):
            run(bt, f"eff discount >= {m * 100:.1f}%", EFF=m)
            print(f"    mean discount {np.mean(EFFLOG) * 100:.2f}%, {len(EFFLOG)} puts")
    if "cbasis" in what:
        print("-- 2 call strike clears basis")
        for cb in ("plain", "adj", "plain-block", "adj-block"):
            run(bt, f"basis {cb}", CB=cb)
    if "package" in what:
        print("-- 3 package close (time value <= x of spot)")
        for x in (0.0005, 0.001, 0.002, 0.004):
            _, l = run(bt, f"package tv <= {x * 100:.2f}%", PKG=x)
            k = [a[2] for a in l if a[1] == "packaged"]
            print(f"    {len(k)} packages, sessions before expiry mean {np.mean(k) if k else 0:.1f}")
    if "hedge" in what:
        print("-- 4 put spread after assignment")
        S = bt.t["QQQ"].close
        r = {h: S.shift(-h) / S - 1 for h in (1, 3, 5)}
        ad = [l[0] for l in log if l[1] == "assigned"]
        print("  QQQ return after the assignment close vs all sessions (2020-03+): " + "; ".join(
            f"{h}d {r[h].reindex(ad).mean() * 100:+.2f}% (down {(r[h].reindex(ad) < 0).mean() * 100:.0f}%, worst {r[h].reindex(ad).min() * 100:+.1f}%) vs {r[h][bt.sessions[0]:].mean() * 100:+.2f}%"
            for h in (1, 3, 5)))
        for w in (0.03, 0.05):
            for H in (3, 5):
                for dte in (7, 14):
                    run(bt, f"hedge ATM/-{w * 100:.0f}% {dte}d hold {H}", HEDGE=(w, H, dte))
                    h = pd.DataFrame(HZLOG)
                    print(f"    {len(h)} hedges, net P&L ${h.pnl.sum():,.0f} (cost ${h.pnl[h.pnl < 0].sum():,.0f}), corr with QQQ shares P&L {h.pnl.corr(h.qqq):.2f}")
    if "wingsel" in what:
        print("-- 5 wing by protection")
        on = pd.Series(True, bt.t["QQQ"].close.index)
        for x in (0.02, 0.03, 0.05):
            run(bt, f"fixed wing -{x * 100:.0f}%", wing=(x, on))
        for cap in (0.1, 0.2, 0.3):
            for drop in (0.05, 0.10):
                for how in ("max", "per$"):
                    run(bt, f"wing cap {cap:.0%} prem, -{drop * 100:.0f}% {how}", wing=(0, on), WSEL=(cap, drop, how))
    if "xcs" in what:
        print("-- 7 cash-settled call spread instead of the covered call (delta matched, shares stay)")
        for u in (0.02, 0.04, 0.08):
            run(bt, f"XND-style call spread +{u * 100:.0f}%", XCS=u)
    if "cap" in what:
        print("-- 10 cap the next put strike after a rally")
        for x in (0.01, 0.02, 0.03, 0.04):
            _, l = run(bt, f"cap after QQQ +{x * 100:.0f}%", CAP=x)
            c = pd.DataFrame(CAPLOG)
            if len(c):
                S = bt.t["QQQ"].close
                se = S.reindex(pd.to_datetime(c.exp), method="ffill").values
                print(f"    {len(c)} capped puts, premium given up {c.dprem.mean() * 1e4:.1f} bp of strike each ({c.dprem.sum() / 6.8 * 100:.2f}%/yr), "
                      f"skipped {c.k1.isna().sum()}; ITM at expiry: capped {(se < c.k1).sum()} vs default {(se < c.k0).sum()}")
    return e0, log


def dcal_weeks(bt, D=0.25, tk="QQQ"):
    """One double calendar per 7d expiry cycle at short delta D: per side (debit, exit value) at mid and at natural."""
    t, sess = bt.t[tk], bt.sessions
    a = t.ind.adj; rv = a.pct_change().rolling(20).std(); quiet = rv < rv.rolling(252).median()
    out, i = [], 0
    while i < len(sess) - 1:
        d = sess[i]; s7, s30 = legs(t, bt, d, 7), legs(t, bt, d, 30, 7)
        if s7 is None or s30 is None:
            i += 1; continue
        k = np.searchsorted(sess, s7[0].expiration.iloc[0], side="right") - 1
        if k <= i or pd.Timestamp(s7[0].expiration.iloc[0]) > pd.Timestamp(sess[-1]) or sess[k] not in t.close.index:   # expiry past the data end
            i += 1; continue
        x = sess[k]; S1 = t.close[x]; r = dict(d=d, x=x, quiet=bool(quiet.get(d, False)))
        for side, j, sg in (("P", 0, -1), ("C", 1, 1)):
            sh7 = s7[j][(s7[j].bid > 0)]
            K = sh7.index[(sh7.delta.abs() - D).abs().argmin()]
            if K not in s30[j].index:
                break
            lo = s30[j].loc[K]; q = t.quote(x, side, K, lo.expiration)
            if q is None:
                break
            sv = sh7.loc[K]; intr = max(sg * (S1 - K), 0)
            r[side + "mid"] = (mid(lo) - mid(sv), (q[0] + q[1]) / 2 - intr)
            r[side + "nat"] = (lo.ask - sv.bid, q[0] - intr)
            r[side + "K"] = K
        else:
            out.append(r)
        i = k
    return pd.DataFrame(out).set_index("d")


def dcal_ret(df, phi=0.0, sides="PC"):
    """Return on debit, filled phi of the way from mid (0) to natural (1), fees in."""
    at = lambda s, j: (1 - phi) * df[s + "mid"].str[j] + phi * df[s + "nat"].str[j]
    deb = sum(at(s, 0) for s in sides); val = sum(at(s, 1) for s in sides)
    return (val - deb - FEE / 100 * 3 * len(sides)) / (deb + FEE / 100 * 2 * len(sides))


def overlay(e0, df, ret, f):
    pnl = f * e0.reindex(ret.index).values * ret.values
    return e0 + pd.Series(pnl, df.x[ret.index].values).groupby(level=0).sum().reindex(e0.index, fill_value=0).cumsum()


def dcal_robust(bt, e0):
    sh = lambda ov: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(WH.stats(ov))
    b = WH.stats(e0); print(f"\n== 6b double calendar robustness, wheel base {b['cagr'] * 100:.2f} / {b['sharpe']:.2f} / {b['max_dd'] * 100:.2f}")
    for D in (0.15, 0.20, 0.25, 0.30, 0.35):
        df = dcal_weeks(bt, D)
        for phi in (0.0, 0.1, 0.25, 0.5):
            r = dcal_ret(df, phi); q = r[df.quiet]
            print(f"  delta {D:.2f} fill {phi:.2f}: all {r.mean() * 100:+6.2f}% t {tstat(r):5.2f} | quiet {q.mean() * 100:+6.2f}% t {tstat(q):5.2f} | "
                  f"2% all {sh(overlay(e0, df, r, 0.02))} | 2% quiet {sh(overlay(e0, df, q, 0.02))}")
        if D == 0.25:
            r = dcal_ret(df)
            print(f"  delta 0.25 mid, n {len(r)}, worst week {r.min() * 100:.1f}%, p5 {r.quantile(.05) * 100:.1f}%, debit avg ${sum(df[s + 'mid'].str[0] for s in 'PC').mean():.2f}")
            for f in (0.01, 0.02, 0.03, 0.05, 0.10):
                print(f"    size {f:.0%}/week: all {sh(overlay(e0, df, r, f))} | quiet {sh(overlay(e0, df, r[df.quiet], f))}")
            for y, g in r.groupby(r.index.year):
                gq = g[df.quiet[g.index]]
                print(f"    {y}: all n {len(g):2d} {g.mean() * 100:+6.2f}% hit {(g > 0).mean() * 100:3.0f}% | quiet n {len(gq):2d} {gq.mean() * 100:+6.2f}%")


def dcal_page(bt, e0, D=0.15, f=0.01):
    """Chart JSON for the QQQ wheel page's double calendar tab (render: chart_html.py, pack: tabs_html.py)."""
    df = dcal_weeks(bt, D); r = dcal_ret(df); ov, ov2 = overlay(e0, df, r, f), overlay(e0, df, r, 2 * f)
    q = bt.t["QQQ"].close.reindex(e0.index)
    st = WH.stats   # its halves start from the prior year-end close (a bare e["2023":] slice lost the 2022 close base)
    pnl = (f * e0.reindex(r.index).values * r.values)
    tr = [[str(d.date()), "calendar", float(x.PK), float(sum(x[s + "mid"][0] for s in "PC")), str(x.x.date()), float(ov[x.x]),
           f"Sold 7d put {x.PK:g} + call {x.CK:g}, bought the same strikes ~30d; debit {sum(x[s + 'mid'][0] for s in 'PC'):.2f}/share at mid, "
           f"{'quiet' if x.quiet else 'noisy'} week. Closed {x.x.date()}: {rr * 100:+.1f}% of debit, ${p:+,.0f} at {f:.0%} of equity."]
          for (d, x), rr, p in zip(df.iterrows(), r.values, pnl)]
    yr = "".join(f"<tr><td>{y}</td><td>{len(g)}</td><td>{g.mean() * 100:+.1f}%</td><td>{(g > 0).mean() * 100:.0f}%</td></tr>" for y, g in r.groupby(r.index.year))
    desc = f"""<p><b>Idea.</b> A separate weekly sleeve next to the live QQQ wheel (no wheel rule changes): a double calendar.
The 7-day options lose value faster than the 30-day ones; it profits when QQQ stays inside the short strikes and loses on a big move either way.</p>
<p><b>Rule.</b> Each 7-day expiry cycle, at the close: sell a ~{D:.2f}-delta 7-day put and a ~{D:.2f}-delta 7-day call; buy the same strikes ~30 days out
(two 2-leg calendars, limit at mid). Close everything at the 7-day expiry close (shorts settle at intrinsic, longs sold at mid).
The debit is the most a week can lose.</p>
<p><b>Sizing.</b> Debit = {f:.0%} of account equity per week (all weeks). $100k: ~$1,000 debit, ~1 double calendar (avg debit ~$9.80/share at 0.25 delta).
Step to 2% only after ~10-12 live weeks confirm fills within ~25% of the half-spread.</p>
<p><b>Fills matter.</b> The edge is about the size of the bid/ask spread. Live QQQ combos fill at mid (user). 0.15 delta, % of debit per week:
mid +4.62 (t 3.12), 10% of half-spread worse +4.13 (t 2.83), 25% +3.43 (t 2.38), 50% +2.33 (t 1.64), natural (ask/bid) loses. Fees $0.65/leg in.</p>
<p><b>Delta.</b> Lower is better, smoothly: 0.15 +4.62% t 3.12, 0.20 +3.89% t 2.81, 0.25 +3.38% t 2.31, 0.30-0.35 weak.
0.15 was picked after seeing these: mild selection, no walk-forward yet.</p>
<p><b>Overlay (CAGR / Sharpe / DD).</b> Wheel 32.63 / 1.83 / -10.78. 0.15 delta 2%/week 34.98 / 2.00 / -11.59.
0.25 delta size 1/2/3/5%: Sharpe 1.91/1.96/2.00/2.02, DD -11.8/-12.7/-13.6/-15.4. Quiet weeks only (20d realized vol below its 1-year median)
keep DD at or below the wheel: 5% 35.52 / 2.01 / -9.68.</p>
<p><b>Risk.</b> Worst week -75% of debit, 1 week in 20 -39% or worse. Flat years 2021 and 2023. Overlay P&amp;L not compounded on itself; margin with the wheel not modelled.</p>
<p><b>By year ({D:.2f} delta, mid, % of debit per week).</b></p><table><tr><th>year</th><th>weeks</th><th>mean</th><th>hit</th></tr>{yr}</table>
<p>Source: <code>engine/experiments/wheel_ideas_batch6.py dcalpage</code>, RESEARCH_LOG batch 6 (2026-12-16). Status: candidate, not in live.</p>"""
    _tmp = str("engine/reports/qqq_wheel_dcal_chart.json") + ".tmp"
    json.dump(dict(desc=desc, title=f"QQQ wheel + double calendar sleeve ({D:.2f}-delta 7d short / ~30d long, {f:.0%} of equity per week, mid fills, 2020-03 to now)",
                   note=f"One double calendar per 7-day cycle, {len(df)} weeks. Marker = calendar opened at its put strike.",
                   stats={f"wheel + calendar {f:.0%}": st(ov), "wheel": st(e0), f"wheel + calendar {2 * f:.0%}": st(ov2)},
                   dates=[str(d.date()) for d in e0.index],
                   equity={f"wheel + calendar {f:.0%}": list(ov.values), "wheel": list(e0.values), f"wheel + calendar {2 * f:.0%}": list(ov2.values)},
                   names={"QQQ": dict(px=list(q.values), trades=tr, shade=[0] * len(q), panels=[])}),
              open(_tmp, "w"), default=float)
    os.replace(_tmp, "engine/reports/qqq_wheel_dcal_chart.json")


def dcal_test(bt, e0):
    df = dcal_weeks(bt)
    print(f"\n== 6 double calendar: {len(df)} weeks (7d 0.25-delta short, ~30d long same strike, closed at the 7d expiry), fees $0.65 x 3 legs/side")
    for how in ("mid", "nat"):
        for name, sides in (("put cal", "P"), ("call cal", "C"), ("double", "PC")):
            deb = sum(df[s + how].str[0] for s in sides); val = sum(df[s + how].str[1] for s in sides)
            fee = FEE / 100 * 3 * len(sides)
            ret = (val - deb - fee) / (deb + FEE / 100 * 2 * len(sides))
            for sub, m in (("all", slice(None)), ("quiet", df.quiet), ("noisy", ~df.quiet)):
                rr = ret[m]
                print(f"  {how} {name:8s} {sub:5s} n {len(rr):3d} mean {rr.mean() * 100:+6.2f}% t {tstat(rr):5.2f} hit {(rr > 0).mean() * 100:3.0f}% "
                      f"2020-22 {rr[:'2022'].mean() * 100:+6.2f}% 2023+ {rr['2023':].mean() * 100:+6.2f}% 2022 {rr['2022'].mean() * 100:+6.2f}%")
            if how == "mid" and name == "double":
                for f in (0.01, 0.02):
                    for sub, m in (("all", slice(None)), ("quiet", df.quiet)):
                        pnl = (f * e0.reindex(ret[m].index).values * ret[m].values)
                        ov = e0 + pd.Series(pnl, df.x[m].values).groupby(level=0).sum().reindex(e0.index, fill_value=0).cumsum()
                        s = WH.stats(ov)
                        print(f"    overlay {f:.0%} of equity/week, {sub}: {s['cagr'] * 100:.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:.2f}")


def earn_test(bt, log):
    names = ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
    q = bt.t["QQQ"]; sess = pd.DatetimeIndex(bt.sessions)
    held, sh = pd.Series(False, sess), False
    for l in log:
        if l[1] in ("assigned", "called away", "packaged"):
            held[l[0]:] = l[1] == "assigned"
    out = []
    for nm in names:
        st = bt.t[nm]; e = data.earnings(nm)
        e = e[pd.to_datetime(e.report_date) >= sess[0]]
        for rd, when in zip(pd.to_datetime(e.report_date), e["when"]):
            j = sess.searchsorted(rd) + (0 if isinstance(when, str) and "b" in when.lower() else 1)
            if j < 1 or j >= len(sess):
                continue
            d0, d1 = sess[j - 1], sess[j]
            r = dict(nm=nm, d0=d0, held=bool(held.get(d0, False)), qret=q.close[d1] / q.close[d0] - 1)
            for key, T, w in (("stk", st, 0.05), ("qqq", q, 0.03)):
                p = T.surface(d0, "P", bt.rate[d0])
                if p is None:
                    break
                p = p[p.expiration > d1 + pd.Timedelta(days=0)]
                if p.empty:
                    break
                p = p[p.expiration == p.expiration.min()].set_index("strike")
                S0 = T.close[d0]; k1, k2 = near(p, S0), near(p, S0 * (1 - w))
                q1, q2 = T.quote(d1, "P", k1.name, k1.expiration), T.quote(d1, "P", k2.name, k2.expiration)
                if k2.name >= k1.name or q1 is None or q2 is None:
                    break
                fee = 4 * FEE / 100
                for how, deb, val in (("mid", mid(k1) - mid(k2), (q1[0] + q1[1]) / 2 - (q2[0] + q2[1]) / 2),
                                      ("nat", k1.ask - k2.bid, q1[0] - q2[1])):
                    r[f"{key}_{how}"] = (val - deb - fee) / (deb + fee / 2) if deb > 0 else np.nan
            else:
                out.append(r)
    df = pd.DataFrame(out).dropna()
    print(f"\n== 8 earnings hedge: {len(df)} mega-cap reports 2020-03+, entry close before the reaction, exit reaction close; "
          f"P&L per $1 of debit (fees in); same debit on both = compare these per $")
    for sub, g in (("all", df), ("wheel holds shares", df[df.held])):
        for how in ("mid", "nat"):
            dn, big = g[g.qret < 0], g[g.qret < -0.01]
            print(f"  {sub:18s} {how}: n {len(g)} QQQ down {len(dn)} / < -1% {len(big)}")
            for key, lab in (("stk", "stock ATM/-5%"), ("qqq", "QQQ ATM/-3%")):
                x = g[f"{key}_{how}"]
                beta = -np.polyfit(g.qret, x, 1)[0]
                print(f"    {lab:14s} mean {x.mean():+.2f} t {tstat(x):5.2f} | QQQ down: {dn[f'{key}_{how}'].mean():+.2f}, < -1%: {big[f'{key}_{how}'].mean():+.2f} | "
                      f"corr with QQQ move {x.corr(g.qret):+.2f}, $ per $ debit per -1% QQQ {beta / 100:.2f}")


def zebra_test(bt, log):
    t, sess = bt.t["QQQ"], pd.DatetimeIndex(bt.sessions)
    ends = [l[0] for l in log if l[1] in ("called away", "packaged")]

    def one(d0, d1max):
        L = legs(t, bt, d0, 60, 10)
        if L is None:
            return None
        c = L[1][L[1].bid > 0]; S0 = t.close[d0]
        itm, atm, deep = c.iloc[(c.delta - 0.70).abs().argmin()], near(c, S0), c.iloc[(c.delta - 0.90).abs().argmin()]
        k = sess.searchsorted(itm.expiration, "right") - 1
        d1 = min(d1max, sess[max(k - 5, sess.get_loc(d0) + 1)])
        S1, days = t.close[d1], (d1 - d0).days
        r = dict(d0=d0, d1=d1, sh=(S1 - S0) / S0)
        for name, lg in (("zebra", ((itm, 2), (atm, -1))), ("deep", ((deep, 1),))):
            dl = sum(n * x.delta for x, n in lg)
            for how in ("mid", "nat"):
                v0 = v1 = 0
                for x, n in lg:
                    q = t.quote(d1, "C", x.name, x.expiration)
                    if q is None:
                        return None
                    v0 += n * (mid(x) if how == "mid" else x.ask if n > 0 else x.bid)
                    v1 += n * ((q[0] + q[1]) / 2 if how == "mid" else q[0] if n > 0 else q[1])
                fee = sum(abs(n) for _, n in lg) * 2 * FEE / 100
                cash = (S0 - v0 / dl) * bt.rate[d0] * days / 365             # interest on the cash the options free up
                r[f"{name}_{how}"] = ((v1 - v0 - fee) / dl + cash) / S0
            r[f"{name}_tv"] = (sum(n * (mid(x) - max(S0 - x.name, 0)) for x, n in lg) / dl) / S0
        return r

    out = []
    for l in log:
        if l[1] == "assigned":
            nxt = [e for e in ends if e > l[0]]
            r = one(l[0], nxt[0] if nxt else sess[-1])
            if r:
                out.append(r)
    allr = [r for d in sess[:-25:5] if (r := one(d, sess[min(sess.get_loc(d) + 20, len(sess) - 1)]))]
    print(f"\n== 9 ZEBRA (2 x 0.70-delta long, 1 ATM short, ~60d) vs 0.90-delta call vs shares, per $ of QQQ at matched start delta; "
          f"interest on freed cash added, fees in")
    for lab, df, st in (("assignment to cycle end", pd.DataFrame(out), 1), ("every 5th session, 20-session hold", pd.DataFrame(allr), 4)):   # 20-session holds every 5th session overlap 4x: t on every 4th
        print(f"  {lab}: n {len(df)}, mean days {(df.d1 - df.d0).dt.days.mean():.0f}, time value paid: zebra {df.zebra_tv.mean() * 100:.2f}% deep {df.deep_tv.mean() * 100:.2f}% of spot")
        for c in ("sh", "zebra_mid", "zebra_nat", "deep_mid", "deep_nat"):
            x = df[c]; dn = df.sh < 0
            print(f"    {c:10s} mean {x.mean() * 100:+.2f}% sd {x.std() * 100:.2f}% | QQQ down {x[dn].mean() * 100:+.2f}% up {x[~dn].mean() * 100:+.2f}% | minus shares {(x - df.sh).mean() * 100:+.2f}% (t {tstat((x - df.sh).iloc[::st]):.2f})")


BLK = PICK = None


def main():
    global BLK, PICK
    what = sys.argv[1:] or ["eff", "cbasis", "package", "hedge", "wingsel", "xcs", "cap", "dcal", "earn", "zebra"]
    uni = ("SPY", "QQQ") + (("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL") if "earn" in what else ())
    bt = Backtest(dataclasses.replace(Config(), universe=uni), "2020-03-02")
    PICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    WH.__dict__.update(choose6=choose,   # wheel() has its own choose= parameter, which shadows a global "choose"
                        wsel=wsel, xcs=xcs, hedge=hedge, hval=hval, hexit=hexit, **FLAGS)
    e0, log = wheel_runs(bt, what)
    if "dcal" in what:
        dcal_test(bt, e0)
    if "dcal2" in what:
        dcal_robust(bt, e0)
    if "dcalpage" in what:
        dcal_page(bt, e0)
    if "earn" in what:
        earn_test(bt, log)
    if "zebra" in what:
        zebra_test(bt, log)


if __name__ == "__main__":
    main()
