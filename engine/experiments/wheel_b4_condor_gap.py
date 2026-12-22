"""Three option add-ons next to the final QQQ wheel (2020-03 to 2026-12, real EOD QQQ chains, $0.65/contract/leg).
  flat    wheel put sales made while flat (cash) the session after the wheel's bearish call signal (down+intra: below the
          50 EMA with Sortino < 0 and the session closed below its open). Same expiry, held to expiry, per $ of put strike:
          short 0.20 put (the wheel's own strike) vs + long 0.05 put (bull put spread) vs + bear call spread 0.20/0.05
          (iron condor). The call spread alone isolates the call side; non-bearish flat sales are the control.
  rcondor long iron condor ~7 DTE: buy 0.30 put + 0.30 call, sell 0.10 put + 0.10 call (ask in, expiry intrinsic out), on
          quiet days: trailing 5-session range / close and debit / spot both in the bottom quintile (decile) of the prior
          252 sessions. Control: every other day in the same ATM-IV decile.
  gap     CPI days (8:30 release; FOMC is 14:00 so no open gap): open gap beyond the prior close's ATM straddle (nearest
          expiry >= that day, mid / spot) that reverses by 10:30 (10:30 price back on the prior-close side of the open):
          buy a debit spread toward the prior close (long ATM at 10:30, short at the prior-close strike), nearest expiry
          >= next session, sold at that day's close (long at bid, short at ask). Entry modelled: Black-Scholes at the 10:30
          spot with each leg's prior-close IV plus half its prior-close spread (no intraday chains for these expiries).
          Control: the same rule on non-event days.
  deck-stack exec backend -- python -m engine.experiments.wheel_b4_condor_gap [flat] [rcondor] [gap]"""
import dataclasses
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments.wheel_roll_straddle_limit import HALVES, final_wheel, row

FEE = 0.0065                     # $0.65 per contract per leg, per share
CPI = pd.to_datetime(re.search(r'CPI = """(.*?)"""', (Path(__file__).parent / "event_straddles.py").read_text(), re.S).group(1).split())


def halves(df, col, label, dcol="d"):
    for h, a, b in HALVES:
        print(row(f"  {h} {label}", df[(df[dcol] >= a) & (df[dcol] <= b + "-12-31")][col]))


def expiry_spot(bt, E):
    S = bt.t["QQQ"].close
    sess = S.index
    if pd.Timestamp(E) > sess[-1]:                 # expires after the data ends: not settled
        return None
    return S[sess[min(np.searchsorted(sess, E, side="right") - 1, len(sess) - 1)]]


def near(g, delta):
    return g.iloc[(g.delta.abs() - delta).abs().argmin()]


def flat_test(bt, log):
    t = bt.t["QQQ"]
    sig = WH.rules(bt, "QQQ")["down+intra"]
    sess = pd.DatetimeIndex(bt.sessions)
    held, rows = False, []
    for l in log:
        if l[1] == "assigned":
            held = True
        elif l[1] in ("called away", "sold"):
            held = False
        if l[1] != "sold P" or held:
            continue
        f, k, bid, E = l[0], l[2], l[3], pd.Timestamp(l[4])
        prev = sess[sess.get_loc(f) - 1]
        p, c = t.surface(f, "P", bt.rate[f]), t.surface(f, "C", bt.rate[f])
        if p is None or c is None:
            continue
        p, c = p[(p.expiration == E) & (p.bid > 0)], c[(c.expiration == E) & (c.bid > 0)]
        if p.empty or c.empty:
            continue
        se = expiry_spot(bt, E)
        if se is None:
            continue
        lp = near(p[p.strike < k], 0.05) if (p.strike < k).any() else None
        sc = near(c, 0.20)
        lc = c[c.strike > sc.strike]
        lc = near(lc, 0.05) if len(lc) else None
        if lp is None or lc is None:
            continue
        put = bid - max(k - se, 0) - FEE
        wing = max(lp.strike - se, 0) - lp.ask - FEE
        call = sc.bid - max(se - sc.strike, 0) - FEE - lc.ask + max(se - lc.strike, 0) - FEE
        rows.append(dict(d=f, bear=bool(sig.get(prev, False)), put=put / k, bps=(put + wing) / k, call=call / k, ic=(put + wing + call) / k,
                         callw=(lc.strike - sc.strike) / k, putw=(k - lp.strike) / k))
    df = pd.DataFrame(rows)
    print(f"\n== flat put sales: {len(df)}, after the bearish signal {df.bear.sum()}; mean widths: put spread {df.putw.mean() * 100:.2f}% "
          f"call spread {df.callw.mean() * 100:.2f}% of strike")
    for name, g in (("bearish", df[df.bear]), ("not bearish", df[~df.bear])):
        print(f"-- {name} (per $ of put strike, per trade)")
        for col, lab in (("put", "short put (wheel)"), ("bps", "bull put spread"), ("ic", "iron condor"), ("call", "call spread alone")):
            print(row(f"  {lab}", g[col]), f"sum {g[col].sum() * 100:6.2f}%")
        halves(g, "call", "call spread")
        d = g.ic - g.put
        print(row("  iron condor - short put", d))
    return df


def legs(g, S, d_long, d_short, right):
    a, b = near(g, d_long), near(g, d_short)
    if right == "P" and b.strike >= a.strike or right == "C" and b.strike <= a.strike:
        return None
    return a, b


def rcondor_test(bt):
    t, b = bt.t["QQQ"], bt.t["QQQ"].bars
    rng5 = (b.high.rolling(5).max() - b.low.rolling(5).min()) / b.close
    rows = []
    for d in [d for d in bt.sessions if d in t.chain]:
        p, c = t.surface(d, "P", bt.rate[d]), t.surface(d, "C", bt.rate[d])
        if p is None or c is None:
            continue
        exps = sorted(set(p.dte[p.dte >= 4]) & set(c.dte[c.dte >= 4]))
        if not exps:
            continue
        dte = min(exps, key=lambda x: abs(x - 7))
        if abs(dte - 7) > 3:
            continue
        pp, cc = p[(p.dte == dte) & (p.ask > 0)], c[(c.dte == dte) & (c.ask > 0)]
        lp, lc = legs(pp, 0, 0.30, 0.10, "P"), legs(cc, 0, 0.30, 0.10, "C")
        if lp is None or lc is None:
            continue
        S, E = t.close[d], lp[0].expiration
        se = expiry_spot(bt, E)
        if se is None:
            continue
        debit = lp[0].ask - lp[1].bid + lc[0].ask - lc[1].bid
        if debit <= 0:
            continue
        pay = max(lp[0].strike - se, 0) - max(lp[1].strike - se, 0) + max(se - lc[0].strike, 0) - max(se - lc[1].strike, 0)
        atm = pp.iloc[(pp.strike - S).abs().argmin()].iv
        rows.append(dict(d=d, E=E, ret=(pay - debit - 4 * FEE) / debit, deb=debit / S, iv=atm, rng=rng5.get(d, np.nan),
                         width=(lp[0].strike - lp[1].strike + lc[1].strike - lc[0].strike) / 2 / S))
    df = pd.DataFrame(rows).set_index("d")
    rank = lambda s: s.rolling(253, min_periods=120).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)
    df["rr"], df["dr"] = rank(df.rng), rank(df.deb)
    df = df.dropna(subset=["rr", "dr"]).reset_index()
    df["ivd"] = pd.qcut(df.iv, 10, labels=False, duplicates="drop")
    print(f"\n== reverse iron condor ~7 DTE: {len(df)} days, mean debit {df.deb.mean() * 100:.2f}% of spot, mean wing width {df.width.mean() * 100:.2f}%")
    print(row("  all days", df.ret))
    for name, th in (("quintile", 0.2), ("decile", 0.1)):
        q = (df.rr <= th) & (df.dr <= th)
        g = df[q]
        ctrl = np.average([df[~q & (df.ivd == v)].ret.mean() for v in g.ivd], weights=None) if len(g) else np.nan
        once = g.loc[g.E.ne(g.E.shift())]                   # first entry per expiry: no overlapping trades
        print(f"-- quiet = bottom {name} on both: {len(g)} days, {len(once)} expiries")
        print(row("  quiet, every day", g.ret)); print(row("  quiet, one per expiry", once.ret))
        print(f"  IV-matched control mean {ctrl * 100:.2f}%  (quiet mean IV {g.iv.mean():.3f} vs all {df.iv.mean():.3f})")
        halves(once, "ret", "one per expiry")
    return df


def gap_test(bt):
    t, b = bt.t["QQQ"], bt.t["QQQ"].bars
    sess = [d for d in bt.sessions if d in t.chain]
    rows = []
    for i in range(1, len(sess)):
        d0, d = sess[i - 1], sess[i]
        fn = data.ROOT / "bars5m" / "QQQ" / f"{d:%Y-%m-%d}.parquet"
        if not fn.exists() or d not in b.index or d0 not in b.index:
            continue
        p0, c0 = t.surface(d0, "P", bt.rate[d0]), t.surface(d0, "C", bt.rate[d0])
        if p0 is None or c0 is None:
            continue
        S0 = t.close[d0]
        e0 = p0.expiration[p0.expiration >= d]
        if e0.empty:
            continue
        E0 = e0.min()
        pp, cc = p0[p0.expiration == E0], c0[c0.expiration == E0]
        k = pp.strike.iloc[(pp.strike - S0).abs().argmin()]
        if k not in set(cc.strike):
            continue
        rp, rc = pp[pp.strike == k].iloc[0], cc[cc.strike == k].iloc[0]
        move = (rp.bid + rp.ask + rc.bid + rc.ask) / 2 / S0
        m5 = pd.read_parquet(fn)
        if len(m5) < 13:
            continue
        o = m5.open.iloc[0]
        gap = o / S0 - 1
        if abs(gap) <= move:
            continue
        at = m5[m5.index.strftime("%H:%M") == "10:25"]
        if at.empty:
            continue
        s1 = at.close.iloc[0]
        up = gap > 0
        rev = s1 < o if up else s1 > o
        right = "P" if up else "C"
        ch = t.surface(d0, right, bt.rate[d0])
        ex = ch.expiration[ch.expiration > d]
        if ex.empty:
            continue
        E = ex.min()
        g = ch[(ch.expiration == E) & (ch.bid > 0)].set_index("strike")
        kl = g.index[np.abs(g.index - s1).argmin()]
        ks = g.index[np.abs(g.index - S0).argmin()]
        if ks == kl:
            ks = g.index[g.index < kl].max() if up else g.index[g.index > kl].min()
        if not np.isfinite(ks) or (up and ks >= kl) or (not up and ks <= kl):
            continue
        T = ((E + pd.Timedelta(hours=16)) - (d + pd.Timedelta(hours=10, minutes=30))).total_seconds() / vol.YEAR_SECONDS
        r = bt.rate[d0]
        price = lambda kk: float(vol.bs_price(s1, kk, T, g.loc[kk].iv, right, r))
        hs = lambda kk: (g.loc[kk].ask - g.loc[kk].bid) / 2
        debit = price(kl) + hs(kl) - (price(ks) - hs(ks))
        ql, qs = t.quote(d, right, kl, E), t.quote(d, right, ks, E)
        if ql is None or qs is None or not debit > 0:
            continue
        out = ql[0] - qs[1]
        rows.append(dict(d=d, cpi=d in set(CPI), rev=rev, up=up, gap=gap, move=move, debit=debit,
                         ret=(out - debit - 4 * FEE) / debit, und=(t.close[d] / s1 - 1) * (-1 if up else 1)))
    df = pd.DataFrame(rows)
    print(f"\n== gaps beyond the prior ATM straddle: {len(df)} days ({df.cpi.sum()} CPI); mean debit {(df.debit).mean():.2f}")
    for name, g in (("CPI", df[df.cpi]), ("ordinary", df[~df.cpi])):
        for rv in (True, False):
            h = g[g.rev == rv]
            print(row(f"  {name} {'reversing' if rv else 'not reversing'} spread", h.ret), f"| QQQ 10:30->close toward prior close {h.und.mean() * 100:+.2f}%")
        halves(g[g.rev], "ret", f"{name} reversing")
    return df


def main():
    what = sys.argv[1:] or ["flat", "rcondor", "gap"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    if "flat" in what:
        flat_test(bt, final_wheel(bt))
    if "rcondor" in what:
        rcondor_test(bt)
    if "gap" in what:
        gap_test(bt)


if __name__ == "__main__":
    main()
