"""CPI short straddle as a defined-risk iron fly (follow-up to wheel_ideas_batch3 evcal / cpi_straddle_why).
At the close before each CPI release sell the nearest QQQ ATM straddle expiring after the release (<= 12 days), buy
it back at the release-day close; bid/ask fills, $0.65/contract/leg. Fly: also buy OTM wings, same expiry, at 1x /
1.5x / 2x the implied move (straddle mid / spot) or fixed 3% / 5% OTM, sold back at the release-day bid.
Max risk per $ of spot = widest wing - net credit (expiry bound). Sleeve: each trade risks a fixed share of equity
(fly) or k x equity in straddle notional (naked), compounded; alone and on top of the final wheel.
  deck-stack exec backend -- python -m engine.experiments.cpi_iron_fly"""
import dataclasses
from pathlib import Path

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

FEE = 0.0065                                            # $0.65 per contract per leg, per share
WINGS = (("im1.0", 1.0), ("im1.5", 1.5), ("im2.0", 2.0), ("f3%", 0.03), ("f5%", 0.05))


def mid(r):
    return (r.bid + r.ask) / 2


def tstat(x):
    x = x.dropna()
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 1 else np.nan


def trades(bt):
    src = Path("engine/experiments/event_straddles.py").read_text()
    ns = {"pd": pd}
    exec(src[src.index("FOMC ="):src.index("ALL_EV")], ns)
    t, sess, out = bt.t["QQQ"], pd.DatetimeIndex(bt.sessions), []
    for ev in ns["EVENTS"]["CPI"]:
        i = sess.searchsorted(ev)
        if i == 0 or i >= len(sess) or sess[i] != ev:
            continue
        d0, d1 = sess[i - 1], sess[i]
        s = {(d, r): t.surface(d, r, bt.rate[d]) for d in (d0, d1) for r in "CP"}
        if any(v is None for v in s.values()):
            continue
        S = s[d0, "C"].spot.iloc[0]
        xs = sorted(set(s[d0, "C"].expiration) & set(s[d0, "P"].expiration))
        near = [x for x in xs if x > ev and (x - d0).days <= 12]
        if not near:
            continue
        x = near[0]
        g = {k: v[v.expiration == x] for k, v in s.items()}
        kn = g[d0, "C"].strike.iloc[(g[d0, "C"].strike - S).abs().argmin()]

        def q(d, r, k):
            v = g[d, r][g[d, r].strike == k]
            if len(v):
                return v.iloc[0]
            # surface drops deep-ITM rows (e.g. 311 put on 2022-09-13): parity from the other right, carry ignored (<= 12d)
            o = g[d, "P" if r == "C" else "C"]
            o = o[o.strike == k]
            if not len(o):
                if d != d1:
                    return None
                # both rights pruned on the release day: intrinsic (wing far ITM/OTM, expiry <= 12d)
                iv = max((c1s - k) if r == "C" else (k - c1s), 0)
                return pd.Series(dict(bid=iv, ask=iv, spot=c1s))
            o = o.iloc[0].copy()
            sh = (o.spot - k) * (1 if r == "P" else -1)
            o.bid, o.ask = max(o.bid - sh, 0), max(o.ask - sh, 0)
            return o
        c1s = s[d1, "C"].spot.iloc[0]
        legs = [q(d, r, kn) for d in (d0, d1) for r in "CP"]
        if any(v is None for v in legs):
            continue
        c0, p0, c1, p1 = legs
        S1 = c1.spot
        credit = c0.bid + p0.bid - 2 * FEE
        short = credit - (c1.ask + p1.ask) - 2 * FEE             # per share
        im = (mid(c0) + mid(p0)) / S
        row = dict(ev=ev, S=S, ret=S1 / S - 1, im=im, short=short / S)
        for name, w in WINGS:
            dist = w * im if name.startswith("im") else w
            kc = g[d0, "C"].strike.iloc[(g[d0, "C"].strike - S * (1 + dist)).abs().argmin()]
            kp = g[d0, "P"].strike.iloc[(g[d0, "P"].strike - S * (1 - dist)).abs().argmin()]
            wc0, wp0, wc1, wp1 = q(d0, "C", kc), q(d0, "P", kp), q(d1, "C", kc), q(d1, "P", kp)
            if any(v is None for v in (wc0, wp0, wc1, wp1)) or kc <= kn or kp >= kn:
                continue
            cost = wc0.ask + wp0.ask + 2 * FEE
            back = wc1.bid + wp1.bid - 2 * FEE
            row[name] = (short - cost + back) / S
            row[name + "_risk"] = (max(kc - kn, kn - kp) - (credit - cost)) / S
        out.append(row)
    return pd.DataFrame(out).sort_values("ev").set_index("ev")


def stats(e):
    s = WH.stats(e)
    return f"CAGR {s['cagr'] * 100:6.2f} Sharpe {s['sharpe']:.2f} DD {s['max_dd'] * 100:6.2f} | " + \
        " ".join(f"{h} {s['cagr ' + h] * 100:6.2f}" for h in WH.HALVES)


def sleeve(idx, r):
    """r: Series of event-day returns on sleeve equity; flat (cash, 0%) otherwise."""
    f = pd.Series(1.0, idx)
    for d, v in r.dropna().items():
        if d in f.index:
            f[d] = 1 + v
    return f.cumprod()


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    df = trades(bt)
    df = df[df.index >= "2020-03-02"]
    print(f"CPI events {len(df)} ({df.index.min().date()}..{df.index.max().date()}), mean implied {df.im.mean() * 100:.2f}% "
          f"mean |QQQ| {df.ret.abs().mean() * 100:.2f}%")
    cols = ["short"] + [n for n, _ in WINGS]
    yrs = sorted(set(df.index.year))
    for c in cols:
        x = df[c].dropna()
        rk = df[c + "_risk"].reindex(x.index) if c != "short" else None
        onrisk = x / rk if rk is not None else None
        print(f"\n== {c}: n {len(x)} mean {x.mean() * 100:+.3f}% of spot median {x.median() * 100:+.3f}% t {tstat(x):+.2f} "
              f"win {(x > 0).mean() * 100:.0f}% worst {x.min() * 100:+.2f}%"
              + (f" | risk {rk.mean() * 100:.2f}% of spot, on risk mean {onrisk.mean() * 100:+.2f}% median {onrisk.median() * 100:+.2f}% "
                 f"worst {onrisk.min() * 100:+.1f}%" if rk is not None else ""))
        print("   halves: " + " ".join(f"{h} n {len(v)} {v.mean() * 100:+.3f}% t {tstat(v):+.2f}" for h, v in
                                       (("2020-22", x[x.index.year <= 2022]), ("2023+", x[x.index.year >= 2023]))))
        print("   years: " + " ".join(f"{y} {x[x.index.year == y].mean() * 100:+.2f}" for y in yrs))
    print("\nWorst 5 straddle events (+ 2022-09-13):")
    ev = list(df.nsmallest(5, "short").index)
    if pd.Timestamp("2022-09-13") in df.index and pd.Timestamp("2022-09-13") not in ev:
        ev.append(pd.Timestamp("2022-09-13"))
    for d in ev:
        x = df.loc[d]
        print(f"  {d.date()} QQQ {x.ret * 100:+.2f}% implied {x.im * 100:.2f}% straddle {x.short * 100:+.2f}% | "
              + " ".join(f"{n} {x.get(n, np.nan) * 100:+.2f}%" for n, _ in WINGS))

    idx = pd.DatetimeIndex(bt.sessions)
    idx = idx[idx >= "2020-03-02"]
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    e, _ = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
    print(f"\nwheel alone            {stats(e)}")
    books = {f"naked x{k}": k * df.short for k in (0.5, 1, 1.5, 2, 3, 4)}
    for n, _ in WINGS:
        for f in (0.01, 0.02, 0.03, 0.05):
            books[f"fly {n} risk {f:.0%}"] = f * df[n] / df[n + "_risk"]
    print("\nStandalone sleeve (cash between events):")
    for k, r in books.items():
        print(f"  {k:22s} {stats(sleeve(idx, r))}")
    print("\nOn the wheel (event-day return k x on wheel equity, compounded):")
    for k, r in books.items():
        print(f"  +{k:21s} {stats(e * sleeve(e.index, r).reindex(e.index).ffill())}")


if __name__ == "__main__":
    main()
