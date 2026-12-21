"""Pullback buying on QQQ, only while QQQ is below its 200d average (momentum owns the time above it).
Signals on day t's close, position held from t's close (MOC, ~15:50 in practice) to the next session's close. 0.02% cost per side.
Rules: RSI(2) dip (Connors), N down closes, IBS (close near the day's low), new 10d low; exits on close > 5d SMA, RSI(2) > 70,
first up close or IBS > 0.8. Lev: synthetic 2x/3x daily QQQ (leveraged ETF, borrow/decay ignored beyond the daily reset).
IS 1999-2012, OOS 2013+. Then the full plan on 2018+: momentum book while QQQ > 200d, else the pullback rule (vs else wheel)."""
import os, numpy as np, pandas as pd, yfinance as yf

d = yf.download("QQQ", start="1999-03-10", progress=False, auto_adjust=True)
c, h, l = (d[k].squeeze() for k in ("Close", "High", "Low"))
r = c.pct_change().fillna(0)
below = c < c.rolling(200).mean()


def rsi(n):
    g = c.diff()
    up, dn = g.clip(lower=0).ewm(alpha=1 / n).mean(), (-g).clip(lower=0).ewm(alpha=1 / n).mean()
    return 100 - 100 / (1 + up / dn)


r2, ibs, sma5 = rsi(2), (c - l) / (h - l).replace(0, np.nan), c.rolling(5).mean()
downs = (c < c.shift()).astype(int).groupby((c >= c.shift()).cumsum()).cumsum()
ENTRY = {"rsi2<10": r2 < 10, "rsi2<5": r2 < 5, "3 down closes": downs >= 3, "ibs<0.2": ibs < .2, "10d low": c <= c.rolling(10).min()}
EXIT = {"close>sma5": c > sma5, "rsi2>70": r2 > 70, "up close": c > c.shift(), "ibs>0.8": ibs > .8}


def pos(e, x, gate=below):
    """1 from an entry close (gate on) until an exit close; flat once the gate is off"""
    p, out = 0, []
    for en, ex, g in zip(e.values, x.values, gate.values):
        p = 0 if not g or (p and ex) else 1 if en else p
        out.append(p)
    return pd.Series(out, c.index)


def book(p, lev=1, cost=.0002):
    return (p.shift(fill_value=0) * r * lev - p.diff().abs().fillna(0) * cost)


def st(x, mask=None):
    e = (1 + x).cumprod()
    yrs = len(x) / 252
    return e.iloc[-1] - 1, (e / e.cummax() - 1).min(), e.iloc[-1] ** (1 / yrs) - 1


rows = []
for en, E in ENTRY.items():
    for ex, X in EXIT.items():
        p = pos(E, X)
        for lev in (1, 3):
            b = book(p, lev)
            tr = (p.diff() == 1).sum()
            t = b[p.shift(fill_value=0) == 1]
            tid = (p.diff() == 1).cumsum()[p.shift(fill_value=0) == 1]
            trades = (1 + t).groupby(tid).prod() - 1
            top5 = trades.nlargest(5).sum() / trades.sum() if trades.sum() > 0 else np.nan
            rows.append((f"{en} / {ex}", lev, tr, (trades > 0).mean(), trades.mean(), top5,
                         *st(b[:"2012"])[:2], *st(b["2013":])[:2], (p == 1).mean()))
g = pd.DataFrame(rows, columns=["rule", "lev", "trades", "win", "avg_tr", "top5_share", "is_tot", "is_dd", "oos_tot", "oos_dd", "time_in"])
bh = r.where(below.shift(fill_value=False), 0)
print(f"benchmark: hold QQQ while below 200d  IS tot {st(bh[:'2012'])[0]:.0%} dd {st(bh[:'2012'])[1]:.0%}  OOS tot {st(bh['2013':])[0]:.0%} dd {st(bh['2013':])[1]:.0%}")
pd.set_option("display.width", 250)
print(g.sort_values(["lev", "is_tot"], ascending=False).round(3).to_string(index=False))

# the plan: momentum book while QQQ closed above its 200d yesterday, else the pullback rule (1x QQQ or 3x = TQQQ-like); 0.2% per regime switch
B = pd.concat([pd.read_csv(f"_{f}.csv", index_col=0, parse_dates=True).iloc[:, 0].rename(k) for k, f in
               (("wheel", "wheel_equity"), ("mom", "eq_mom_pit"))], axis=1).pct_change()
P = pos(ENTRY["3 down closes"], EXIT["close>sma5"])
up = (~below).shift(fill_value=True)
sw = up.ne(up.shift()).astype(float) * .002


def plan(other, s="2020-03-03"):
    x = B.mom.reindex(c.index).fillna(0).where(up, other) - sw
    return x[s:"2026-12-19"]


def line(k, x):
    m = (1 + x).resample("ME").prod() - 1
    a, b = st(x), st(x[:"2023"]), 
    return (f"{k:44} CAGR {st(x)[2]:6.1%} DD {st(x)[1]:5.0%} | 20-23 {st(x[:'2023'])[2]:6.1%} {st(x[:'2023'])[1]:5.0%} | 24+ {st(x['2024':])[2]:6.1%} {st(x['2024':])[1]:5.0%}"
            f" | no best5 mo {(1 + m.drop(m.nlargest(5).index)).prod() ** (12 / len(m)) - 1:6.1%} worst yr {(1 + x).resample('YE').prod().min() - 1:5.0%} worst mo {m.min():5.0%}")


print()
for s in ("2020-03-03", "2018-06-01"):
    print(f"from {s}")
    print(line("momentum only", B.mom.reindex(c.index).fillna(0)[s:"2026-12-19"]))
    if s > "2020":
        print(line("wheel only", B.wheel.reindex(c.index).fillna(0)[s:"2026-12-19"]))
        print(line("mom >200d else wheel", plan(B.wheel.reindex(c.index).fillna(0), s)))
    print(line("mom >200d else cash", plan(0 * r, s)))
    print(line("mom >200d else pullback 1x", plan(book(P), s)))
    print(line("mom >200d else pullback 3x", plan(book(P, 3), s)))
    print(line("mom >200d else pullback 2x", plan(book(P, 2), s)))

# user ask: take profit per name at +10..50% instead of holding to the monthly rebalance (mom_pit.py tp(), columns tp10..tp50)
M = pd.read_csv("_eq_mom_pit.csv", index_col=0, parse_dates=True).pct_change().reindex(c.index).fillna(0)
wh = B.wheel.reindex(c.index).fillna(0)
print("\nper-name take profit, from 2020-03-03")
for k in M:
    x = M[k][:"2026-12-19"]
    print(line(f"{k} only", x["2020-03-03":]))
    for nm, o in (("wheel", wh), ("pullback 1x", book(P)), ("pullback 2x", book(P, 2))):
        print(line(f"{k} >200d else {nm}", (x.where(up, o) - sw)["2020-03-03":"2026-12-19"]))
