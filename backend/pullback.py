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
    return e.iloc[-1] - 1, (e / e.cummax().clip(lower=1) - 1).min(), e.iloc[-1] ** (1 / yrs) - 1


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
    cal, f0, f1 = c.index, x.index[0], x.index[-1]   # drop partial first/last months (a session of that month outside x, or the data end mid-month)
    if len(cal[(cal < f0) & (cal.to_period("M") == f0.to_period("M"))]):
        m = m.iloc[1:]
    if len(cal[(cal > f1) & (cal.to_period("M") == f1.to_period("M"))]) or (f1 == cal[-1] and f1 != f1 + pd.offsets.BMonthEnd(0)):
        m = m.iloc[:-1]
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

# book-level stop: momentum only while the momentum book is less than x below its 63d high (yesterday), else the below-200d sleeve
print("\nbook-level stop on momentum, from 2020-03-03")
em = (1 + M["mom"]).cumprod()
for x in (.08, .1, .12, .15, .2):
    ok = up & (em / em.rolling(63, min_periods=1).max() - 1 > -x).shift(fill_value=True)
    s2 = ok.ne(ok.shift()).astype(float) * .002
    for nm, o in (("wheel", wh), ("pullback 2x", book(P, 2))):
        print(line(f"mom >200d & book dd<{x:.0%} else {nm}", (M["mom"].where(ok, o) - s2)["2020-03-03":"2026-12-19"]))

# faster exit from momentum: momentum only while QQQ is above its 200d AND its n-day average; the pullback sleeve runs whenever momentum is off
print("\nmomentum gated by 200d and a faster average, pullback 2x whenever momentum is off, from 2020-03-03 (and 2018-06)")
for n in (20, 50, 100):
    for kind in ("sma", "ema"):
        f = c.rolling(n).mean() if kind == "sma" else c.ewm(span=n).mean()
        on = (~below & (c > f))
        upn = on.shift(fill_value=True)
        Pn = pos(ENTRY["3 down closes"], EXIT["close>sma5"], ~on)
        s2 = upn.ne(upn.shift()).astype(float) * .002
        x = M["mom"].where(upn, book(Pn, 2)) - s2
        print(line(f"mom >200d & >{kind}{n} else pullback 2x", x["2020-03-03":"2026-12-19"]), f"| 2018+ {st(x['2018-06':'2026-12-19'])[2]:.1%} {st(x['2018-06':'2026-12-19'])[1]:.0%}")
x = M["mom"].where(up, book(P, 2)) - sw
print(line("baseline mom >200d else pullback 2x", x["2020-03-03":"2026-12-19"]), f"| 2018+ {st(x['2018-06':'2026-12-19'])[2]:.1%} {st(x['2018-06':'2026-12-19'])[1]:.0%}")
for k, x in (("baseline", M["mom"].where(up, book(P, 2)) - sw),):
    x = x["2020-03-03":"2026-12-19"]; e = (1 + x).cumprod(); dd = e / e.cummax().clip(lower=1) - 1
    for _ in range(4):
        t = dd.idxmin(); p = e[:t].idxmax(); rec = (e[t:] >= e[p]); end = rec.idxmax() if rec.any() else e.index[-1]
        print(f"{k} DD {dd[t]:.0%} {p.date()}..{t.date()} rec {end.date()}  mom-days {up[p:t].mean():.0%}  QQQ {c[t] / c[p] - 1:+.0%}")
        dd[p:end] = 0

# vol-scaled momentum: exposure = target / realised vol (lagged), capped at cap, borrowed part pays 6%/yr
print("\nvol-scaled momentum sleeve, plan = scaled mom >200d else pullback 2x, from 2020-03-03")
mo = M["mom"]
for win in (20, 60):
    for tgt in (.3, .4, .5):
        for cap in (1, 1.5, 2):
            ex = (tgt / (mo.rolling(win).std() * 252 ** .5)).shift().clip(upper=cap).fillna(1)
            sm = mo * ex - (ex - 1).clip(lower=0) * .06 / 252 - ex.diff().abs().fillna(0) * .001
            x = sm.where(up, book(P, 2)) - sw
            print(line(f"vol {win}d tgt {tgt:.0%} cap {cap}x (avg {ex['2020-03':][up['2020-03':]].mean():.2f}x)", x["2020-03-03":"2026-12-19"]), f"| 2018+ {st(x['2018-06':'2026-12-19'])[2]:.1%} {st(x['2018-06':'2026-12-19'])[1]:.0%}")
print("\nvol-scaled momentum (20d, 30%) + pullback 2x/3x")
for cap in (1, 1.25, 1.5):
    ex = (.3 / (mo.rolling(20).std() * 252 ** .5)).shift().clip(upper=cap).fillna(1)
    sm = mo * ex - (ex - 1).clip(lower=0) * .06 / 252 - ex.diff().abs().fillna(0) * .001
    for lev in (2, 3):
        x = sm.where(up, book(P, lev)) - sw
        print(line(f"cap {cap}x pullback {lev}x", x["2020-03-03":"2026-12-19"]), f"| 2018+ {st(x['2018-06':'2026-12-19'])[2]:.1%} {st(x['2018-06':'2026-12-19'])[1]:.0%}")
for lev in (2, 3):
    x = mo.where(up, book(P, lev)) - sw
    print(line(f"baseline pullback {lev}x", x["2020-03-03":"2026-12-19"]), f"| 2018+ {st(x['2018-06':'2026-12-19'])[2]:.1%} {st(x['2018-06':'2026-12-19'])[1]:.0%}")
print("\nDD episodes 2018-06+: baseline vs vol-scaled 30% cap 1.5x")
ex = (.3 / (mo.rolling(20).std() * 252 ** .5)).shift().clip(upper=1.5).fillna(1)
sm = mo * ex - (ex - 1).clip(lower=0) * .06 / 252 - ex.diff().abs().fillna(0) * .001
for k, x in (("base", mo.where(up, book(P, 2)) - sw), ("vs1.5", sm.where(up, book(P, 2)) - sw)):
    x = x["2018-06":"2026-12-19"]; e = (1 + x).cumprod(); dd = e / e.cummax().clip(lower=1) - 1
    for _ in range(5):
        t = dd.idxmin(); p = e[:t].idxmax(); rec = (e[t:] >= e[p]); end = rec.idxmax() if rec.any() else e.index[-1]
        print(f"{k} DD {dd[t]:.0%} {p.date()}..{t.date()} rec {end.date()}  QQQ {c[t] / c[p] - 1:+.0%}")
        dd[p:end] = 0
    print(f"{k} yearly " + " ".join(f"{d.year % 100}:{v:+.0%}" for d, v in ((1 + x).resample('YE').prod() - 1).items()))

if os.environ.get("VGRID"):
    # grid: vol target x window x cap x pullback leverage; keep settings that beat the baseline (raw mom, pullback 2x) on CAGR AND DD in both windows
    def sc(tgt, win, cap, semi=False):
        v = (mo.clip(upper=0) ** 2).rolling(win).mean() ** .5 * 2 ** .5 if semi else mo.rolling(win).std()
        ex = (tgt / (v * 252 ** .5)).shift().clip(upper=cap).fillna(1)
        return mo * ex - (ex - 1).clip(lower=0) * .06 / 252 - ex.diff().abs().fillna(0) * .001
    def both(x):
        a, b = st(x["2020-03-03":"2026-12-19"]), st(x["2018-06":"2026-12-19"])
        return a[2], a[1], b[2], b[1], st(x["2018-06":"2022"])[2], st(x["2018-06":"2022"])[1], st(x["2023":"2026-12-19"])[2], st(x["2023":"2026-12-19"])[1]
    base = both(mo.where(up, book(P, 2)) - sw)
    rows = []
    for tgt in (.3, .35, .4, .45, .5):
        for win in (20, 40, 60, 120):
            for cap in (1, 1.25, 1.5, 2):
                for semi in (False, True):
                    for lev in (2, 3):
                        rows.append((tgt, win, cap, semi, lev, *both(sc(tgt, win, cap, semi).where(up, book(P, lev)) - sw)))
    g = pd.DataFrame(rows, columns=["tgt", "win", "cap", "semi", "pb", "c20", "dd20", "c18", "dd18", "is_c", "is_dd", "oos_c", "oos_dd"])
    print("baseline", [round(v, 3) for v in base])
    ok = g[(g.c20 >= base[0]) & (g.c18 >= base[2]) & (g.dd20 > base[1] + .03) & (g.dd18 > base[3] + .03)]
    print(f"{len(ok)} of {len(g)} beat baseline on CAGR and cut DD >=3 pts in both windows")
    print(ok.sort_values("dd18", ascending=False).head(15).round(3).to_string(index=False))
    print("same, pullback 2x only:")
    print(ok[ok.pb == 2].sort_values("dd18", ascending=False).head(10).round(3).to_string(index=False))
    print("all 7:"); print(ok.round(3).to_string(index=False))
    print("neighbours of semi 20d:"); print(g[(g.semi) & (g.win.isin([20, 40])) & (g.pb == 2) & (g.tgt <= .4)].round(3).to_string(index=False))
    pk = sc(.3, 20, 1.5, True).where(up, book(P, 2)) - sw
    for k, x in (("PICK semi 30%/20d cap 1.5x", pk), ("BASE raw mom", mo.where(up, book(P, 2)) - sw)):
        print(line(k, x["2020-03-03":"2026-12-19"])); print(line(k + " 2018+", x["2018-06":"2026-12-19"]))
        print(k, "yearly", " ".join(f"{d.year % 100}:{v:+.0%}" for d, v in ((1 + x["2018-06":"2026-12-19"]).resample("YE").prod() - 1).items()))
    v = (mo.clip(upper=0) ** 2).rolling(20).mean() ** .5 * 2 ** .5
    ex = (.3 / (v * 252 ** .5)).shift().clip(upper=1.5).fillna(1)
    print("exposure while momentum on: avg", round(ex[up]["2018-06":].mean(), 2), "share at cap", round((ex[up]["2018-06":] >= 1.5).mean(), 2), "share <0.5", round((ex[up]["2018-06":] < .5).mean(), 2))
