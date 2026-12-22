"""Fifth list, items 11-19, around the final QQQ wheel (7d 0.20-delta puts, 0.50-delta calls on down+intra, +roll,
exp_same, mega-cap earnings skip, tight-spread tie rule, mid fills), 2020-03 to 2026-12. Option legs at mid,
$0.65/contract/side. Each item is measured per trade off the base wheel's log or on its own (no wheel re-runs).
  11 keep    3% OTM ~30d protective put bought at assignment: on call-away sell it at once vs hold to the next weekly
             put sale (does the extra holding earn anything).
  13 nfp     QQQ protection bought the afternoon before the jobs report, sold the report-day close, vs other Thursdays.
             MNQ legs untestable (no futures-option chains). Dates: first Friday + known exceptions (shortcut).
  14 gld     GLD ATM/+5% ~30d call spread vs QQQ ATM/-5% put spread per $ debit, on days QQQ and TLT are both down 20d.
  15 span    put sold ~4 sessions before a mega-cap report: spanning put closed the day before the reaction vs put
             expiring before it vs skip (base).
  16 cbelow  call spread long ~2% under spot / short the active covered-call strike, same expiry, held to expiry.
  17 bearf   while flat: long 0.20-delta put alone vs financed by a 0.20/0.10-delta bear call spread, 7d to expiry.
  18 fund    long 7d ATM call vs + short 14d ATM / long 14d +3% call spread, all closed the session before the 7d expiry.
  19 take    7d ATM/+2% call spread: close at natural bid >= 80% of width vs hold to expiry.
  12 (whole-book stress sizing) repeats wheel-ten-ideas / batch6; 20 (SMART vs direct routing) has no fill data.
"""
import dataclasses
import sys

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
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
    print(f"  {lab:44s} n {len(x):4d} mean {x.mean() * 100:+7.2f}% t {tstat(x):5.2f} hit {(x > 0).mean() * 100:3.0f}% {extra}", flush=True)


def years(lab, s):
    s = s.dropna()
    print(f"    {lab} by year: " + " ".join(f"{y} {g.mean() * 100:+.1f}%({len(g)})" for y, g in s.groupby(s.index.year)))


def held_days(sess, log):
    held = pd.Series(False, sess)
    for l in log:
        if l[1] in ("assigned", "called away"):
            held[l[0]:] = l[1] == "assigned"
    return held


def keep_test(bt, log, sess):
    """11: protective put kept from call-away to the next put sale."""
    q = bt.t["QQQ"]; out = []
    for i, l in enumerate(log):
        if l[1] != "assigned":
            continue
        a = l[0]
        c = next((m[0] for m in log[i + 1:] if m[1] == "called away"), None)
        if c is None:
            continue
        g = chain(q, bt, a, "P", 30, tol=10)
        if g is None:
            continue
        r = near(g, q.close[a] * 0.97); k, x = r.name, r.expiration
        p = next((m[0] for m in log if m[1] == "sold P" and m[0] >= c), None)
        if p is None or x <= c:
            continue
        vc, vp = val(q, sess, c, "P", k, x), val(q, sess, p, "P", k, x)
        if vc is None or vp is None:
            continue
        gap = sess.searchsorted(p) - sess.searchsorted(c)
        out.append(dict(c=c, gap=gap, d=(vp - vc) / q.close[c], rel=(vp - vc) / vc if vc > 0 else np.nan,
                        cost=mid(r) / q.close[a]))
    df = pd.DataFrame(out).set_index("c")
    print(f"\n== 11 keep protective put after call-away ({len(df)} cycles; gap sessions to next put sale: "
          f"0 {(df.gap == 0).sum()}, 1 {(df.gap == 1).sum()}, 2+ {(df.gap > 1).sum()}; put cost {df.cost.mean() * 100:.2f}% of QQQ)")
    line("hold vs sell at once, per $ QQQ", df.d)
    line("same, gap >= 1 session only", df.d[df.gap > 0])
    line("hold vs sell, % of put value (gap >= 1)", df.rel[df.gap > 0])


def nfp_dates(sess):
    # shortcut: first Friday + known moves (Jan, Thursday-before-holiday, 2025 shutdown); upgrade with the BLS archive
    fr = sess[(sess.day_of_week == 4) & (sess.day <= 7)]
    jan = pd.to_datetime(["2021-01-08", "2022-01-07", "2023-01-06", "2024-01-05", "2025-01-10", "2026-01-09"])
    out = set(fr[fr.month != 1]) | set(jan) | set(pd.to_datetime(["2020-07-02", "2021-07-02", "2025-07-03", "2025-11-20", "2025-12-16"]))
    out -= set(pd.to_datetime(["2020-07-03", "2021-07-02", "2025-10-03", "2025-11-07", "2025-12-05"]))
    out |= {pd.Timestamp("2021-07-02")}
    return pd.DatetimeIndex(sorted(d for d in out if d in set(sess)))


def nfp_test(bt, sess):
    """13: put / put spread bought the close before the report, sold the report-day close."""
    q = bt.t["QQQ"]; nfp = set(nfp_dates(sess)); out = []
    for j in range(1, len(sess)):
        d0, d1 = sess[j - 1], sess[j]
        if d1 not in nfp and d0.weekday() != 3:
            continue
        g = chain(q, bt, d0, "P", 7)
        if g is None:
            continue
        S = q.close[d0]; a, b = bydelta(g, 0.20), near(g, S * 0.97)
        r = dict(d=d1, nfp=d1 in nfp, qret=q.close[d1] / S - 1)
        for key, lg in (("put", [(1, "P", a.name, a.expiration)]),
                        ("spread", [(1, "P", near(g, S).name, a.expiration), (-1, "P", b.name, a.expiration)])):
            deb, v = book(q, sess, d0, lg), book(q, sess, d1, lg)
            fee = 2 * FEE * len(lg)
            r[key] = (v - deb - fee) / (deb + fee / 2) if deb and v is not None and deb > 0 else np.nan
        out.append(r)
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 13 jobs report: QQQ protection bought the prior close, sold report-day close (P&L per $ debit, fees in)")
    for key in ("put", "spread"):
        for lab, m in (("report days", df.nfp), ("other Thursday->Friday", ~df.nfp)):
            g = df[m]
            line(f"{key} 0.20d / ATM-3% | {lab}", g[key], f"| QQQ |move| {g.qret.abs().mean() * 100:.2f}% down<-1% {(g.qret < -0.01).mean() * 100:.0f}%")
    years("report-day put", df[df.nfp]["put"])


def gld_test(bt, sess):
    """14: GLD call spread vs QQQ put spread per $ debit when QQQ and TLT both fell over 20 sessions."""
    q, gl, tl = bt.t["QQQ"], bt.t["GLD"], bt.t["TLT"]
    qa, ta = q.bars.adj_close, tl.bars.adj_close
    both = (qa.pct_change(20) < 0) & (ta.pct_change(20) < 0)
    out, nxt = [], {True: sess[0], False: sess[0]}
    for d in sess[sess.day_of_week == 4]:
        if d not in both.index or not pd.notna(qa.pct_change(20).get(d)):
            continue
        r = dict(d=d, both=bool(both[d])); xs = []
        if d < nxt[r["both"]]:   # one open ~30d spread per state: weekly entries would overlap ~4x and inflate the t-stats
            continue
        for key, T, w, right in (("gld", gl, 1.05, "C"), ("qqq", q, 0.95, "P")):
            g = chain(T, bt, d, right, 30, tol=8)
            if g is None:
                break
            S = T.close[d]; k1, k2 = near(g, S), near(g, S * w)
            if k1.name == k2.name or k1.expiration > sess[-1]:   # expiry past the data: not settled
                break
            lg = [(1, right, k1.name, k1.expiration), (-1, right, k2.name, k1.expiration)]
            deb, v = book(T, sess, d, lg), book(T, sess, k1.expiration, lg)
            if not deb or deb <= 0 or v is None:
                break
            r[key] = (v - deb - 4 * FEE) / (deb + 2 * FEE); xs.append(k1.expiration)
        else:
            out.append(r); nxt[r["both"]] = max(xs)
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 14 GLD call spread vs QQQ put spread, Fridays, ~30d held to expiry, P&L per $ debit (same debit = compare these)")
    for lab, m in (("QQQ & TLT 20d both down", df.both), ("all other Fridays", ~df.both)):
        line(f"GLD ATM/+5% C | {lab}", df.gld[m])
        line(f"QQQ ATM/-5% P | {lab}", df.qqq[m], f"| corr GLD/QQQ legs {df.gld[m].corr(df.qqq[m]):+.2f}")
    years("both-down GLD", df.gld[df.both]); years("both-down QQQ", df.qqq[df.both])


def span_test(bt, sess):
    """15: put spanning a mega-cap report closed before it vs put expiring before it (vs skip = 0)."""
    q = bt.t["QQQ"]; d0s = []
    for nm in ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL"):
        e = data.earnings(nm); e = e[pd.to_datetime(e.report_date) >= sess[0]]
        for rd, when in zip(pd.to_datetime(e.report_date), e["when"]):
            j = sess.searchsorted(rd) + (0 if isinstance(when, str) and "b" in when.lower() else 1)
            if 5 <= j < len(sess):
                d0s.append(j - 1)
    first, last = [], -99
    for j in sorted(set(d0s)):
        if j - last > 10:
            first.append(j)
        last = j
    out = []
    for j in first:
        e, d0, d1 = sess[j - 4], sess[j], sess[j + 1]
        S = q.close[e]; r = dict(d=e, qret=q.close[d1] / q.close[d0] - 1)
        a = chain(q, bt, e, "P", 7, tol=4, after=d0)
        if a is not None:
            p = bydelta(a, 0.20); lg = [(-1, "P", p.name, p.expiration)]
            v0, v1 = book(q, sess, e, lg), book(q, sess, d0, lg)
            if v1 is not None:
                r |= dict(span=(v1 - v0 - 2 * FEE) / p.name, left=v1 / v0, sprem=-v0 / p.name,
                          shold=(book(q, sess, p.expiration, lg) - v0 - FEE) / p.name if p.expiration <= sess[-1] else np.nan)
        b = chain(q, bt, e, "P", 3, tol=3, before=d0)
        if b is not None and b.dte.iloc[0] >= 1:
            p = bydelta(b, 0.20); lg = [(-1, "P", p.name, p.expiration)]
            r |= dict(pre=(book(q, sess, p.expiration, lg) - book(q, sess, e, lg) - FEE) / p.name, bprem=-book(q, sess, e, lg) / p.name)
        out.append(r)
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 15 put around mega-cap reports ({len(df)} report clusters, entry 4 sessions before the last pre-report close; "
          f"P&L per $ strike, skip = 0)")
    line("spanning put closed day before report", df.span, f"| premium {df.sprem.mean() * 100:.2f}%, left at exit {df.left.mean() * 100:.0f}% of it")
    line("same put held through report to expiry", df.shold)
    line("put expiring before report", df.pre, f"| premium {df.bprem.mean() * 100:.2f}%")
    print(f"    reaction-day QQQ: mean {df.qret.mean() * 100:+.2f}% worst {df.qret.min() * 100:+.2f}%")
    years("spanning closed", df.span)


def cbelow_test(bt, sess, log):
    """16: call spread under the active covered call, after the down day the call was sold on."""
    q = bt.t["QQQ"]; out = []
    for l in log:
        if l[1] != "sold C":
            continue
        f, K, x = l[0], l[2], l[4]
        g = chain(q, bt, f, "C", (x - f).days, tol=0)
        if g is None or K not in g.index or x > sess[-1]:   # expiry past the data: not settled
            continue
        lo = near(g, q.close[f] * 0.98)
        if lo.name >= K:
            continue
        lg = [(1, "C", lo.name, x), (-1, "C", K, x)]
        deb, v = book(q, sess, f, lg), book(q, sess, x, lg)
        if deb and deb > 0 and v is not None:
            out.append(dict(d=f, r=(v - deb - 4 * FEE) / (deb + 2 * FEE), w=(K - lo.name) / q.close[f], qret=q.close[sess[sess.searchsorted(x, "right") - 1]] / q.close[f] - 1))
    df = pd.DataFrame(out).set_index("d")
    print(f"\n== 16 call spread below the covered-call strike (long ~-2%, short the call strike; width {df.w.mean() * 100:.1f}% of QQQ), per $ debit")
    line("all covered-call cycles", df.r)
    line("QQQ up 0-2% to expiry (moderate rebound)", df.r[(df.qret > 0) & (df.qret <= 0.02)])
    line("QQQ down to expiry", df.r[df.qret <= 0])
    years("cbelow", df.r)


def weekly(bt, sess, fn, days=None):
    q = bt.t["QQQ"]; out = []
    for d in sess[sess.day_of_week == 4]:
        if days is not None and not days.get(d, False):
            continue
        r = fn(q, d)
        if r:
            out.append(dict(d=d, **r))
    return pd.DataFrame(out).set_index("d")


def bearf_test(bt, sess, log):
    """17: flat weeks, long put alone vs financed by a bear call spread (per $ QQQ, to expiry)."""
    flat = ~held_days(sess, log)
    def fn(q, d):
        p, c = chain(q, bt, d, "P", 7), chain(q, bt, d, "C", 7)
        if p is None or c is None:
            return None
        a, s, w = bydelta(p, 0.20), bydelta(c, 0.20), bydelta(c, 0.10)
        if w.name <= s.name:
            return None
        x, S = a.expiration, q.close[d]
        if x > sess[-1]:   # expiry past the data: not settled
            return None
        put = [(1, "P", a.name, x)]; fin = put + [(-1, "C", s.name, x), (1, "C", w.name, x)]
        o = {}
        for key, lg in (("put", put), ("fin", fin)):
            v0, v1 = book(q, sess, d, lg), book(q, sess, x, lg)
            if v0 is None or v1 is None:
                return None
            o[key], o[key + "0"] = (v1 - v0 - 2 * FEE * len(lg)) / S, v0 / S
        o["qret"] = q.close[sess[sess.searchsorted(x, "right") - 1]] / S - 1
        return o
    df = weekly(bt, sess, fn, flat)
    print(f"\n== 17 flat weeks: 0.20d long put vs put + short 0.20d / long 0.10d bear call spread, 7d to expiry, per $ QQQ")
    for key, lab in (("put", "long put"), ("fin", "put financed by bear call spread")):
        line(lab, df[key], f"| debit {df[key + '0'].mean() * 100:.2f}% | QQQ +2%+ weeks {df[key][df.qret > 0.02].mean() * 100:+.2f}% "
                           f"| QQQ -2%- weeks {df[key][df.qret < -0.02].mean() * 100:+.2f}% | worst {df[key].min() * 100:+.2f}%")
    line("financed minus plain", df.fin - df.put)
    years("financed", df.fin)


def fund_test(bt, sess):
    """18: long 7d ATM call funded by a short 14d ATM / long 14d +3% call spread, closed before the 7d expiry."""
    def fn(q, d):
        a, b = chain(q, bt, d, "C", 7), chain(q, bt, d, "C", 14)
        if a is None or b is None:
            return None
        S = q.close[d]; c7, c14, w14 = near(a, S), near(b, S), near(b, S * 1.03)
        x7 = c7.expiration; j = sess.searchsorted(x7) - 1
        if w14.name <= c14.name or sess[j] <= d or x7 > sess[-1]:   # 7d expiry past the data
            return None
        ex = sess[j]
        call = [(1, "C", c7.name, x7)]; fund = call + [(-1, "C", c14.name, c14.expiration), (1, "C", w14.name, c14.expiration)]
        o = dict(qret=q.close[ex] / S - 1)
        for key, lg in (("call", call), ("fund", fund)):
            v0, v1 = book(q, sess, d, lg), book(q, sess, ex, lg)
            if v0 is None or v1 is None:
                return None
            o[key], o[key + "0"] = (v1 - v0 - 2 * FEE * len(lg)) / S, v0 / S
        return o
    df = weekly(bt, sess, fn)
    print(f"\n== 18 long 7d ATM call vs + 14d ATM/+3% short call spread, all closed the session before the 7d expiry, per $ QQQ")
    for key, lab in (("call", "long 7d call"), ("fund", "funded by farther call spread")):
        line(lab, df[key], f"| debit {df[key + '0'].mean() * 100:+.2f}% | QQQ +3%+ {df[key][df.qret > 0.03].mean() * 100:+.2f}% "
                           f"| QQQ <0 {df[key][df.qret < 0].mean() * 100:+.2f}%")
    years("funded", df.fund)


def take_test(bt, sess):
    """19: 7d ATM/+2% call spread, close when the natural exit bid reaches 80% of width vs hold."""
    def fn(q, d):
        g = chain(q, bt, d, "C", 7)
        if g is None:
            return None
        S = q.close[d]; a, b = near(g, S), near(g, S * 1.02)
        if b.name <= a.name:
            return None
        x = a.expiration; lg = [(1, "C", a.name, x), (-1, "C", b.name, x)]
        if x > sess[-1]:   # expiry past the data: not settled
            return None
        deb, end, W = book(q, sess, d, lg), book(q, sess, x, lg), b.name - a.name
        if not deb or deb <= 0 or end is None:
            return None
        tk, hit = end, False
        for dd in sess[(sess > d) & (sess < x)]:
            v = book(q, sess, dd, lg, "nat")
            if v is not None and v >= 0.8 * W:
                tk, hit = v, True; break
        return dict(hold=(end - deb - 4 * FEE) / (deb + 2 * FEE), take=(tk - deb - 4 * FEE) / (deb + 2 * FEE), hit=hit)
    df = weekly(bt, sess, fn)
    print(f"\n== 19 7d ATM/+2% call spread: take at natural bid >= 80% width vs hold, per $ debit (take fired {df.hit.sum()} of {len(df)})")
    line("hold to expiry", df.hold)
    line("take at 80%", df["take"])
    line("take minus hold", df["take"] - df.hold, f"| on fired trades {(df["take"] - df.hold)[df.hit].mean() * 100:+.2f}%")
    years("take minus hold", df["take"] - df.hold)


def main():
    what = sys.argv[1:] or ["keep", "nfp", "gld", "span", "cbelow", "bearf", "fund", "take"]
    uni = ("SPY", "QQQ") + (("GLD", "TLT") if "gld" in what else ()) + \
          (("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL") if "span" in what else ())
    bt = Backtest(dataclasses.replace(Config(), universe=uni), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    sess = pd.DatetimeIndex(bt.sessions)
    e, log = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6,
                      puts=~WH.earnings_block(sess), fill=0.5)
    s = WH.stats(e)
    print(f"base wheel {s['cagr'] * 100:.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:.2f}", flush=True)
    for k, f in (("keep", lambda: keep_test(bt, log, sess)), ("nfp", lambda: nfp_test(bt, sess)), ("gld", lambda: gld_test(bt, sess)),
                 ("span", lambda: span_test(bt, sess)), ("cbelow", lambda: cbelow_test(bt, sess, log)),
                 ("bearf", lambda: bearf_test(bt, sess, log)), ("fund", lambda: fund_test(bt, sess)), ("take", lambda: take_test(bt, sess))):
        if k in what:
            f()


if __name__ == "__main__":
    main()
