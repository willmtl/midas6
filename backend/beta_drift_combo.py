"""Beta drift states (beta_drift.monitor, vs SPY) used inside existing books instead of as entries:
A) Mag 7 momentum (top 2 by 126d, monthly, QQQ > 200d): skip or drop names by state, 2013+.
B) Crash-bounce swing trades on the ST list (+20 / 21d / no stop, as in mix.py): filter entries by state, or keep holding past day 21 while the state holds."""
import numpy as np, pandas as pd, yfinance as yf
from beta_drift import monitor
from exits import bracket, days
from mag7 import M7, P, Q, R, mom, run, stats
from swing_scanner import ST, scan

NAME = {0: "WARMUP", 1: "STABLE", 2: "BETA UP", 3: "BETA DOWN", 4: "DECOUPLING"}
U = sorted({t.replace(".", "-") for t in ST} | set(M7))
px = yf.download(U + ["SPY"], start="2009-01-01", progress=False, auto_adjust=True, group_by="ticker")
spy = px["SPY"].Close
STATE = {t: monitor(px[t].Close.dropna(), spy.reindex(px[t].Close.dropna().index))[2] for t in U}

S7 = pd.DataFrame({t: STATE[t] for t in M7}).reindex(P.index).fillna(0)   # no state yet == WARMUP (NaN passed every "only" arm)
sw = Q > Q.rolling(200).mean()
print("A) Mag 7 momentum top 2 + QQQ switch, 2013+: CAGR / DD / Sharpe")
print(f"{'base':44} {stats(run(mom(P, sw=sw)))}")
for lab, bad in (("skip DECOUPLING at rebalance", {4}), ("skip BETA DOWN", {3}), ("skip BETA DOWN + DECOUPLING", {3, 4}),
                 ("only BETA UP / STABLE", {0, 3, 4}), ("only BETA UP", {0, 1, 3, 4})):
    live = ~S7.isin(bad)
    print(f"{lab:44} {stats(run(mom(P, sw=sw, live=live)))}")
    W = mom(P, sw=sw)
    print(f"{'  held, dropped to cash on the day: ' + lab.split(' at')[0]:44} {stats(run(W.where(live, 0)))}")

rows = []
for t in U:
    b = px[t].dropna()
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    st = STATE[t].reindex(b.index).fillna(0).values
    for d, _, k, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year < 2013 or i + 64 > len(b) or "WATCH" in k:
            continue
        r, n, e = bracket(o, h, l, c, i, 21, .2, -9), days(o, h, l, i, 21, .2, -9), o[i + 1]
        ext, still = {}, n == 21 and h[i + 21] < e * 1.2   # days() returns 21 also when the target is hit on day 21
        for lab, keep in (("hold 42d", None), ("hold 63d", None), ("stay while BETA UP", {2}), ("stay while not DOWN/DECOUP", {1, 2}),
                          ("stay while STABLE/UP, max 63", {1, 2})):
            j, cap = i + 21, i + (63 if "63" in lab else 42)
            if still:   # target not hit: still open at day 21, exit at the first close out of the state
                while j < cap and (keep is None or st[j] in keep):
                    j += 1
            ext[lab] = c[j] / e - 1 if still else r
        rows.append(dict(t=t, d=d, s=NAME[int(st[i])], base=r, **ext))
T = pd.DataFrame(rows).assign(d=lambda x: pd.to_datetime(x.d))
f = lambda s: f"{100 * s.mean():5.1f}% w{100 * (s > 0).mean():3.0f}%"
print("\nB) crash-bounce trades, ST list 2013+, by state on the signal day: n, mean, win")
print(T.groupby("s").base.agg(n="size", r=f).to_string())
print(f"\nall {len(T)}:", "  ".join(f"{k} {f(T[k])}" for k in T.columns[3:]))
print("by year half, base vs stay while BETA UP vs hold 42d:")
print(T.assign(p=np.where(T.d.dt.year < 2020, "2013-19", "2020+")).groupby("p")[["base", "stay while BETA UP", "hold 42d"]].mean().round(4).to_string())
