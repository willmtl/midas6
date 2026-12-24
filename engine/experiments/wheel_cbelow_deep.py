"""Deeper look at batch15 item 16 (call spread under the covered-call strike after a dip, +35%/$ debit t 3.6, n 20).
QQQ call debit spread: long nearest S*(1-a), short nearest S*(1+b), expiry nearest D days, held to expiry (exit at
intrinsic, so no trade is skipped for a missing exit leg). Mid fills, $0.65/contract/side. Entries never overlap (a new
one only after the open one expires). Triggers: 'dip' = the wheel's own call days (down+intra), deeper dips, all days
(placebo pool) and non-dip days.
  beta   excess over a delta-matched QQQ position held to the same expiry, per $ debit.
  grid   a x b x D sensitivity on the dip trigger and on non-dip days.
  over   1% / 2% of equity per trade as debit, booked at expiry, on the base wheel; vs plain wheel leverage at matched DD.
"""
import dataclasses
import sys

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments.wheel_ideas_batch15 import FEE, book, chain, near, tstat
from engine.live.tiebreak import spread, tied


def trades(bt, sess, sig, a=0.02, b=0.0, D=7):
    """Non-overlapping spreads on days where sig is True: per $ debit P&L, delta-matched excess, QQQ move, per-share P&L."""
    q = bt.t["QQQ"]; out = []; busy = sess[0] - pd.Timedelta(days=1)
    for d in sess[sig.reindex(sess, fill_value=False).values]:
        if d <= busy:
            continue
        g = chain(q, bt, d, "C", D, tol=2)
        if g is None:
            continue
        S = q.close[d]; lo, hi = near(g, S * (1 - a)), near(g, S * (1 + b))
        if lo.name >= hi.name:
            continue
        x = lo.expiration; lg = [(1, "C", lo.name, x), (-1, "C", hi.name, x)]
        if x > sess[-1]:   # expiry past the data: not settled
            continue
        deb = book(q, sess, d, lg) + 2 * FEE
        if not deb > 0:
            continue
        ST = q.close[sess[sess.searchsorted(x, "right") - 1]]
        pnl = book(q, sess, x, lg) - deb - 2 * FEE
        dl = lo.delta - hi.delta
        out.append(dict(d=d, x=sess[sess.searchsorted(x, "right") - 1], r=pnl / deb, ex=(pnl - dl * (ST - S)) / deb, qret=ST / S - 1))
        busy = x
    return pd.DataFrame(out).set_index("d") if out else pd.DataFrame(columns=["x", "r", "ex", "qret"])


def row(lab, df):
    era = {k: df.r[m] for k, m in (("20-22", df.index.year <= 2022), ("23+", df.index.year >= 2023))}
    print(f"  {lab:34s} n {len(df):4d} mean {df.r.mean() * 100:+7.2f}% t {tstat(df.r):5.2f} | delta-matched excess {df.ex.mean() * 100:+6.2f}% t {tstat(df.ex):5.2f} | "
          + " ".join(f"{k} {v.mean() * 100:+.1f}% t {tstat(v):.2f}" for k, v in era.items()), flush=True)


def years(df):
    print("      by year: " + " ".join(f"{y} {g.r.mean() * 100:+.1f}%({len(g)})" for y, g in df.groupby(df.index.year)))


def main():
    what = sys.argv[1:] or ["beta", "grid", "over"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    sess = pd.DatetimeIndex(bt.sessions); blk = ~WH.earnings_block(sess)
    run = lambda lev=1.0: WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5,
                                   cap=1e6, puts=blk, fill=0.5, lev=lev)
    e0, log = run()
    st = lambda e: WH.stats(e)
    s = st(e0); print(f"base wheel {s['cagr'] * 100:.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:.2f}", flush=True)
    c = pd.Series(bt.t["QQQ"].close).reindex(sess)
    r1, r3 = c.pct_change(), c.pct_change(3)
    dip = WH.rules(bt, "QQQ")["down+intra"].reindex(sess, fill_value=False).astype(bool)
    allday = pd.Series(True, sess)
    sigs = {"dip (wheel call days)": dip, "dip, day < -1%": r1 < -0.01, "dip, day < -2%": r1 < -0.02,
            "3d < -2%": r3 < -0.02, "3d < -4%": r3 < -0.04, "any day (placebo pool)": allday, "non-dip days": ~dip}
    if "beta" in what:
        print("\n== triggers, a 2% / b 0 / 7d (the item 16 shape without needing a covered call), per $ debit")
        for k, sg in sigs.items():
            df = trades(bt, sess, sg); row(k, df)
            if k.startswith("dip (") or k.startswith("any"):
                years(df)
        rng = np.random.default_rng(0); pl = []
        for _ in range(200):
            m = pd.Series(rng.random(len(sess)) < dip.mean(), sess) & ~dip
            pl.append(trades(bt, sess, m).r.mean())
        d0 = trades(bt, sess, dip).r.mean()
        print(f"  random non-dip days, same frequency, 200 draws: mean {np.mean(pl) * 100:+.2f}% p95 {np.percentile(pl, 95) * 100:+.2f}%, "
              f"dip {d0 * 100:+.2f}%, placebo p {np.mean(np.array(pl) >= d0):.3f}", flush=True)
    if "grid" in what:
        print("\n== grid a (long below S) x b (short above S) x DTE, mean per $ debit (t) | dip vs non-dip")
        for D in (7, 14, 30):
            for a in (0.01, 0.02, 0.03, 0.05):
                cells = []
                for b in (0.0, 0.01, 0.02):
                    x, y = trades(bt, sess, dip, a, b, D), trades(bt, sess, ~dip, a, b, D)
                    cells.append(f"b {b:.2f}: {x.r.mean() * 100:+6.1f}% ({tstat(x.r):4.1f}, n {len(x)}) vs {y.r.mean() * 100:+6.1f}% ({tstat(y.r):4.1f})")
                print(f"  D {D:2d} a {a:.2f} | " + " | ".join(cells), flush=True)
    if "over" in what:
        print("\n== overlay on the base wheel: debit = f x equity per dip trade (a 2% / b 0 / 7d), P&L booked at expiry")
        df = trades(bt, sess, dip); rb = e0.pct_change().fillna(0)
        hdr = f"  {'run':28s} {'CAGR':>6s} {'Shp':>5s} {'DD':>7s} {'20-22':>6s} {'23+':>6s}"
        print(hdr)
        pr = lambda lab, e: print(f"  {lab:28s} {st(e)['cagr'] * 100:6.2f} {st(e)['sharpe']:5.2f} {st(e)['max_dd'] * 100:7.2f} "
                                   f"{st(e)['cagr 2020-22'] * 100:6.2f} {st(e)['cagr 2023+'] * 100:6.2f}", flush=True)
        pr("base", e0); res = {}
        for f in (0.01, 0.02):
            add = df.groupby("x").r.sum().reindex(rb.index, fill_value=0) * f
            res[f] = e = (1 + rb + add).cumprod() * e0.iloc[0]; pr(f"+ dip spreads {f:.0%}", e)
            pl = trades(bt, sess, ~dip); addp = pl.groupby("x").r.sum().reindex(rb.index, fill_value=0) * f
            pr(f"+ non-dip spreads {f:.0%}", (1 + rb + addp).cumprod() * e0.iloc[0])
        levs = {}
        for lev in (1.05, 1.1, 1.15, 1.2, 1.3):
            levs[lev] = run(lev)[0]; pr(f"plain wheel lev {lev}", levs[lev])
        for f, e in res.items():
            dd = st(e)["max_dd"]
            lv = sorted(levs.items(), key=lambda kv: abs(st(kv[1])["max_dd"] - dd))[0]
            print(f"  {f:.0%} overlay DD {dd * 100:.2f}: nearest-DD lev {lv[0]} ({st(lv[1])['max_dd'] * 100:.2f}) CAGR edge "
                  f"{(st(e)['cagr'] - st(lv[1])['cagr']) * 100:+.2f}, Sharpe {st(e)['sharpe']:.2f} vs {st(lv[1])['sharpe']:.2f}")


if __name__ == "__main__":
    main()
