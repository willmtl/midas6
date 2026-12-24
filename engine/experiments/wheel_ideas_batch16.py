"""Sixth list, ten add-ons around the final QQQ wheel (7d 0.20-delta puts, 0.50-delta calls on down+intra, +roll,
exp_same, mega-cap earnings skip, tight-spread tie rule, mid fills), 2020-03 to 2026-12. Option legs at mid unless
said, $0.65/contract/side. Items 1-2 re-run the wheel; the rest are measured per trade off the base log or weekly.
  1 divroll  +roll flag with QQQ cash distributions since the sale added back to spot (ex-div drops no longer roll).
  2 ccancel  call signalled on day d not sold at d+1 if QQQ trades above d's high on d+1 (order cancelled).
  3 hyg      HYG ~30d 0.25-delta put IV minus ATM put IV (z vs 252d) vs P&L of new 7d 0.20-delta QQQ puts,
             controlling for HYG 20d return and VIX.
  4 uncap    covered call reaching 0.75 delta: hold vs buy back the call and keep round(100 x (1 - delta)) shares.
  5 limit    covered call vs a resting sell limit at the call strike through the call's expiry (first touch).
  6 collar   protective ~5% OTM put while shares are held: one 35-45d put held across weekly calls vs fresh 7d each week.
  7 sqqq     cash weeks: QQQ 0.20d / -5% bull put spread vs SQQQ 0.20d / +15% bear call spread, per $ of the loss at a
             QQQ -10% stress (SQQQ +30%), 7d to expiry on actual marks.
  8 exer     ITM QQQ puts: exercise (shares delivered at the strike) vs sell put at bid + shares at the close.
  9 cspread  ATM call spread on rebound / breakout signals: upper strike at the median / 75th pct past 5-session
             follow-through (expanding, 1999+) vs fixed +2%, per $ debit.
  10 persist sale order repriced to every better mid vs only after two consecutive 1-min snapshots (45 cached fill days).
"""
import dataclasses
import glob
import sys

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest, Ticker
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FEE = 0.0065  # $0.65/contract per leg per side, per share
mid = lambda r: (r.bid + r.ask) / 2


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else np.nan


def chain(T, bt, d, right, dte, tol=3, after=None, before=None):
    """One right's surface (by strike) at the expiry nearest dte, optionally only expiries after / on-or-before a day."""
    g = T.surface(d, right, bt.rate[d])
    if g is None or g.empty:
        return None
    if after is not None:
        g = g[g.expiration > after]
    if before is not None:
        g = g[g.expiration <= before]
    if g.empty:
        return None
    u = g.dte.unique(); e = u[np.argmin(np.abs(u - dte))]
    return None if abs(e - dte) > tol else g[g.dte == e].set_index("strike")


def near(g, k):
    return g.iloc[np.abs(g.index - k).argmin()]


def bydelta(g, x):
    return g.iloc[(g.delta.abs() - x).abs().argmin()]


def val(T, sess, d, right, k, exp, how="mid"):
    """Leg value per share on day d: quote (mid / bid / ask) before expiry, intrinsic at the last close <= expiry."""
    if d >= exp:
        S = T.close[sess[sess.searchsorted(exp, "right") - 1]]
        return max(k - S, 0) if right == "P" else max(S - k, 0)
    q = T.quote(d, right, k, exp)
    return None if q is None else {"mid": (q[0] + q[1]) / 2, "bid": q[0], "ask": q[1]}[how]


def book(T, sess, d, lg, how="mid"):
    """Signed value of legs [(qty, right, strike, exp)]; natural = long at bid, short at ask."""
    v = 0.0
    for n, r, k, x in lg:
        w = val(T, sess, d, r, k, x, how if how == "mid" else ("bid" if n > 0 else "ask"))
        if w is None:
            return None
        v += n * w
    return v


def line(lab, x, extra=""):
    x = pd.Series(x).dropna()
    print(f"  {lab:46s} n {len(x):4d} mean {x.mean() * 100:+7.2f}% t {tstat(x):5.2f} hit {(x > 0).mean() * 100:3.0f}% {extra}", flush=True)


def years(lab, s):
    s = s.dropna()
    print(f"    {lab} by year: " + " ".join(f"{y} {g.mean() * 100:+.2f}%({len(g)})" for y, g in s.groupby(s.index.year)))


def held_days(sess, log):
    held = pd.Series(False, sess)
    for l in log:
        if l[1] in ("assigned", "called away"):
            held[l[0]:] = l[1] == "assigned"
    return held


def weekly(bt, sess, fn, days=None, tk="QQQ"):
    q = bt.t[tk]; out = []
    for d in sess[sess.day_of_week == 4]:
        if days is not None and not days.get(d, False):
            continue
        r = fn(q, d)
        if r:
            out.append(dict(d=d, **r))
    return pd.DataFrame(out).set_index("d")


def show(lab, e, base=None):
    s = WH.stats(e)
    edge = f" | CAGR edge {(s['cagr'] - base['cagr']) * 100:+.2f}" if base else ""
    print(f"  {lab:46s} {s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}  halves "
          + " ".join(f"{s[k] * 100:.1f}" for k in s if k.startswith("cagr ")) + edge, flush=True)
    return s


def calls_sold(log):
    return [l for l in log if l[1] == "sold C"]


def divroll_test(bt, sess, run, base, log):
    """1: +roll with distributions since the sale added back to the close."""
    dv = bt.t["QQQ"].divs
    addback = lambda d, s: sum(c for x, c in dv.items() if s["day"] < x <= d)
    e, lg = run(roll_if=lambda d, s, S: S + addback(d, s) < s["spot"])
    print("\n== 1 +roll with QQQ distributions added back to spot")
    show("adjusted roll signal", e, base)
    r0, r1 = {l[0] for l in log if l[1] == "rolled"}, {l[0] for l in lg if l[1] == "rolled"}
    gone, new = sorted(r0 - r1), sorted(r1 - r0)
    near_ex = [d for d in gone if any(0 <= (d - x).days <= 7 for x in dv)]
    print(f"  rolls base {len(r0)}, adjusted {len(r1)}; dropped {len(gone)} ({len(near_ex)} within 7d after an ex-date), new {len(new)} (path changes)")
    q = bt.t["QQQ"]
    for d in gone:
        x = max((x for x in dv if x <= d), default=None)
        print(f"    dropped {d.date()} last ex {x.date() if x else '-'} div {dv.get(x, 0):.3f} close {q.close[d]:.2f}")


def ccancel_test(bt, sess, run, base, log, calls):
    """2: cancel the next-day call sale when QQQ breaks the signal day's high."""
    q = bt.t["QQQ"]; hi = q.bars.high
    brk = (hi.shift(-1) > hi).reindex(sess).fillna(False)
    e, lg = run(ccancel=brk)
    print("\n== 2 cancel unfilled covered call when QQQ breaks the signal day's high on the fill day")
    show("cancel on break", e, base)
    held = held_days(sess, log); out = []
    for i, d in enumerate(sess[:-1]):
        if not (calls.get(d, False) and held[d] and brk[d]):
            continue
        f = sess[i + 1]; g = chain(q, bt, f, "C", 7)
        if g is None:
            continue
        r = bydelta(g, 0.5); x = r.expiration
        if x > sess[-1]:   # expiry past the data: not settled
            continue
        end = val(q, sess, x, "C", r.name, x)
        out.append(dict(d=d, prem=mid(r) / q.close[f], up=end / q.close[f]))
    df = pd.DataFrame(out).set_index("d")
    print(f"  signal days held + break: {len(df)}; would-be 0.50d call: premium forgone {df.prem.mean() * 100:.2f}% vs upside kept "
          f"(call value at expiry) {df.up.mean() * 100:.2f}% of QQQ")
    line("kept upside minus forgone premium (per $)", df.up - df.prem)
    years("kept - forgone", df.up - df.prem)


def mini_ticker(bt, tk):
    """Ticker with bars and chain only (ETFs: no earnings feed), enough for surface() / quote()."""
    T = object.__new__(Ticker)
    T.tk, T.bars = tk, data.bars(tk); T.close = T.bars["close"]
    T.divs, T.splits, T._surf, T.bt = {}, {pd.Timestamp(d): b / a for d, a, b in data.splits(tk)[["execution_date", "split_from", "split_to"]].values}, {}, bt
    ch = pd.concat([data.chain_eod(tk, y) for y in range(2020, 2027)], ignore_index=True)
    ch = ch[(ch.bid >= 0) & (ch.ask > 0) & (ch.ask >= ch.bid)]
    T.chain = {d: g.reset_index(drop=True) for d, g in ch.groupby("date")}
    return T


def ols(y, X, names):
    X = np.column_stack([np.ones(len(y))] + X); b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b; s2 = e @ e / (len(y) - X.shape[1]); se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    print("    OLS: " + "  ".join(f"{n} {v:+.4f} (t {v / s:.2f})" for n, v, s in zip(["const"] + names, b, se)))


def hyg_test(bt, sess):
    """3: HYG put skew vs outcomes of new QQQ puts, net of HYG price move and VIX."""
    h = mini_ticker(bt, "HYG"); sk = {}
    for d in sess:
        if d not in h.chain:
            continue
        g = chain(h, bt, d, "P", 30, tol=12)
        if g is None or len(g) < 4:
            continue
        sk[d] = bydelta(g, 0.25).iv - bydelta(g, 0.50).iv
    sk = pd.Series(sk); z = (sk - sk.rolling(252, min_periods=120).mean()) / sk.rolling(252, min_periods=120).std()
    vix = data.fred("VIXCLS").reindex(sess).ffill(); hr = h.close.pct_change(20).reindex(sess)
    def fn(q, d):
        g = chain(q, bt, d, "P", 7)
        if g is None or pd.isna(z.get(d)):
            return None
        r = bydelta(g, 0.20); x = r.expiration
        if x > sess[-1]:   # expiry past the data: not settled
            return None
        return dict(pnl=(mid(r) - val(q, sess, x, "P", r.name, x) - FEE) / r.name, z=z[d], vix=vix[d], hr=hr[d])
    df = weekly(bt, sess, fn).dropna()
    print(f"\n== 3 HYG 30d 0.25d-put minus ATM-put IV (z vs 252d) vs 7d 0.20d QQQ put P&L per $ strike ({len(df)} Fridays, skew days {len(sk)})")
    for lab, m in (("z > 1.5", df.z > 1.5), ("z > 1", df.z > 1), ("z <= 1", df.z <= 1), ("z < -1", df.z < -1)):
        line(f"put P&L, skew {lab}", df.pnl[m], f"| loss weeks {(df.pnl[m] < 0).mean() * 100:.0f}%")
    ols(df.pnl.values, [df.z.values, df.hr.values, df.vix.values / 100], ["skew_z", "hyg_ret20", "vix"])
    print(f"    corr(skew_z, vix) {df.z.corr(df.vix):+.2f}, corr(skew_z, hyg_ret20) {df.z.corr(df.hr):+.2f}")
    return z


def uncap_test(bt, sess, log):
    """4: deep covered call (>= 0.75 delta): hold vs buy back and keep 100 x (1 - delta) shares, to the call's expiry."""
    q = bt.t["QQQ"]; out = []
    for f, _, K, _, x in calls_sold(log):
        if x > sess[-1]:   # expiry past the data: not settled
            continue
        for d in sess[(sess > f) & (sess < x)]:
            g = q.surface(d, "C", bt.rate[d])
            r = g[(g.strike == K) & (g.expiration == x)] if g is not None else []
            if not len(r) or r.delta.iloc[0] < 0.75:
                continue
            r = r.iloc[0]; S, Sx = q.close[d], val(q, sess, x, "C", 0, x)   # strike 0 call = the expiry close
            dv = sum(c for xd, c in q.divs.items() if d < xd <= x)       # distributions owed on shares held to expiry
            dl = round(r.delta, 2)
            hold = (Sx + dv - S) - (max(Sx - K, 0) - mid(r))            # 1 share + short call, marked at mid on d
            unc = (1 - dl) * (Sx + dv - S) - (r.ask - mid(r)) - FEE - dl * 0.005 + dl * S * bt.rate[d] * (x - d).days / 365
            out.append(dict(d=d, diff=(unc - hold) / S, qret=Sx / S - 1, dl=dl, n=(x - d).days)); break
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 4 covered call reaching 0.75 delta: buy back + keep (1 - delta) shares vs hold, per $ position to expiry "
          f"({len(df)} of {len(calls_sold(log))} calls; mean delta {df.dl.mean():.2f}, {df.n.mean():.1f} days left)")
    line("uncapped minus hold", df["diff"])
    line("  QQQ up to expiry", df["diff"][df.qret > 0]); line("  QQQ down to expiry", df["diff"][df.qret <= 0])
    years("uncap - hold", df["diff"])


def limit_test(bt, sess, log):
    """5: covered call vs resting sell limit at the strike, both to the call's expiry."""
    q = bt.t["QQQ"]; b = q.bars; out = []
    for f, _, K, _, x in calls_sold(log):
        v = val(q, sess, f, "C", K, x)
        if v is None or x > sess[-1]:   # expiry past the data: not settled
            continue
        S, xs = q.close[f], sess[sess.searchsorted(x, "right") - 1]
        cc = min(q.close[xs], K) + v - FEE
        hit = b.loc[(b.index > f) & (b.index <= xs)]
        t = hit[hit.high >= K]
        lim = max(t.open.iloc[0], K) if len(t) else q.close[xs]
        out.append(dict(d=f, diff=(cc - lim) / S, prem=v / S, touch=len(t) > 0, called=q.close[xs] > K))
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 5 covered call vs resting sell limit at the strike to expiry, per $ ({len(df)} calls; limit touched {df.touch.mean() * 100:.0f}%, "
          f"called away {df.called.mean() * 100:.0f}%, premium {df.prem.mean() * 100:.2f}%)")
    line("covered call minus limit", df["diff"])
    line("  limit touched", df["diff"][df.touch]); line("  limit not touched", df["diff"][~df.touch])
    line("  touched but not called away (round trip)", df["diff"][df.touch & ~df.called])
    years("cc - limit", df["diff"])


def episodes(sess, log):
    out, a = [], None
    for l in log:
        if l[1] == "assigned":
            a = l[0]
        elif l[1] == "called away" and a is not None:
            out.append((a, l[0])); a = None
    return out


def collar_test(bt, sess, log):
    """6: protection while held: one 35-45d ~5% OTM put rolled at its expiry vs fresh 7d put each week, both sold at exit."""
    q = bt.t["QQQ"]; out = []
    credit = {l[0]: l[3] for l in calls_sold(log)}
    for a, c in episodes(sess, log):
        res = {}
        for key, dte, tol in (("long", 40, 7), ("week", 7, 3)):
            d, pnl, ok = a, 0.0, True
            while d < c:
                g = chain(q, bt, d, "P", dte, tol, after=d)
                if g is None:
                    ok = False; break
                r = near(g, q.close[d] * 0.95); x = r.expiration
                xs = sess[sess.searchsorted(x, "right") - 1]
                end = min(xs, c); v = val(q, sess, end, "P", r.name, x, "bid" if end < x else "mid")
                if v is None:
                    v = max(r.name - q.close[end], 0)                    # missing leg: intrinsic (never skip, chain bias)
                pnl += v - mid(r) - FEE * (2 if end < x else 1)
                d = end if end > d else sess[sess.searchsorted(d) + 1]
            if not ok:
                break
            res[key] = pnl / q.close[a]
        if len(res) == 2:
            cr = sum(v for k, v in credit.items() if a <= k <= c) / q.close[a]
            out.append(dict(a=a, days=sess.searchsorted(c) - sess.searchsorted(a), cr=cr,
                            qret=q.close[c] / q.close[a] - 1, **res))
    df = pd.DataFrame(out).set_index("a")
    print(f"\n== 6 protective ~5% OTM put over held episodes ({len(df)} episodes, {df.days.mean():.0f} sessions each; "
          f"call credit {df.cr.mean() * 100:.2f}% of QQQ per episode)")
    line("35-45d put held across weekly calls", df["long"], f"| as share of call credit {df['long'].sum() / df.cr.sum() * 100:+.0f}%")
    line("fresh 7d put each week", df["week"], f"| as share of call credit {df['week'].sum() / df.cr.sum() * 100:+.0f}%")
    line("long minus weekly", df["long"] - df["week"], f"| worst episode QQQ {df.qret.min() * 100:+.1f}%: long {df['long'][df.qret.idxmin()] * 100:+.2f}% week {df['week'][df.qret.idxmin()] * 100:+.2f}%")
    years("long - week", df["long"] - df["week"])


def sqqq_test(bt, sess, log):
    """7: cash weeks, QQQ bull put spread vs SQQQ bear call spread per $ of loss at QQQ -10%."""
    s = mini_ticker(bt, "SQQQ"); flat = ~held_days(sess, log); qq = bt.t["QQQ"]
    def leg(T, d, right, dl, wf):
        g = chain(T, bt, d, right, 7)
        if g is None:
            return None
        a = bydelta(g, dl); w = near(g, a.name * wf)
        return (a, w) if (w.name < a.name if right == "P" else w.name > a.name) and a.bid > 0 else None
    out = []
    for d in sess[sess.day_of_week == 4]:
        if not flat.get(d, False) or d not in s.chain:
            continue
        p, c = leg(qq, d, "P", 0.20, 0.95), leg(s, d, "C", 0.20, 1.15)
        if p is None or c is None or p[0].expiration != c[0].expiration:
            continue
        x = p[0].expiration
        if x > sess[-1] or any(d < k <= x for k in s.splits):
            continue
        o = {}
        for key, T, (a, w), r, shock in (("qqq", qq, p, "P", 0.90), ("sqqq", s, c, "C", 1.30)):
            lg = [(-1, r, a.name, x), (1, r, w.name, x)]
            cr, end = -book(T, sess, d, lg), book(T, sess, x, lg)
            S1 = T.close[d] * shock; width = abs(a.name - w.name)
            stress = min(max(a.name - S1 if r == "P" else S1 - a.name, 0), width) - cr + 4 * FEE
            if stress <= 0:
                break
            o[key] = (cr + end - 4 * FEE) / stress; o[key + "_cr"] = cr / width
        if len(o) == 4:
            out.append(dict(d=d, **o))
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 7 cash weeks: QQQ 0.20d/-5% bull put spread vs SQQQ 0.20d/+15% bear call spread, per $ loss at QQQ -10% ({len(df)} weeks, SQQQ chains from 2020)")
    for k, lab in (("qqq", "QQQ bull put spread"), ("sqqq", "SQQQ bear call spread")):
        r = df[k]; print(f"  {lab:46s} mean {r.mean() * 100:+.2f}% t {tstat(r):.2f} hit {(r > 0).mean() * 100:.0f}% worst {r.min() * 100:+.1f}% "
                         f"| credit/width {df[k + '_cr'].mean() * 100:.1f}% | weekly Sharpe x sqrt52 {r.mean() / r.std() * 52 ** .5:.2f}")
    line("SQQQ minus QQQ", df.sqqq - df.qqq, f"| corr {df.qqq.corr(df.sqqq):.2f}")
    years("sqqq - qqq", df.sqqq - df.qqq)


def exer_test(bt, sess):
    """8: ITM puts: exercise (sell shares at the strike) vs sell the put at bid + shares at the close."""
    q = bt.t["QQQ"]; out = []
    for d in sess[sess.day_of_week == 4]:
        g = q.surface(d, "P", bt.rate[d])
        if g is None:
            continue
        S = q.close[d]; g = g[(g.strike / S >= 1.01) & (g.strike / S <= 1.20) & (g.dte >= 1) & (g.dte <= 45)]
        for r in g.itertuples():
            out.append(dict(d=d, m=r.strike / S, dte=r.dte, gain=(r.strike - S - r.bid + FEE + 0.005) / S))   # exercise fee 0 (IBKR)
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 8 ITM QQQ puts 1-20% ITM, 1-45d (Fridays, {len(df)} quotes): exercise vs sell put at bid + shares at close")
    print(f"  exercise better (bid below intrinsic after fees) in {(df.gain > 0).mean() * 100:.1f}% of quotes; mean gain when better "
          f"{df.gain[df.gain > 0].mean() * 1e4:.1f} bp, loss when worse {df.gain[df.gain <= 0].mean() * 1e4:.1f} bp")
    for (lo, hi) in ((1.01, 1.03), (1.03, 1.06), (1.06, 1.10), (1.10, 1.21)):
        for dl, dh in ((1, 7), (8, 21), (22, 45)):
            m = (df.m >= lo) & (df.m < hi) & (df.dte >= dl) & (df.dte <= dh)
            if m.sum():
                print(f"    ITM {lo - 1:.0%}-{hi - 1:.0%} dte {dl:2d}-{dh:2d}: n {m.sum():5d} exercise better {(df.gain[m] > 0).mean() * 100:5.1f}% "
                      f"mean gain {df.gain[m].mean() * 1e4:+6.1f} bp")


def cspread_test(bt, sess):
    """9: call spread on rebound / breakout days, upper strike from past follow-through vs fixed +2%."""
    q = bt.t["QQQ"]; a = data.bars("QQQ", "1999-01-01")["adj_close"]
    sig = {"rebound": (a.pct_change(5).shift(1) <= -0.03) & (a > a.shift(1)), "breakout": a > a.shift(1).rolling(20).max()}
    fwd = a.shift(-5) / a - 1
    for name, s in sig.items():
        ev = fwd[s].dropna(); out = []; nxt = sess[0]
        for d in sess[s.reindex(sess).fillna(False).values]:
            if d < nxt:   # one spread open at a time: back-to-back signal days would overlap and inflate the t-stats
                continue
            past = ev[ev.index < sess[max(sess.searchsorted(d) - 5, 0)]] if d in sess else ev
            past = ev[ev.index <= a.index[a.index.searchsorted(d) - 6]]
            g = chain(q, bt, d, "C", 7)
            if g is None or len(past) < 30:
                continue
            S = q.close[d]; lo = near(g, S); x = lo.expiration; row = dict(d=d)
            if x > sess[-1]:   # expiry past the data: not settled
                continue
            for key, up in (("med", past.median()), ("p75", past.quantile(0.75)), ("fix", 0.02)):
                hi = near(g, S * (1 + max(up, 0)))
                if hi.name <= lo.name:
                    hi = g[g.index > lo.name].iloc[0] if (g.index > lo.name).any() else None
                if hi is None:
                    break
                lg = [(1, "C", lo.name, x), (-1, "C", hi.name, x)]
                deb, end = book(q, sess, d, lg), book(q, sess, x, lg)
                if not deb or deb <= 0 or end is None:
                    break
                row[key], row[key + "_w"] = (end - deb - 4 * FEE) / (deb + 2 * FEE), hi.name / S - 1
            else:
                out.append(row); nxt = x
        df = pd.DataFrame(out).set_index("d")
        print(f"\n== 9 {name} ATM call spread, 7d, per $ debit ({len(df)} signals; upper strike med {df.med_w.mean() * 100:+.1f}% "
              f"p75 {df.p75_w.mean() * 100:+.1f}% fixed {df.fix_w.mean() * 100:+.1f}%)")
        for k, lab in (("med", "upper at past median"), ("p75", "upper at past 75th pct"), ("fix", "fixed +2%")):
            line(lab, df[k])
        line("median minus fixed", df.med - df.fix); line("75th pct minus fixed", df.p75 - df.fix)
        years("p75 - fixed", df.p75 - df.fix)


def persist_test(bt, sess, log):
    """10: 1-min quotes 15:25-16:00 on cached fill days: sale limit repriced to every higher mid vs only after two
    snapshots in a row. Fill when a later bid reaches the limit; unfilled at 15:59 crosses at that bid."""
    sold = {(l[0], l[4], l[2]): l[1][-1] for l in log if l[1].startswith("sold")}
    rows = []
    for fp in sorted(glob.glob(str(data.ROOT / "chain1m" / "QQQ" / "*.parquet"))):
        _, day, exp = fp.rsplit("/", 1)[1][:-8].split("_")
        df = pd.read_parquet(fp)
        if df.empty:
            continue
        day, exp = pd.Timestamp(day), pd.Timestamp(exp)
        hit = [(k, r) for (d, x, k), r in sold.items() if d == day and x == exp]
        if not hit:
            continue
        k, r = hit[0]
        m = df[(df.strike == k) & (df.right == r)].set_index("timestamp").sort_index()
        m = m[(m.bid > 0) & (m.index.time >= pd.Timestamp("15:30").time())]
        if len(m) < 10:
            continue
        b, md = m.bid.values, ((m.bid + m.ask) / 2).values
        res = {}
        for key in ("every", "two"):
            lim, fill = md[0], None
            for i in range(1, len(m)):
                if b[i] >= lim:
                    fill = lim; break
                up = md[i] if key == "every" else min(md[i], md[i - 1])
                lim = max(lim, up) if key == "every" or md[i - 1] > lim else lim
            res[key], res[key + "_f"] = (fill if fill is not None else b[-1]) / md[0] - 1, fill is not None
        ups = np.diff(md) > 0
        res["fleet"] = (ups[:-1] & (np.diff(md)[1:] < 0)).sum() / max(ups[:-1].sum(), 1)
        rows.append(dict(d=day, **res))
    df = pd.DataFrame(rows).set_index("d")
    print(f"\n== 10 sale limit: chase every higher mid vs two snapshots in a row (1-min, 15:30-16:00, {len(df)} fill days with the wheel's contract)")
    print(f"  mid rises reversed the next minute: {df.fleet.mean() * 100:.0f}%")
    for k, lab in (("every", "reprice on every better mid"), ("two", "reprice after 2 snapshots")):
        print(f"  {lab:46s} credit vs 15:30 mid {df[k].mean() * 100:+.2f}% | filled at limit {df[k + '_f'].mean() * 100:.0f}%, rest crossed at the 15:59 bid")
    line("two-snapshot minus every (credit)", df.two - df.every)


def main():
    what = sys.argv[1:] or ["divroll", "ccancel", "hyg", "uncap", "limit", "collar", "sqqq", "exer", "cspread", "persist"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    sess = pd.DatetimeIndex(bt.sessions)
    calls = WH.rules(bt, "QQQ")["down+intra"]
    run = lambda **kw: WH.wheel(bt, "QQQ", calls, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                                puts=~WH.earnings_block(sess), fill=0.5, **kw)
    e, log = run()
    print("base wheel:")
    base = show("final wheel", e)
    tests = dict(divroll=lambda: divroll_test(bt, sess, run, base, log), ccancel=lambda: ccancel_test(bt, sess, run, base, log, calls),
                 hyg=lambda: hyg_test(bt, sess), uncap=lambda: uncap_test(bt, sess, log), limit=lambda: limit_test(bt, sess, log),
                 collar=lambda: collar_test(bt, sess, log), sqqq=lambda: sqqq_test(bt, sess, log), exer=lambda: exer_test(bt, sess),
                 cspread=lambda: cspread_test(bt, sess), persist=lambda: persist_test(bt, sess, log))
    for k in what:
        tests[k]()


if __name__ == "__main__":
    main()
