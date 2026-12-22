"""Ten add-ons to the final QQQ wheel (batch 8), on the batch-6 harness (7d 0.20 puts, 0.50 calls on down+intra, +roll,
exp_same, mega-cap earnings skip, tie rule, mid fills), 2020-03 to 2026-12. Fees $0.65/contract where noted.
  1 match    +roll: the new put's delta set so its dollar delta equals the closed put's (cap 0.50), vs reset to 0.20;
             logs how much dollar delta the reset drops / the match keeps.
  2 bw       buy-write (buy QQQ, sell the call at the put's strike/expiry) vs the short put, per base put sale: parity
             residual after interest, ex-dividends inside the life, stock spread + commission, call early exercise.
  3 early    deep-ITM flag: time value (mid - intrinsic) <= carry on the strike to expiry (+ slack); hold (base) vs
             forced early assignment vs buying the put back; how often the flagged put ends assigned anyway.
  4 flex     European (FLEX) vs American value of the same put: early-exercise premium (CRR, surface IV) vs listed half
             spread, at sale and on flagged deep-ITM days.
  6 fomc     QQQ reverses its statement move (14:00) during the press conference: at 15:00 buy a vertical (ATM / 2%)
             in the new direction, close 15:55. QQQ 5-min NBBO, nearest cached expiry; non-FOMC days = placebo.
  7 biddelta 0.20 put chosen by bid-IV delta vs mid-IV delta on each base sale's chain: how often the strike changes,
             premium and held-to-expiry P&L at the bid.
  8 jade     bear call spread on put days only when put credit + call spread credit >= width (no upside risk), held to
             expiry, sized as the put, overlay on the wheel.
  9 cal3     buy 7d + 21d put, sell 2x 14d put, same ATM strike, when 14d IV is rich vs the 7d/21d mean; close the day
             before the 7d expiry. Mid and natural fills, 4 x $0.65 x 2.
Not run: 5 (no 1DTE intraday quotes cached, ThetaData terminal down), 10 (XND hedge tested 2026-12-16, xnd_xsp).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_ideas_batch8b.py [match bw early ...]"""
import dataclasses
import os
import re
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from engine import data, vol
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments import wheel_ideas_batch6 as B6
FOMC = re.search(r'FOMC = """(.*?)"""', (Path(__file__).parent / 'event_straddles.py').read_text(), re.S).group(1)
from engine.experiments.intraday import frame
from engine.live.tiebreak import spread, tied

FEE = 0.65
mid = B6.mid
tstat = B6.tstat
SRC = B6.SRC
REP = [
    ("xp = rt = False; rx = None", "xp = rt = False; rx = None; rdd = 0"),
    ('''rx = short["expiration"]; short = None; log.append((d, "rolled"))''',
     '''rx = short["expiration"]; rdd = abs(q.delta) * short["n"] * 100 * S[d]; short = None; log.append((d, "rolled"))'''),
    ("dl = (roll_pd if roll_pd and rx is not None else",
     "dl = (min(max(rdd / (lev * cash), 0.10), MATCH) if MATCH and rx is not None else roll_pd if roll_pd and rx is not None else"),
    ('''lastP = None if right == "P" else lastP''',
     '''lastP = None if right == "P" else lastP
                        if rx is not None and right == "P":
                            RLOG.append((rdd, abs(row.delta) * n * 100 * S[f], cash))'''),
    ('''        if short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:   # no fills on a split day''',
     '''        if EA and short and short["right"] == "P" and d < short["exp_s"] and S[d] < short["strike"] and "k2" not in short:
            q = quote(t, bt, d, short)
            if q is not None and mid(q) - (short["strike"] - S[d]) <= short["strike"] * bt.rate.get(d, 0) * (short["exp_s"] - d).days / 365 + EAX * S[d]:
                EALOG.append((d, short["exp_s"], short["strike"], short["n"], mid(q) - (short["strike"] - S[d])))
                if EA == "assign":
                    cash -= short["strike"] * 100 * short["n"]; sh += 100 * short["n"]; basis = badj = short["strike"] - short["bid"]
                    short = None; log.append((d, "early assigned"))
                elif EA == "buyback":
                    cash -= (q.ask - fill * (q.ask - q.bid)) * 100 * short["n"]; short = None; log.append((d, "bought deep"))
        if short is None and i + 1 < len(sess) and sess[i + 1] not in t.splits:   # no fills on a split day'''),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
RLOG, EALOG = [], []
FLAGS = dict(MATCH=None, EA=None, EAX=0.0)


def run(bt, name, **kw):
    RLOG.clear(); EALOG.clear()
    return B6.run(bt, name, **(FLAGS | kw))


def fmt(e):
    s = WH.stats(e)
    return f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}  (20-22 {s['cagr 2020-22'] * 100:5.2f}, 23+ {s['cagr 2023+'] * 100:5.2f})"


def sales(log):
    return [x for x in log if len(x) == 5 and x[1] == "sold P"]


def row_at(t, bt, d, right, k, exp):
    s = t.surface(d, right, bt.rate[d])
    m = s[(s.strike == k) & (s.expiration == exp)] if s is not None else []
    return m.iloc[0] if len(m) else None


def exp_session(sess, exp):
    k = np.searchsorted(sess, pd.Timestamp(exp), side="right") - 1
    return sess[min(k, len(sess) - 1)]


# ---------------------------------------------------------------- 1 delta-matched roll

def match_test(bt, e0):
    print("\n== 1 delta-matched roll vs reset to 0.20")
    run(bt, "base (reset to 0.20)", quiet=True)
    r = pd.DataFrame(RLOG, columns=["old", "new", "cash"])
    print(f"  base: {len(r)} rolls; closed put $delta {r.old.mean() / r.cash.mean() * 100:.1f}% of cash, new {r.new.mean() / r.cash.mean() * 100:.1f}%;"
          f" reset keeps {np.median(r.new / r.old) * 100:.0f}% of the closed $delta (median), drops {(r.old - r.new).mean():,.0f} $delta per roll")
    for cap in (0.30, 0.40, 0.50):
        run(bt, f"match closed $delta, cap {cap:.2f}", MATCH=cap)
        r = pd.DataFrame(RLOG, columns=["old", "new", "cash"])
        print(f"    new/closed $delta median {np.median(r.new / r.old) * 100:.0f}%")


# ---------------------------------------------------------------- 2 buy-write vs short put

def bw_test(bt, log):
    print("\n== 2 buy-write (buy QQQ + sell call, put's strike/expiry) minus short put, per base sale, % of strike")
    t, sess = bt.t["QQQ"], bt.sessions
    dv = data.dividends("QQQ"); dv = dv.assign(ex=pd.to_datetime(dv.ex_dividend_date)).set_index("ex").cash_amount.sort_index()
    out = []
    for f, _, k, _, exp in sales(log):
        p, c = row_at(t, bt, f, "P", k, exp), row_at(t, bt, f, "C", k, exp)
        if p is None or c is None:
            continue
        S, T, r = t.close[f], (pd.Timestamp(exp) - f).days / 365, bt.rate[f]
        D = dv[(dv.index > f) & (dv.index <= pd.Timestamp(exp))]
        lost = 0.0                                   # ITM call likely exercised the day before ex-div: dividend lost
        for x, amt in D.items():
            dprev = sess[max(np.searchsorted(sess, x) - 1, 0)]
            q = row_at(t, bt, dprev, "C", k, exp)
            if q is not None and t.close[dprev] > k and mid(q) - (t.close[dprev] - k) < amt:
                lost += amt
        res = lambda C, P, Sb: ((C - P - Sb) * (1 + r * T) + k + D.sum() - lost) / k
        out.append(dict(d=f, mid=res(mid(c), mid(p), S), nat=res(c.bid, p.bid, S + 0.01) - 0.005 / k,
                        div=D.sum() / k, lost=lost / k, n_div=len(D)))
    df = pd.DataFrame(out).set_index("d")
    print(f"  {len(df)} sales; ex-div inside {int((df.n_div > 0).sum())}, call exercised early (div lost) {int((df.lost > 0).sum())}")
    for col, lab in (("mid", "both legs at mid"), ("nat", "call and put at bid, stock at ask + $0.005/sh")):
        x = df[col]
        print(f"  {lab:52s} mean {x.mean() * 1e4:+.2f} bp of strike/trade (t {tstat(x):.2f}), x{len(x) / 6.8:.0f}/yr = {x.mean() * len(x) / 6.8 * 100:+.2f}%/yr;"
              f" 20-22 {x[:'2022'].mean() * 1e4:+.2f}, 23+ {x['2023':].mean() * 1e4:+.2f}")
    return df


# ---------------------------------------------------------------- 3 early-assignment flag / 4 FLEX

def crr_put(S, K, T, s, r, n=200):
    dt = T / n; u = np.exp(s * np.sqrt(dt)); dn = 1 / u; p = (np.exp(r * dt) - dn) / (u - dn); disc = np.exp(-r * dt)
    v = np.maximum(K - S * u ** np.arange(n, -n - 1, -2), 0)
    for j in range(n, 0, -1):
        v = np.maximum(disc * (p * v[:-1] + (1 - p) * v[1:]), K - S * u ** np.arange(j - 1, -j, -2))
    return v[0]


def early_test(bt, e0, log):
    print("\n== 3 deep-ITM early-assignment flag (time value <= carry on strike to expiry + slack x spot)")
    t, sess = bt.t["QQQ"], bt.sessions
    for x in (0.0, 0.001, 0.002):
        run(bt, f"flag only (hold), slack {x * 100:.1f}%", EA="flag", EAX=x, quiet=True)
        ea = pd.DataFrame(EALOG, columns=["d", "x", "k", "n", "tv"]).drop_duplicates(["x", "k"])
        if not len(ea):
            print(f"  slack {x * 100:.1f}%: no flags"); continue
        ea = ea[ea.x.isin(set(sess))]   # expiry on a holiday / past data end: not a session
        ea["left"] = [sess.index(b) - sess.index(a) for a, b in zip(ea.d, ea.x)]
        ea["itm_exp"] = [t.close[b] < k for b, k in zip(ea.x, ea.k)]
        print(f"  slack {x * 100:.1f}%: {len(ea)} flagged puts of {len(sales(log))} sales, sessions left median {ea.left.median():.0f} "
              f"(max {ea.left.max()}), ended ITM at expiry {ea.itm_exp.mean() * 100:.0f}%")
        run(bt, f"  forced early assignment, slack {x * 100:.1f}%", EA="assign", EAX=x)
        run(bt, f"  buy back the flagged put, slack {x * 100:.1f}%", EA="buyback", EAX=x)
    return ea


def flex_test(bt, log):
    print("\n== 4 European (FLEX) vs American put: early-exercise premium, $ per contract")
    t = bt.t["QQQ"]; rows = []
    for f, _, k, _, exp in sales(log):
        p = row_at(t, bt, f, "P", k, exp)
        if p is None or not np.isfinite(p.iv):
            continue
        S, r = t.close[f], bt.rate[f]
        eep = crr_put(S, k, p["T"], p.iv, r) - vol.bs_price(S, k, p["T"], p.iv, "P", r)
        rows.append(dict(eep=100 * eep, half=50 * (p.ask - p.bid), prem=100 * mid(p)))
    df = pd.DataFrame(rows)
    print(f"  at sale (0.20 delta, 7d): EEP mean ${df.eep.mean():.3f} (p90 ${df.eep.quantile(.9):.3f}) vs half spread ${df.half.mean():.2f},"
          f" premium ${df.prem.mean():.0f}; EEP = {df.eep.sum() / df.prem.sum() * 100:.2f}% of premium")
    run(bt, "flag pass", EA="flag", EAX=0.002, quiet=True)
    dd = []
    for d, x, k, n, tv in pd.DataFrame(EALOG).drop_duplicates([1, 2]).itertuples(index=False):
        g = t.surface(d, "P", bt.rate[d]); g = g[(g.strike == k)]
        if not len(g):
            continue
        g = g.iloc[(g.expiration - x).abs().argmin()]
        s = np.nan_to_num(g.iv, nan=0.3); S, r = t.close[d], bt.rate[d]
        dd.append(100 * (crr_put(S, k, g["T"], s, r) - vol.bs_price(S, k, g["T"], s, "P", r)))
    if dd:
        print(f"  flagged deep-ITM days ({len(dd)}): EEP mean ${np.mean(dd):.2f}/contract (max ${np.max(dd):.2f})")


# ---------------------------------------------------------------- 6 FOMC press-conference reversal

def fomc_test(bt):
    print("\n== 6 FOMC press-conference reversal: 15:00 vertical (ATM / 2% away) in the new direction, out 15:55")
    root = os.path.join(data.ROOT, "chain5m", "QQQ"); fo = set(pd.to_datetime(FOMC.split()))
    days = {}
    for fn in os.listdir(root):
        a, b = fn.split(".")[0].split("_"); a, b = pd.Timestamp(a), pd.Timestamp(b)
        if b > a and (a not in days or b < days[a]):
            days[a] = b
    out = []
    for d, x in sorted(days.items()):
        g = frame("QQQ", d, x)
        if g is None:
            continue
        s = g.groupby("t").S.first()
        if not all(m in s.index for m in ("13:55", "14:25", "15:00", "15:55")):
            continue
        init, back = s["14:25"] / s["13:55"] - 1, s["15:00"] / s["14:25"] - 1
        sg = -np.sign(init)                                 # trade direction = against the statement move
        at = lambda m: g[g.t == m].set_index("strike")
        e, z = at("15:00"), at("15:55")
        k1 = e.index[np.abs(e.index - s["15:00"]).argmin()]; k2 = e.index[np.abs(e.index - s["15:00"] * (1 + 0.02 * sg)).argmin()]
        if k1 == k2 or k1 not in z.index or k2 not in z.index:
            continue
        b_, a_ = ("Cb", "Ca") if sg > 0 else ("Pb", "Pa")
        deb_n, deb_m = e[a_][k1] - e[b_][k2], (e[a_][k1] + e[b_][k1] - e[a_][k2] - e[b_][k2]) / 2
        val_n, val_m = z[b_][k1] - z[a_][k2], (z[a_][k1] + z[b_][k1] - z[a_][k2] - z[b_][k2]) / 2
        if deb_n <= 0 or deb_m <= 0:
            continue
        out.append(dict(d=d, fomc=d in fo, init=init, back=back, rev=np.sign(back) == sg and abs(back) >= 0.5 * abs(init),
                        mv=sg * (s["15:55"] / s["15:00"] - 1), nat=(val_n - deb_n - 4 * FEE / 100) / (deb_n + 2 * FEE / 100),
                        mid=(val_m - deb_m - 4 * FEE / 100) / (deb_m + 2 * FEE / 100)))
    df = pd.DataFrame(out).set_index("d")
    big = df.init.abs() >= df.init.abs().quantile(0.75)
    for lab, m in (("FOMC, reversal >= 50% of the statement move", df.fomc & df.rev), ("FOMC, no reversal (same trade)", df.fomc & ~df.rev),
                   ("placebo non-FOMC, reversal, |13:55-14:25| top quartile", ~df.fomc & df.rev & big)):
        x = df[m]
        if len(x):
            print(f"  {lab:56s} n {len(x):4d}  QQQ move in trade dir {x.mv.mean() * 100:+.3f}% (t {tstat(x.mv):.2f})  spread ret mid {x.mid.mean() * 100:+.1f}% "
                  f"(t {tstat(x.mid):.2f}) natural {x.nat.mean() * 100:+.1f}% (t {tstat(x.nat):.2f}) win {(x.nat > 0).mean() * 100:.0f}%")
    x = df[df.fomc]
    print(f"  FOMC days with quotes {len(x)}; statement move |13:55-14:25| mean {x.init.abs().mean() * 100:.2f}% vs other days {df[~df.fomc].init.abs().mean() * 100:.2f}%")


# ---------------------------------------------------------------- 7 bid delta vs mid delta

def biddelta_test(bt, log):
    print("\n== 7 0.20 put by bid-IV delta vs mid-IV delta, same chain (base sale days)")
    t, sess = bt.t["QQQ"], bt.sessions; out = []
    for f, _, k, _, exp in sales(log):
        if pd.Timestamp(exp) > pd.Timestamp(sess[-1]):   # expiry past the data end: no settlement close
            continue
        g = t.surface(f, "P", bt.rate[f]); g = g[(g.expiration == exp) & (g.bid > 0)].copy()
        S, r = t.close[f], bt.rate[f]
        g["bd"] = vol.bs_delta(S, g.strike, g["T"], vol.implied_vol(g.bid, S, g.strike, g["T"], "P", r), "P", r)
        g = g[np.isfinite(g.delta) & np.isfinite(g.bd)]
        if len(g) < 3:
            continue
        a, b = g.loc[(g.delta.abs() - 0.2).abs().idxmin()], g.loc[(g.bd.abs() - 0.2).abs().idxmin()]
        ST = t.close[exp_session(sess, exp)]
        pnl = lambda o: (o.bid - max(o.strike - ST, 0)) / o.strike
        out.append(dict(d=f, chg=a.strike != b.strike, dk=(b.strike - a.strike) / S, prem=(b.bid - a.bid) / S, pa=pnl(a), pb=pnl(b),
                        bd_of_mid=abs(a.bd)))
    df = pd.DataFrame(out).set_index("d")
    print(f"  {len(df)} sales; strike differs {df.chg.mean() * 100:.0f}%; when it does, bid pick {df.dk[df.chg].mean() * 100:+.2f}% of spot away"
          f" (premium {df.prem[df.chg].mean() * 1e4:+.1f} bp); mid-delta 0.20 put has bid delta {df.bd_of_mid.mean():.3f}")
    x = df.pb - df.pa
    print(f"  held to expiry at the bid, bid pick minus mid pick: {x.mean() * 1e4:+.2f} bp of strike/trade (t {tstat(x):.2f}), only changed trades {x[df.chg].mean() * 1e4:+.2f} bp")


# ---------------------------------------------------------------- 8 jade lizard, credit >= width

def jade_test(bt, e0, log):
    print("\n== 8 jade lizard: bear call spread only when put + call spread credit >= width; held to expiry; overlay")
    t, sess = bt.t["QQQ"], bt.sessions
    for D in (0.15, 0.20, 0.30):
        for w in (1, 2, 3):
            pnl, n_ok, n_all = {}, 0, 0
            for f, _, k, _, exp in sales(log):
                if pd.Timestamp(exp) > pd.Timestamp(sess[-1]):   # expiry past the data end
                    continue
                p = row_at(t, bt, f, "P", k, exp); g = t.surface(f, "C", bt.rate[f])
                if p is None or g is None:
                    continue
                g = g[(g.expiration == exp) & (g.bid > 0)].set_index("strike")
                if not len(g):
                    continue
                kc = g.index[(g.delta - D).abs().argmin()]
                if kc + w not in g.index:
                    continue
                n_all += 1; cs = mid(g.loc[kc]) - mid(g.loc[kc + w])
                if mid(p) + cs < w:
                    continue
                n_ok += 1; n = int(e0[f] // (k * 100)); x = exp_session(sess, exp)
                pnl[x] = pnl.get(x, 0) + n * (100 * (cs - min(max(t.close[x] - kc, 0), w)) - 2 * FEE)
            if not pnl:
                print(f"  call {D:.2f} width ${w}: never qualifies ({n_all} sales)"); continue
            ov = e0 + pd.Series(pnl).reindex(e0.index, fill_value=0).cumsum()
            print(f"  call {D:.2f} width ${w}: qualifies {n_ok}/{n_all}, total ${sum(pnl.values()):+,.0f}  {fmt(ov)}")


# ---------------------------------------------------------------- 9 three-expiry put calendar

def cal3_test(bt, e0):
    print("\n== 9 three-expiry put calendar: +7d +21d -2x14d ATM put; gap = 14d IV - mean(7d, 21d IV)")
    t, sess = bt.t["QQQ"], bt.sessions; out, i = [], 0
    while i < len(sess) - 1:
        d = sess[i]; s7, s14, s21 = (B6.legs(t, bt, d, x, 2) for x in (7, 14, 21))
        if s7 is None or s14 is None or s21 is None:
            i += 1; continue
        p7, p14, p21 = s7[0], s14[0], s21[0]
        ks = p7.index.intersection(p14.index).intersection(p21.index)
        k = np.searchsorted(sess, p7.expiration.iloc[0], side="right") - 2      # day before the 7d expiry
        if not len(ks) or k <= i or pd.Timestamp(p7.expiration.iloc[0]) > pd.Timestamp(sess[-1]):   # expiry past the data end
            i += 1; continue
        K = ks[np.abs(ks - t.close[d]).argmin()]; x = sess[k]
        a, b, c = p7.loc[K], p14.loc[K], p21.loc[K]
        q = [t.quote(x, "P", K, o.expiration) for o in (a, b, c)]
        if any(v is None for v in q) or not all(np.isfinite([a.iv, b.iv, c.iv])):
            i += 1; continue
        qm = [(v[0] + v[1]) / 2 for v in q]
        cr_m, cr_n = 2 * mid(b) - mid(a) - mid(c), 2 * b.bid - a.ask - c.ask              # entry credit
        ex_m, ex_n = qm[0] + qm[2] - 2 * qm[1], q[0][0] + q[2][0] - 2 * q[1][1]            # exit value of the package
        out.append(dict(d=d, x=x, S=t.close[d], gap=b.iv - (a.iv + c.iv) / 2, m=(cr_m + ex_m) - 8 * FEE / 100, n=(cr_n + ex_n) - 8 * FEE / 100))
        i = k + 1
    df = pd.DataFrame(out).set_index("d")
    df["z"] = (df.gap - df.gap.rolling(52, min_periods=20).mean().shift()) / df.gap.rolling(52, min_periods=20).std().shift()
    for lab, m in (("all", df.z.notna()), ("gap z > 0", df.z > 0), ("gap z > 1", df.z > 1), ("gap > 0 (14d over 7d/21d mean)", df.gap > 0)):
        x = df[m]
        print(f"  {lab:34s} n {len(x):3d}  P&L/spot mid {(x.m / x.S).mean() * 1e4:+.2f} bp (t {tstat(x.m / x.S):.2f})  natural {(x.n / x.S).mean() * 1e4:+.2f} bp (t {tstat(x.n / x.S):.2f})")
    for f_ in (0.5, 1.0):
        for lab, m in (("gap z > 1", df.z > 1), ("gap > 0", df.gap > 0)):
            x = df[m]; n = (f_ * e0.reindex(x.index).values / (x.S.values * 100)).astype(int)
            ov = e0 + pd.Series(n * 100 * x.m.values, x.x.values).groupby(level=0).sum().reindex(e0.index, fill_value=0).cumsum()
            print(f"  overlay {lab}, {f_:.1f}x equity notional, mid: {fmt(ov)}")


def main():
    what = sys.argv[1:] or ["match", "bw", "early", "flex", "fomc", "biddelta", "jade", "cal3"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    B6.PICK = WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    B6.BLK = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    WH.__dict__.update(choose6=B6.choose, wsel=B6.wsel, xcs=B6.xcs, hedge=B6.hedge, hval=B6.hval, hexit=B6.hexit, mid=mid,
                       RLOG=RLOG, EALOG=EALOG, **B6.FLAGS, **FLAGS)
    exec(SRC, WH.__dict__)
    print(f"{'run':36s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s} {'2022':>6s} {'2024':>6s}")
    e0, log = run(bt, "base")
    for w in what:
        dict(match=lambda: match_test(bt, e0), bw=lambda: bw_test(bt, log), early=lambda: early_test(bt, e0, log),
             flex=lambda: flex_test(bt, log), fomc=lambda: fomc_test(bt), biddelta=lambda: biddelta_test(bt, log),
             jade=lambda: jade_test(bt, e0, log), cal3=lambda: cal3_test(bt, e0))[w]()


if __name__ == "__main__":
    main()
