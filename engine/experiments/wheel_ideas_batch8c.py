"""Wheel ideas batch 8, add-ons to the final QQQ wheel (wheel_batch4.run: 7-day 0.20-delta puts, 0.50-delta calls on
down+intra, +roll, earnings skip, mid fills), 2020-03 to 2026-12. Edge = CAGR minus the plain wheel at the constant
leverage (0.5..1.6) with the same max drawdown.
  skew    buy the short put back (next session) when the ~30d 0.10-delta put IV minus ATM IV jumps (1-day change above
          its trailing 252-day q-quantile) while ATM IV barely moves (|change| below its trailing median); sit out w sessions.
          Warning check: QQQ next 5 sessions after signal days vs all days; share of -3% weeks with a signal in the 5 before.
  stagger half the book writes 7-day calls, half 14-day (two independent half wheels); also all 14-day.
  early   covered call ITM by >= x the session before its expiry: sell the next 0.20-delta 7-day put at that close (mid),
          sized like the call. Called away: closed at the expiry close mid (the wheel sells its own put there); shares
          stay (reversal): held to its expiry at intrinsic on top of the shares. Overlay on the base curve.
  bwb     puts replaced by a 7-day put broken-wing butterfly: +1 K2 + a, -2 K2 (0.20 delta), +1 K2 - b (b > a, x spot),
          credit only, sized so the max loss (b - a) x spot - credit = R x equity; cash-settled at intrinsic.
  monthly base put sales whose standard monthly (3rd Friday) is within one session of the pick: credit, spread, sizes
          (5-min NBBO where cached), assignment; wheel that takes the monthly there.
  mid     put sale days with 5-min chains: sell at the bid at t0 vs rest at mid until 15:55 (fills when a later bid
          reaches it); option mid 5 / 30 minutes after each fill; missed orders.
  callspr each month spend f x last month's option income (equity change minus share P&L minus interest) on the longest
          listed (<= 60 DTE) QQQ 0.50-delta / +10% call spread, held to expiry (overlay).
  fomc    long ATM QQQ straddle 10:00 -> 13:55 on FOMC days vs the same hours on other days (5-min NBBO, ask in, bid out).
  tlt     signal TLT 20d <= -3% and QQQ 20d < 0: buy a ~30d ATM / -5% put spread on TLT or QQQ, debit d x equity,
          held to expiry (overlay); offset of wheel losses over the holds.
  cad     modelled 6C (CAD/USD) 1-month call spread ATM / +2% at BS with IV = 1.1 x 21d realized, 1 tick + $2.50 a leg,
          notional h x the CAD equity; wheel in CAD hedged vs unhedged (no CAD option data cached).
  deck-stack exec backend -- python -W ignore -m engine.experiments.wheel_ideas_batch8c [idea ...]
"""
import dataclasses
import re
import sys
from math import erf, exp, log, sqrt

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments import wheel_batch4 as B

SRC = B.SRC
REP = [("        if short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:   # no fills on a split day\n",
        '''        if SKX is not None and short and short["right"] == "P" and SKX.get(d, False) and i + 1 < len(sess) and sess[i + 1] not in t.splits:
            qf = fquote(t, bt, sess[i + 1], short)
            if qf is not None:
                cash -= px(qf) * 100 * short["n"]; short = None; cool = i + 1 + SKW; log.append((d, "skew exit"))
        if short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:   # no fills on a split day
'''),
       ("        eq[d] = cash", '''        att.setdefault("sh", {})[d] = sh; att.setdefault("intc", {})[d] = att["interest"]
        eq[d] = cash'''),
       ('log.append((f, "sold " + right, row.strike, row.bid, row.expiration))', 'log.append((f, "sold " + right, row.strike, row.bid, row.expiration, n, row.ask))')]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
WH.SKX, WH.SKW = None, 0
exec(SRC, WH.__dict__)

bt, T, SESS, BLK, CALL = B.bt, B.T, B.SESS, B.BLK, B.CALL
S = T.close.reindex(SESS)
IS, OOS = B.IS, B.OOS
for L in np.round(np.arange(0.5, 1.61, 0.1), 2):
    B.GRID[L] = WH.stats(B.run(L)[0])
BASE = B.run(1.0)
E0, LOG0 = BASE
show, edge = B.show, B.edge
mid = lambda q: (q.bid + q.ask) / 2


def wheel(**kw):
    return WH.wheel(bt, "QQQ", CALL, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, puts=~BLK, fill=0.5, **kw)


def with_overlay(pnl, e=E0):
    return e + pnl.reindex(e.index).fillna(0).cumsum()


def surf(d, right="P"):
    return T.surface(d, right, bt.rate[d]) if d in SESS else None


def quote(d, right, k, x):
    return WH.quote(T, bt, d, dict(right=right, strike=k, expiration=x))


def exp_sess(x):
    return SESS[min(SESS.searchsorted(pd.Timestamp(x), side="right") - 1, len(SESS) - 1)]


def sales(log, right="P"):
    return pd.DataFrame([dict(f=l[0], k=l[2], bid=l[3], exp=pd.Timestamp(l[4]), n=l[5], ask=l[6]) for l in log if l[1] == "sold " + right])


def iv_at(g, dl):
    """IV at |delta| dl by linear interpolation in one expiry's put chain."""
    g = g[np.isfinite(g.iv)].assign(ad=lambda x: x.delta.abs()).sort_values("ad")
    return np.interp(dl, g.ad, g.iv) if len(g) > 3 and g.ad.min() <= dl <= g.ad.max() else np.nan


# ---------------- 1. skew exit
def skew_series():
    rows = {}
    for d in SESS:
        g = surf(d)
        if g is None:
            continue
        g = g[(g.dte >= 20) & (g.dte <= 45)]
        if g.empty:
            continue
        x = g.expiration.iloc[(g.dte - 30).abs().argmin()]
        h = g[g.expiration == x]
        rows[d] = (iv_at(h, 0.10), iv_at(h, 0.50))
    df = pd.DataFrame(rows, index=["iv10", "atm"]).T
    df["skew"] = df.iv10 - df.atm
    return df


def idea_skew():
    print("\n== 1. skew-steepening exit")
    df = skew_series()
    ds, da = df["skew"].diff(), df.atm.diff().abs()
    f5 = S.shift(-5) / S - 1
    sell = f5 <= -0.03
    print(f"  skew days {df['skew'].notna().sum()}, mean skew {df['skew'].mean() * 100:.2f} vol pts; all days: QQQ next 5 {f5.mean() * 100:+.2f}%, "
          f"P(<= -3%) {sell.mean() * 100:.1f}%")
    for q in (0.80, 0.90, 0.95):
        sig = (ds > ds.rolling(252, 60).quantile(q)) & (da < da.rolling(252, 60).median())
        sig = sig.reindex(SESS).fillna(False)
        pre = sell & sig.rolling(5, min_periods=1).max().astype(bool).shift(1, fill_value=False).reindex(SESS)
        print(f"  q {q:.2f}: signals {sig.sum():3d}; next 5 after signal {f5[sig].mean() * 100:+.2f}% P(<= -3%) {sell[sig].mean() * 100:.1f}%; "
              f"-3% weeks preceded by a signal {pre.sum()}/{sell.sum()} ({pre.sum() / max(sell.sum(), 1) * 100:.0f}%) vs base rate "
              f"{(1 - (1 - sig.mean()) ** 5) * 100:.0f}%")
        for w in (0, 2, 5):
            WH.SKX, WH.SKW = sig, w
            e, lg = wheel()
            show(f"  skew exit q{q:.2f} wait {w}", e, lg, f"exits {sum(l[1] == 'skew exit' for l in lg)}")
    WH.SKX, WH.SKW = None, 0


# ---------------- 2. stagger call expiries
def idea_stagger():
    print("\n== 2. staggered calls 7 / 14 days")
    c14 = lambda d, f, right, dte: 14 if right == "C" else dte
    WH.DT = lambda d, f, right, dte: dte
    a, la = wheel(cap=5e5)
    WH.DT = c14
    b, lb = wheel(cap=5e5)
    f, lf = wheel()
    WH.DT = lambda d, f, right, dte: dte
    for name, e, lg in (("base 7d calls", E0, LOG0), ("half 7d / half 14d calls", a + b, la + lb), ("all 14d calls", f, lf)):
        ca = [l[0] for l in lg if l[1] == "called away"]
        after = np.nanmean([S.shift(-10).get(d, np.nan) / S[d] - 1 for d in ca]) * 100
        show("  " + name, e, lg, f"called away {len(ca)}, QQQ next 10 sessions after call-away {after:+.2f}%")


# ---------------- 3. put before a likely call-away
def idea_early():
    print("\n== 3. next put opened the session before a likely call-away")
    calls = sales(LOG0, "C")
    for x in (0.0, 0.01, 0.02):
        pnl, rev, n_ev, rows = pd.Series(0.0, SESS), 0, 0, []
        for c in calls.itertuples():
            if pd.Timestamp(c.exp) > SESS[-1]:                    # expiry past the data end
                continue
            xs = exp_sess(c.exp); j = SESS.get_loc(xs)
            d = SESS[j - 1]
            if d <= c.f or S[d] < c.k * (1 + x):
                continue
            row = B.TIE(surf(d), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
            if row is None:
                continue
            if S[xs] <= c.k and pd.Timestamp(row.expiration) > SESS[-1]:   # reversal put would settle past the data end
                continue
            n_ev += 1; prem = mid(row) * 100 * c.n
            if S[xs] > c.k:                                         # called away: put closed at the expiry close
                q = quote(xs, "P", row.strike, row.expiration)
                if q is None:
                    continue
                v = prem - mid(q) * 100 * c.n; pnl[xs] += v
            else:                                                   # reversal: shares stay, the put rides to its expiry
                rev += 1; xe = exp_sess(row.expiration)
                v = prem - max(row.strike - S[xe], 0) * 100 * c.n; pnl[xe] += v
            rows.append(dict(d=d, v=v, rev=S[xs] <= c.k))
        r = pd.DataFrame(rows)
        show(f"  early put ITM >= {x:.0%}", with_overlay(pnl), LOG0,
             f"events {n_ev}, reversals {rev}, $ mean called {r.v[~r.rev].mean():+.0f} reversal {r.v[r.rev].mean() if rev else 0:+.0f}")


# ---------------- 4. broken-wing butterfly instead of the put
def bwb_book(a, b, R, fill=0.5):
    cash, pos, eq, n_tr, cr = 1e6, None, {}, 0, []
    pxs = lambda r, s: r.ask - fill * (r.ask - r.bid) if s > 0 else r.bid + fill * (r.ask - r.bid)
    for i, d in enumerate(SESS):
        cash *= 1 + bt.rate.get(d, 0) / 252
        if pos and d >= pos["xs"]:
            cash += sum(m * max(k - S[d], 0) for k, m in pos["legs"]) * 100 * pos["n"]; pos = None
        if pos is None and not BLK.get(d, False):
            g = surf(d); row = B.TIE(g, 0.20, 7, (0.10, 0.30), bt.cfg.costs) if g is not None else None
            if row is not None:
                h = g[(g.expiration == row.expiration) & np.isfinite(g.ask) & (g.ask > 0)]
                up, lo = h.iloc[(h.strike - (row.strike + a * S[d])).abs().argmin()], h.iloc[(h.strike - (row.strike - b * S[d])).abs().argmin()]
                credit = 2 * pxs(row, -1) - pxs(up, 1) - pxs(lo, 1)
                loss = (row.strike - lo.strike) - (up.strike - row.strike) - credit
                if credit > 0 and loss > 0 and up.strike > row.strike > lo.strike:
                    n = int(R * cash / (loss * 100))
                    if n:
                        cash += credit * 100 * n; n_tr += 1; cr.append(credit / S[d])
                        pos = dict(xs=exp_sess(row.expiration), n=n, legs=((up.strike, 1), (row.strike, -2), (lo.strike, 1)))
        eq[d] = cash + (sum(m * max(k - S[d], 0) for k, m in pos["legs"]) * 100 * pos["n"] if pos else 0)
    return pd.Series(eq), n_tr, np.mean(cr) * 1e4 if cr else np.nan


def idea_bwb():
    print("\n== 4. broken-wing put butterfly replaces the weekly put (no shares, no calls)")
    for a, b in ((0.01, 0.02), (0.01, 0.03), (0.02, 0.04), (0.01, 0.05)):
        for R in (0.05, 0.10, 0.20):
            e, n, cbp = bwb_book(a, b, R)
            show(f"  bwb +{a:.0%}/-{b:.0%} R {R:.2f}", e, [], f"trades {n}, credit {cbp:.1f} bp of spot")


# ---------------- 5. standard monthly vs weekly
def third_friday(y, m):
    d = pd.Timestamp(y, m, 15)
    return d + pd.Timedelta(days=(4 - d.weekday()) % 7)


def monthly_near(f, x):
    """Standard monthly expiry (3rd Friday, Thursday when the Friday is no session) within one session of x, not x itself."""
    for m in (third_friday(x.year, x.month),):
        if m not in SESS and m - pd.Timedelta(days=1) in SESS:
            m -= pd.Timedelta(days=1)
        if m != x and m > f and abs(SESS.searchsorted(m) - SESS.searchsorted(x)) <= 1:
            return m
    return None


def five_min(f, x, k, hm=("15:45", "15:50", "15:55")):
    fn = data.ROOT / "chain5m" / "QQQ" / f"{f:%Y%m%d}_{pd.Timestamp(x):%Y%m%d}.parquet"
    if not fn.exists():
        return None
    c = pd.read_parquet(fn)
    c = c[(c.right == "P") & (c.strike == k) & c.timestamp.dt.strftime("%H:%M").isin(hm)]
    return c[["bid", "ask", "bid_size", "ask_size"]].mean() if len(c) else None


def idea_monthly():
    print("\n== 5. standard monthly within one session of the weekly pick")
    rows = []
    for s in sales(LOG0).itertuples():
        m = monthly_near(s.f, s.exp)
        if m is None or pd.Timestamp(s.exp) > SESS[-1] or m > SESS[-1]:   # expiry past the data end
            continue
        g = surf(s.f); h = g[g.expiration == m] if g is not None else []
        if not len(h):
            rows.append(dict(f=s.f, listed=False)); continue
        r = h.iloc[(h.delta.abs() - 0.20).abs().argmin()]
        wq, mq = five_min(s.f, s.exp, s.k), five_min(s.f, m, r.strike)
        rows.append(dict(f=s.f, listed=True, wk_exp=s.exp, mo_exp=m, wk_k=s.k, mo_k=r.strike,
                         wk_cr_day=(s.bid + s.ask) / 2 / max((s.exp - s.f).days, 1), mo_cr_day=mid(r) / max((m - s.f).days, 1),
                         wk_spr=s.ask - s.bid, mo_spr=r.ask - r.bid,
                         wk_asg=S[exp_sess(s.exp)] < s.k, mo_asg=S[exp_sess(m)] < r.strike,
                         wk_size=wq.bid_size if wq is not None else np.nan, mo_size=mq.bid_size if mq is not None else np.nan))
    df = pd.DataFrame(rows)
    print(f"  base put sales {len(sales(LOG0))}, with a monthly within one session {len(df)}, monthly listed in the EOD chain {df.listed.sum() if len(df) else 0}")
    if len(df) and df.listed.any():
        d = df[df.listed]
        print(f"  premium/day weekly ${d.wk_cr_day.mean():.4f} vs monthly ${d.mo_cr_day.mean():.4f}; spread ${d.wk_spr.mean():.3f} vs ${d.mo_spr.mean():.3f}; "
              f"assigned {d.wk_asg.sum()} vs {d.mo_asg.sum()}; 15:45-15:55 bid size (cached days {d.wk_size.notna().sum()}/{d.mo_size.notna().sum()}) "
              f"{d.wk_size.mean():.0f} vs {d.mo_size.mean():.0f}")
        mset = {r.f: r.mo_exp for r in d.itertuples()}
        WH.DT = lambda dd, f, right, dte: (mset[f] - f).days if right == "P" and f in mset else dte
        e, lg = wheel()
        WH.DT = lambda dd, f, right, dte: dte
        show("  wheel takes the monthly there", e, lg)


# ---------------- 6. passive mid vs marketable
def idea_mid():
    print("\n== 6. passive mid vs marketable sale (5-min NBBO, same strike)")
    res = []
    for s in sales(LOG0).itertuples():
        fn = data.ROOT / "chain5m" / "QQQ" / f"{s.f:%Y%m%d}_{s.exp:%Y%m%d}.parquet"
        if not fn.exists():
            continue
        c = pd.read_parquet(fn)
        c = c[(c.right == "P") & (c.strike == s.k) & (c.bid > 0) & (c.ask >= c.bid)]
        c = c.set_index(c.timestamp.dt.strftime("%H:%M")).sort_index()
        c["m"] = (c.bid + c.ask) / 2
        for t0 in ("10:00", "15:00"):
            if t0 not in c.index:
                continue
            q0, later = c.loc[t0], c[(c.index > t0) & (c.index <= "15:55")]
            hit = later[later.bid >= q0.m]
            tf = hit.index[0] if len(hit) else None
            at = lambda t, k: c.m[c.index >= (pd.Timestamp("2000-01-01 " + t) + pd.Timedelta(minutes=k)).strftime("%H:%M")]
            m5, m30 = at(t0, 5), at(t0, 30)
            r = dict(t0=t0, prem=q0.m, spr=q0.ask - q0.bid, mkt=q0.bid, mkt5=m5.iloc[0] if len(m5) else np.nan, mkt30=m30.iloc[0] if len(m30) else np.nan,
                     filled=tf is not None, end_bid=c.bid[c.index <= "16:00"].iloc[-1])
            if tf is not None:
                f5, f30 = at(tf, 5), at(tf, 30)
                r |= dict(pas=q0.m, pas5=f5.iloc[0] if len(f5) else np.nan, pas30=f30.iloc[0] if len(f30) else np.nan)
            res.append(r)
    df = pd.DataFrame(res)
    for t0, g in df.groupby("t0"):
        fl = g[g.filled]
        pc = lambda x: x / g.prem.mean() * 100
        print(f"  {t0}: sales {len(g)}, spread ${g.spr.mean():.3f} ({(g.spr / g.prem).mean() * 100:.1f}% of premium); passive mid filled {len(fl)} ({len(fl) / len(g) * 100:.0f}%), missed {len(g) - len(fl)}")
        print(f"     marketable: bid vs mid +5 {pc((g.mkt - g.mkt5).mean()):+.2f}% / +30 {pc((g.mkt - g.mkt30).mean()):+.2f}% of premium (credit kept after the move)")
        print(f"     passive fills: fill vs mid +5 {pc((fl.pas - fl.pas5).mean()):+.2f}% / +30 {pc((fl.pas - fl.pas30).mean()):+.2f}%; "
              f"vs t0 bid {pc((fl.pas - fl.mkt).mean()):+.2f}%")
        tot = np.where(g.filled, g.get("pas", np.nan), g.end_bid)
        print(f"     all passive orders, missed sold at the 15:55 bid: {pc(np.nanmean(tot - g.mkt)):+.2f}% of premium vs marketable at t0")


# ---------------- 7. call spread from premiums
def idea_callspr():
    print("\n== 7. monthly call spread bought with a share of last month's option income")
    att = E0.attrs
    sh, ic = pd.Series(att["sh"]).reindex(SESS), pd.Series(att["intc"]).reindex(SESS)
    split = pd.Series({d: r for d, r in T.splits.items()}).reindex(SESS).fillna(1)
    opt = E0.diff() - sh.shift(1) * (S * split - S.shift(1)) - ic.diff()
    mon = opt.groupby(SESS.to_period("M")).sum()
    first = pd.Series(SESS, SESS).groupby(SESS.to_period("M")).first()
    print(f"  option income/month: mean ${mon.mean():,.0f}, positive months {(mon > 0).mean() * 100:.0f}%")
    for frac in (0.10, 0.25, 0.50):
        pnl, n_tr, spent = pd.Series(0.0, SESS), 0, 0.0
        for per, d in first.items():
            budget = frac * mon.get(per - 1, 0)
            g = surf(d, "C")
            if budget <= 0 or g is None:
                continue
            x = g.expiration[g.dte <= 60].max()
            h = g[(g.expiration == x) & np.isfinite(g.ask) & (g.ask > 0)]
            if h.empty:
                continue
            lo, hi = h.iloc[(h.delta - 0.50).abs().argmin()], h.iloc[(h.strike - S[d] * 1.10).abs().argmin()]
            debit = mid(lo) - mid(hi)
            n = int(budget / (debit * 100)) if debit > 0 and hi.strike > lo.strike else 0
            if not n:
                continue
            if pd.Timestamp(x) > SESS[-1]:                          # expiry past the data end
                continue
            xe = exp_sess(x); n_tr += 1; spent += debit * 100 * n
            pnl[d] -= debit * 100 * n
            pnl[xe] += (min(max(S[xe] - lo.strike, 0), hi.strike - lo.strike)) * 100 * n
        show(f"  call spread f {frac:.2f}", with_overlay(pnl), LOG0, f"trades {n_tr}, spent ${spent:,.0f}, net ${pnl.sum():+,.0f}")


# ---------------- 8. FOMC pre-release straddle
def idea_fomc():
    print("\n== 8. QQQ ATM straddle 10:00 -> 13:55, FOMC days vs other days")
    src = open("engine/experiments/event_straddles.py").read()
    fomc = set(pd.to_datetime(re.findall(r"\d{4}-\d\d-\d\d", src.split("FOMC = ")[1].split('"""')[1])))
    files = {}
    for fn in (data.ROOT / "chain5m" / "QQQ").glob("*.parquet"):
        d, x = pd.Timestamp(fn.stem[:8]), pd.Timestamp(fn.stem[9:17])
        if x > d:
            files.setdefault(d, []).append((x, fn))
    res = []
    for d, xs in files.items():
        x, fn = min(xs)                                         # nearest expiry after the day (no 0DTE)
        c = pd.read_parquet(fn)
        c = c[(c.bid > 0) & (c.ask >= c.bid)].assign(hm=lambda z: z.timestamp.dt.strftime("%H:%M"))
        a, b = c[c.hm == "10:00"], c[c.hm == "13:55"]
        b5 = data.ROOT / "bars5m" / "QQQ" / f"{d:%Y-%m-%d}.parquet"
        if a.empty or b.empty or not b5.exists():
            continue
        spot = pd.read_parquet(b5).close
        s0 = spot[spot.index.strftime("%H:%M") == "09:55"]
        if s0.empty:
            continue
        k = a.strike.iloc[(a.strike - s0.iloc[0]).abs().argmin()]
        ia, ib = a[a.strike == k].set_index("right"), b[b.strike == k].set_index("right")
        if len(ia) < 2 or len(ib) < 2:
            continue
        cost, mid0 = ia.ask.sum(), (ia.bid + ia.ask).sum() / 2
        res.append(dict(d=d, fomc=d in fomc, dte=(x - d).days, long=(ib.bid.sum() - cost) / cost * 100,
                        mid=((ib.bid + ib.ask).sum() / 2 - mid0) / mid0 * 100))
    df = pd.DataFrame(res)
    for nm, g in (("FOMC", df[df.fomc]), ("other", df[~df.fomc]), ("other, same DTE range", df[~df.fomc & df.dte.between(df[df.fomc].dte.min(), df[df.fomc].dte.max())])):
        t = lambda v: v.mean() / v.std() * len(v) ** .5
        print(f"  {nm:22s} n {len(g):4d}  mid {g.mid.mean():+6.2f}% (t {t(g.mid):+.2f})  long ask->bid {g.long.mean():+6.2f}% (t {t(g.long):+.2f}), wins {(g.long > 0).mean() * 100:.0f}%")
    f = df[df.fomc].set_index("d").sort_index()
    for h, a, b in (("2020-22", "2020", "2022"), ("2023+", "2023", "2026")):
        print(f"    FOMC {h}: n {len(f[a:b])} long {f[a:b].long.mean():+.2f}%")


# ---------------- 9. TLT vs QQQ put spread in rate-driven selloffs
def idea_tlt():
    print("\n== 9. TLT vs QQQ put spread when TLT 20d <= -3% and QQQ 20d < 0")
    bt2 = Backtest(dataclasses.replace(Config(), universe=("TLT",)), "2020-03-02")
    TL = bt2.t["TLT"]; St = TL.close.reindex(SESS).ffill()
    sig = ((St / St.shift(20) - 1 <= -0.03) & (S / S.shift(20) - 1 < 0)).fillna(False)
    print(f"  signal days {sig.sum()} of {len(SESS)}")
    for tk, tt, ss in (("QQQ", T, S), ("TLT", TL, St)):
        for dfrac in (0.005, 0.01):
            pnl, held, trades, until = pd.Series(0.0, SESS), [], 0, None
            for d in SESS[sig.values]:
                if until is not None and d < until:
                    continue
                g = tt.surface(d, "P", bt.rate[d]) if d in tt.close.index else None
                if g is None:
                    continue
                g = g[(g.dte >= 20) & (g.dte <= 45) & np.isfinite(g.ask) & (g.ask > 0)]
                if g.empty:
                    continue
                x = g.expiration.iloc[(g.dte - 30).abs().argmin()]; h = g[g.expiration == x]
                lo, hi = h.iloc[(h.strike - ss[d]).abs().argmin()], h.iloc[(h.strike - ss[d] * 0.95).abs().argmin()]
                debit = mid(lo) - mid(hi)
                n = int(dfrac * E0[d] / (debit * 100)) if debit > 0 and lo.strike > hi.strike else 0
                if not n:
                    continue
                if pd.Timestamp(x) > SESS[-1]:                      # expiry past the data end
                    continue
                xe = exp_sess(x); until = xe; trades += 1
                pay = min(max(lo.strike - ss[xe], 0), lo.strike - hi.strike) * 100 * n
                pnl[d] -= debit * 100 * n; pnl[xe] += pay
                held.append((E0[xe] - E0[d], pay - debit * 100 * n))
            h = pd.DataFrame(held, columns=["wheel", "hedge"])
            losing = h[h.wheel < 0]
            show(f"  {tk} put spread debit {dfrac:.1%}", with_overlay(pnl), LOG0,
                 f"trades {trades}, wheel-losing holds {len(losing)}: offset {-losing.hedge.sum() / losing.wheel.sum() * 100 if len(losing) else 0:+.0f}% of the loss, net ${pnl.sum():+,.0f}")


# ---------------- 10. CAD call spread
def bs_call(s, k, t, v, r=0.0):
    if t <= 0 or v <= 0:
        return max(s - k, 0)
    d1 = (log(s / k) + (r + v * v / 2) * t) / (v * sqrt(t)); d2 = d1 - v * sqrt(t)
    N = lambda z: 0.5 * (1 + erf(z / sqrt(2)))
    return s * N(d1) - k * exp(-r * t) * N(d2)


def idea_cad():
    print("\n== 10. CAD/USD call spread hedge, account in CAD (modelled, BS at 1.1 x realized vol)")
    fx = data.fred("DEXCAUS").reindex(SESS).ffill()                    # CAD per USD
    cu = 1 / fx                                                          # USD per CAD (6C)
    rv = np.log(cu).diff().rolling(21).std() * 252 ** .5
    first = pd.Series(SESS, SESS).groupby(SESS.to_period("M")).first()
    e_cad = E0 * fx
    tick, comm = 0.00005 * 100000, 2.5                                   # 1 tick = $5 per contract (100,000 CAD)
    print(f"  corr(QQQ daily, CAD/USD daily) {S.pct_change().corr(cu.pct_change()):+.2f}")
    show("  unhedged, CAD", e_cad, LOG0)
    for h in (0.25, 0.5, 1.0):
        for w in (0.02,):
            pnl, ds = pd.Series(0.0, SESS), list(first)
            for d, nx in zip(ds, ds[1:] + [SESS[-1]]):
                if not np.isfinite(rv[d]) or not np.isfinite(cu[d]):
                    continue
                t = (nx - d).days / 365; s = cu[d]; v = 1.1 * rv[d]
                prem = bs_call(s, s, t, v) - bs_call(s, s * (1 + w), t, v)
                n = int(h * e_cad[d] / 100000)
                cost = (prem * 100000 + 2 * (tick + comm)) * n                 # USD
                pay = min(max(cu[nx] - s, 0), s * w) * 100000 * n - 2 * comm * n * (cu[nx] > s)
                pnl[nx] += (pay - cost) * fx[nx]                           # CAD
            show(f"  6C call spread ATM/+{w:.0%}, notional {h:.2f}x", e_cad + pnl.cumsum(), LOG0, f"net CAD {pnl.sum():+,.0f}")


IDEAS = dict(skew=idea_skew, stagger=idea_stagger, early=idea_early, bwb=idea_bwb, monthly=idea_monthly, mid=idea_mid,
             callspr=idea_callspr, fomc=idea_fomc, tlt=idea_tlt, cad=idea_cad)

if __name__ == "__main__":
    print("frontier: " + "  ".join(f"{L} {s['cagr'] * 100:.2f}/{s['sharpe']:.2f}/{s['max_dd'] * 100:.2f}" for L, s in B.GRID.items()))
    show("base", E0, LOG0)
    for k in sys.argv[1:] or IDEAS:
        IDEAS[k]()
