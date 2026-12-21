"""Bounce gates: which buy-back trigger and which gates lift the odds of a +10-40% swing after a drop?
Triggers (on the day): daily RSI(14) crosses above 20..50 / first below 20..35; RSI(14) crosses above its own SMA(14) /
EMA(9) (also only while RSI < 30/40/50); close back above 10d / 20d; weekly RSI(14) (live: this week's close = today)
the same; the Pine "DD Downside + Sortino" BUY (sortino_dd_scanner.py), its Sortino-RSI cross, DD score crossing 0.
Gates (known at the signal close): market (breadth, VIX, QQQ drawdown / 200d / RSI, SPY weekly RSI), the stock's weekly
RSI, Pine DD score / Sortino-RSI / ulcer, speed of the drop, earnings gap, volume, candle, divergence, MACD, ADX.
Per drop band (off the 252d high): 1) each trigger alone; 2) each gate on the band's best trigger, both halves;
3) greedy combo of up to 3 gates, picked on the full sample and, walk-forward, on 1999-2012 only then scored on
2013-2026; 4) realized exits of the walk-forward rules on 2013-2026. 42d window; targets hit before a -20% low.
68 survivors (flatters crash buys), no costs. Run: deck-stack exec backend -- python bounce_gates.py
"""
import warnings

import numpy as np
import pandas as pd
import yfinance as yf

warnings.filterwarnings("ignore")

from exits import exits, ride
H = int(__import__("os").environ.get("H", 42))   # sessions to hit the target

from swing_scanner import ST   # the 69 large caps
TS, TI = (.1, .2, .3, .4), (.05, .1, .15, .2)
BANDS = {False: (-.2, -.25, -.3, -.4, -.5), True: (-.1, -.15, -.2, -.3)}
KEY = {-.2: "g1", -.25: "g1", -.3: "g2", -.4: "g2", -.5: "g3"}  # what a drop that deep can give: +10 / +20 / +30%; index: g1
px = yf.download(ST + ["QQQ", "SPY", "^VIX", "^VXN"], start="1996-01-01", auto_adjust=True, progress=False, group_by="ticker")
cal = px["SPY"].Close.dropna().index
N = len(cal)


def wrsi(C, n=14):
    d = C.diff()
    return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean())


def weekly(C):
    """weekly RSI(14) as seen live (completed weeks + today's close as this week's), its SMA(14) and EMA(9)"""
    wk = C.resample("W-FRI").last()
    d = wk.diff()
    ag, al = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    wr = 100 - 100 / (1 + ag / al)
    prev = pd.DataFrame({"c": wk, "ag": ag, "al": al, "s13": wr.rolling(13).sum(), "e9": wr.ewm(span=9, adjust=False).mean()})
    p = prev.reindex(C.index.to_period("W-FRI").end_time.normalize() - pd.Timedelta(days=7), method="ffill")
    chg = C.values - p.c.values
    live = 100 - 100 / (1 + (p.ag.values * 13 + np.clip(chg, 0, None)) / (p.al.values * 13 + np.clip(-chg, 0, None)))
    return live, (p.s13.values + live) / 14, p.e9.values * .8 + live * .2


def pine_dd(C):
    """copied from sortino_dd_scanner.compute_indicators (pine.txt defaults); that module can't be imported here: it
    creates /app/.data folders at import"""
    r = C.pct_change()
    so = ((r.rolling(14).mean() - (1.02 ** (1 / 365) - 1)) / r.clip(upper=0).rolling(14).std(ddof=0).replace(0, np.nan)).rolling(14).mean()
    srsi = wrsi(so.ffill().fillna(0))
    tot = np.sqrt((r.clip(upper=0) ** 2).ewm(span=14, adjust=False).mean()) + (1 - C / C.rolling(60).max()).clip(lower=0) * .1
    score = r.ewm(span=14, adjust=False).mean() / tot.replace(0, np.nan)
    ulcer = np.sqrt(((100 * (C / C.rolling(14).max() - 1)) ** 2).rolling(14).mean())
    return srsi.values, srsi.ewm(span=14, adjust=False).mean().values, score.values, ulcer.values


def divs(c, rs, k=5, span=90):
    """bullish RSI divergence streak per day: consecutive swing lows (lowest close within +-k bars, so known k bars later)
    each lower in price and higher in RSI than the one before, <= span days apart; the day it's confirmed, and live 20d"""
    piv = [j for j in range(k, len(c) - k) if c[j] == np.nanmin(c[j - k:j + k + 1])]
    st, n, new = {}, np.zeros(len(c), int), np.zeros(len(c), int)
    for a, b in zip(piv, piv[1:]):
        st[b] = st.get(a, 0) + 1 if c[b] < c[a] and rs[b] > rs[a] and b - a <= span else 0
        n[b + k:b + k + 20], new[b + k] = st[b], st[b]
    return n, new


sh = lambda x: np.r_[np.nan, x[:-1]]
up = lambda x, L: (x > L) & (sh(x) <= L)
dn = lambda x, L: (x < L) & (sh(x) >= L)
xup = lambda x, y: (x > y) & (sh(x) <= sh(y))
within = lambda x, k: pd.Series(x).rolling(k, min_periods=1).max().values > 0

q = px["QQQ"].Close.reindex(cal)
qdd, qrs = (q / q.rolling(252, min_periods=1).max() - 1).values, wrsi(q)
vx = px["^VIX"].Close.reindex(cal)
vn = px["^VXN"].Close.reindex(cal).values   # QQQ implied vol, 2001+
CL = pd.DataFrame({t: px[t].Close.reindex(cal) for t in ST})
breadth = (CL > CL.rolling(50).mean()).sum(axis=1).values / CL.notna().sum(axis=1).clip(lower=1).values * 100
MKT = {"breadth <= 25%": breadth <= 25, "breadth <= 40%": breadth <= 40, "VIX > 25": vx.values > 25, "VIX > 30": vx.values > 30,
       "VIX 15% off its 10d peak": (vx / vx.rolling(10).max()).values < .85, "QQQ <= -10%": qdd <= -.1, "QQQ <= -20%": qdd <= -.2,
       "QQQ below 200d": (q < q.rolling(200).mean()).values, "QQQ RSI < 30": qrs.values < 30,
       "QQQ RSI x SMA14 in 5d": within(xup(qrs.values, qrs.rolling(14).mean().values), 5),
       "SPY weekly RSI < 40": weekly(px["SPY"].Close.reindex(cal))[0] < 40}
qh, ql, q50, q200 = px["QQQ"].High.reindex(cal), px["QQQ"].Low.reindex(cal), q.rolling(50).mean(), q.rolling(200).mean()
tr1 = pd.concat([qh, q.shift()], axis=1).max(axis=1) - pd.concat([ql, q.shift()], axis=1).min(axis=1)
chop = 100 * np.log10(tr1.rolling(14).sum() / (qh.rolling(14).max() - ql.rolling(14).min())) / np.log10(14)   # choppiness index
rng = q.rolling(100).max() / q.rolling(100).min() - 1
MKT |= {"QQQ choppy (CI14 > 60)": (chop > 60).values, "QQQ trending (CI14 < 40)": (chop < 40).values,
        "QQQ sideways (100d range < 15%)": (rng < .15).values, "QQQ 200d rising": (q200 > q200.shift(20)).values,
        "QQQ 200d falling": (q200 < q200.shift(20)).values, "QQQ above 50d": (q > q50).values}
srs = wrsi(px["SPY"].Close.reindex(cal))
IX = {k: (within(xup(x.values, x.rolling(14).mean().values), 5), within(x.values <= 30, 20)) for k, x in (("QQQ", qrs), ("SPY", srs))}

rows, now, D = [], [], {}
for t in ST + ["SPY", "QQQ"]:
    d = px[t].reindex(cal)
    C, idx = d.Close, t in ("SPY", "QQQ")
    o, h, l, c, v = d.Open.values, d.High.values, d.Low.values, C.values, d.Volume.values
    rs_ = wrsi(C)
    rs, rma, rema = rs_.values, rs_.rolling(14).mean().values, rs_.ewm(span=9, adjust=False).mean().values
    wr, wma, wema = weekly(C)
    srsi, se, score, ulcer = pine_dd(C)
    dd = c / C.rolling(252, min_periods=1).max().values - 1
    D[t] = (o, h, l, c, rs)
    tr = {f"RSI > {L}": up(rs, L) for L in (20, 25, 30, 35, 40, 50)}
    tr |= {f"RSI first < {L}": dn(rs, L) for L in (20, 25, 30, 35)}
    tr |= {"RSI x SMA14": xup(rs, rma), "RSI x EMA9": xup(rs, rema)}
    tr |= {f"RSI x SMA14, RSI < {L}": xup(rs, rma) & (rs < L) for L in (30, 40, 50)}
    tr |= {f"RSI x EMA9, RSI < {L}": xup(rs, rema) & (rs < L) for L in (30, 40, 50)}
    tr |= {f"close > {k}d": xup(c, C.rolling(k).mean().values) for k in (10, 20)}
    dv, dnew = divs(c, rs)
    tr |= {f"RSI divergence x{m} confirmed": dnew >= m for m in (1, 2, 3)}
    tr |= {f"wRSI > {L}": up(wr, L) for L in (30, 35, 40, 50)}
    tr |= {f"wRSI first < {L}": dn(wr, L) for L in (30, 35, 40)}
    tr |= {"wRSI x SMA14": xup(wr, wma), "wRSI x EMA9": xup(wr, wema), "wRSI x EMA9, wRSI < 40": xup(wr, wema) & (wr < 40)}
    pine_buy = within(xup(srsi, se), 11) & (srsi > se) & (score >= .01)  # Pine BUY: Sortino-RSI bull cross <= 10 bars ago, DD score > 0
    r30, x14 = within(rs <= 30, 20), xup(rs, rma)                       # RSI went to 30 in the last 20 sessions, then crossed its SMA14
    tr |= {"RSI 30 then x SMA14": r30 & x14,
           "RSI 30 then x SMA14, QQQ+SPY x SMA14 in 5d": r30 & x14 & IX["QQQ"][0] & IX["SPY"][0],
           "RSI 30 then x SMA14, QQQ+SPY too (30 + x)": r30 & x14 & IX["QQQ"][0] & IX["SPY"][0] & IX["QQQ"][1] & IX["SPY"][1],
           **{f"RSI {lv} then x SMA14 in {n}d": within(rs <= lv, n) & x14 for lv in (30, 35) for n in (3, 5, 10)},
           "RSI 30 then 3rd x SMA14 in 15d": r30 & x14 & (pd.Series(x14).rolling(15, min_periods=1).sum().values == 3)}
    hc, ho = (o + h + l + c) / 4, o.copy()                                # Heikin-Ashi
    for i in range(1, N):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2 if ho[i - 1] == ho[i - 1] else o[i]
    hg = hc > ho
    ret = c / np.r_[np.nan, c[:-1]] - 1                                  # size of the day that crosses back over 30
    l30, s = rs <= 30, lambda x: pd.Series(np.where(rs <= 30, x, np.nan)).shift(5).rolling(25, min_periods=1)   # earlier dip: 5-30 sessions ago
    d2 = dn(rs, 30) & (s(c).count().values > 0)                           # 2nd dip below 30
    dv2 = l30 & (c < s(c).min().values) & (rs >= s(rs).min().values)    # lower price low, RSI not lower (bullish divergence)
    tr |= {"2nd dip < 30": d2, "2nd dip < 30, divergence": dv2 & ~sh(dv2).astype(bool),
           "2nd dip divergence, then RSI > 30 in 10d": within(dv2, 10) & up(rs, 30),
           "2nd dip divergence, then RSI > 30 on a 4%+ day": within(dv2, 10) & up(rs, 30) & (ret >= .04)}
    v2 = l30 & (s(c).count().values > 0) & (vx.values < s(vx.values).max().values)   # 2nd dip with VIX below its peak at the earlier dip
    tr |= {"2nd dip, VIX lower, then RSI x SMA14 in 10d": within(v2, 10) & x14,
           "2nd dip, VIX not lower, then RSI x SMA14 in 10d": within(l30 & (s(c).count().values > 0) & ~v2, 10) & x14 & ~within(v2, 10),
           "2nd dip divergence + VIX lower, then RSI x SMA14 in 10d": within(dv2 & v2, 10) & x14,
           "2nd dip divergence + VIX lower, then RSI > 30 on a 4%+ day": within(dv2 & v2, 10) & up(rs, 30) & (ret >= .04)}
    n2 = l30 & (s(c).count().values > 0) & (vn < s(vn).max().values)                 # same with VXN
    tr |= {"2nd dip, VXN lower, then RSI x SMA14 in 10d": within(n2, 10) & x14,
           "2nd dip, VXN not lower, then RSI x SMA14 in 10d": within(l30 & (s(c).count().values > 0) & ~n2, 10) & x14 & ~within(n2, 10),
           "2nd dip divergence + VXN lower, then RSI > 30 on a 4%+ day": within(dv2 & n2, 10) & up(rs, 30) & (ret >= .04)}
    l35, s5 = rs <= 35, lambda x: pd.Series(np.where(rs <= 35, x, np.nan)).shift(5).rolling(25, min_periods=1)   # 2nd dip at RSI 35
    dv5 = l35 & (c < s5(c).min().values) & (rs >= s5(rs).min().values)
    tr |= {"2nd dip < 35 divergence, then RSI > 35 on a 4%+ day": within(dv5, 10) & up(rs, 35) & (ret >= .04),
           "2nd dip < 35 divergence, then RSI x SMA14 in 10d": within(dv5, 10) & x14}
    for k in (5, 10):   # per-stock threshold: RSI's own k-th percentile over the prior 2 years
        P = pd.Series(rs).rolling(504, min_periods=250).quantile(k / 100).shift().values
        lp, sp = rs <= P, lambda x: pd.Series(np.where(rs <= P, x, np.nan)).shift(5).rolling(25, min_periods=1)
        dvp = lp & (c < sp(c).min().values) & (rs >= sp(rs).min().values)
        tr |= {f"2nd dip < own RSI p{k} divergence, then RSI > p{k} on a 4%+ day": within(dvp, 10) & (rs > P) & (sh(rs) <= sh(P)) & (ret >= .04),
               f"RSI > own p{k} on a 4%+ day": (rs > P) & (sh(rs) <= sh(P)) & (ret >= .04)}
    rh = h / np.r_[np.nan, c[:-1]] - 1                                   # 4% on the intraday high instead of the close
    tr |= {"RSI > 30, high 4%+ above prior close": up(rs, 30) & (rh >= .04),
           "RSI > 30, high 4%+ but close < 4% (faded)": up(rs, 30) & (rh >= .04) & (ret < .04),
           "2nd dip divergence, then RSI > 30, high 4%+": within(dv2, 10) & up(rs, 30) & (rh >= .04),
           "2nd dip divergence, then RSI > 30, high 4%+ but close < 4%": within(dv2, 10) & up(rs, 30) & (rh >= .04) & (ret < .04)}
    R_, Q_ = pd.Series(ret), pd.Series(q.pct_change().values)                # 4% relative: vs own vol (sigma) and vs beta x QQQ
    z = ret / R_.rolling(20).std().shift().values
    rel = ret - (R_.rolling(60).cov(Q_) / Q_.rolling(60).var()).shift().values * Q_.values
    tr |= {**{f"RSI > 30 on a {k}s+ day": up(rs, 30) & (z >= k) for k in (1.5, 2, 3)},
           **{f"RSI > 30 on a {k:.0%}+ beat of beta x QQQ": up(rs, 30) & (rel >= k) for k in (.02, .03, .04)},
           "RSI > 30 on a 2s+ day and 2%+ beat": up(rs, 30) & (z >= 2) & (rel >= .02),
           "2nd dip divergence, then RSI > 30 on a 2s+ day": within(dv2, 10) & up(rs, 30) & (z >= 2),
           "2nd dip divergence, then RSI > 30 on a 2%+ beat": within(dv2, 10) & up(rs, 30) & (rel >= .02)}
    tr |= {**{f"RSI 30 then 1st green HA in {n}d": within(rs <= 30, n) & hg & ~sh(hg).astype(bool) for n in (5, 10)},
           **{f"RSI > 30 on a {a:.0%}-{b:.0%} day": up(rs, 30) & (ret >= a) & (ret < b) for a, b in ((0, .02), (.02, .04), (.04, .07), (.07, 9))},
           "RSI > 30 on a 4%+ day": up(rs, 30) & (ret >= .04)}
    tr |= {"Pine DD BUY": pine_buy & ~sh(pine_buy).astype(bool), "Sortino-RSI x EMA": xup(srsi, se), "DD score > 0": up(score, 0)}
    # gates
    hiday = pd.Series(np.where(c >= C.rolling(252, min_periods=1).max().values, np.arange(N), np.nan)).ffill().values
    earn = np.zeros(N, bool); e0 = 0 if idx else N           # e0 = first bar with earnings coverage; before it "no gap" is unknown
    if not idx and (ed := pd.read_pickle(f"dd_cache/.data/earn_{t}.pkl")) is not None:  # reaction day, as in big_moves.py
        p = [cal.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") for ts in ed[ed["Reported EPS"].notna()].index]
        earn[[k for k in p if 0 < k < N]] = True; e0 = min([k for k in p if 0 < k < N], default=N)
    trr = pd.concat([d.High - d.Low, (d.High - C.shift()).abs(), (d.Low - C.shift()).abs()], axis=1).max(axis=1)
    hd, ld = d.High.diff(), -d.Low.diff()
    atr = trr.ewm(alpha=1 / 14).mean()
    pdi, mdi = 100 * hd.where((hd > ld) & (hd > 0), 0).ewm(alpha=1 / 14).mean() / atr, 100 * ld.where((ld > hd) & (ld > 0), 0).ewm(alpha=1 / 14).mean() / atr
    adx = (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(alpha=1 / 14).mean().values
    macd = C.ewm(span=12).mean() - C.ewm(span=26).mean()
    mh = (macd - macd.ewm(span=9).mean()).values
    G = MKT | {"fast (<= 196d from high)": np.arange(N) - hiday <= 196, "very fast (<= 63d)": np.arange(N) - hiday <= 63,
               "no earnings gap": ~(pd.Series(earn & (o / sh(c) - 1 <= -.1)).rolling(252, min_periods=1).max().values > 0) & (np.arange(N) >= e0),
               "wRSI < 30": wr < 30, "wRSI < 40": wr < 40, "wRSI rising (vs 5d ago)": wr > np.r_[np.full(5, np.nan), wr[:-5]],
               "wRSI > its EMA9": wr > wema, "RSI > its SMA14": rs > rma, "Pine Sortino-RSI > EMA": srsi > se,
               "Pine DD score > 0": score > 0, "ulcer > 15": ulcer > 15, "volume > 2x 50d": v > 2 * d.Volume.rolling(50).mean().shift().values,
               "green candle": c > o, "hammer at 20d low": ((c - l) >= .67 * (h - l)) & (l <= d.Low.rolling(20).min().values),
               "RSI bullish divergence": (c < C.shift(10).rolling(31).min().values) & (rs > rs_.shift(10).rolling(31).min().values),
               **{f"RSI divergence x{m} (last 20d)": dv >= m for m in (1, 2, 3)},
               "MACD hist rising": mh > sh(mh), "ADX > 30": adx > 30}
    bands = BANDS[idx]
    for tg, s in tr.items():
        for i in np.flatnonzero(s & (dd <= bands[0])):
            if i < 504 or cal[i].year < 1999 or np.isnan(o[i + 1] if i + 1 < N else np.nan) and i < N - 1:
                continue
            b = min(x for x in bands if dd[i] <= x)
            row = dict(t=t, i=i, idx=idx, band=b, trig=tg, **{g: bool(a[i]) for g, a in G.items()})
            if i >= N - max(64, H + 2):                       # exits reads h[i+1:i+H+1]: no truncated windows
                now.append(row)
                continue
            rows.append(row | dict(zip(("best", "g1", "g2", "g3", "g4"), exits(o, h, l, i, H, -.2, TI if idx else TS))))
r = pd.DataFrame(rows)
r["late"] = cal[np.minimum(r.i + H, N - 1)].year >= 2013   # by outcome-window end: late-2012 signals look into 2013
if __import__("os").environ.get("REG"):                                  # regime split: base trigger per band, each market gate on / off
    for b, tg in ((-.3, "RSI first < 30"), (-.3, "RSI > 30 on a 4%+ day"), (-.4, "RSI first < 30"), (-.5, "RSI first < 25"), (-.5, "RSI first < 30")):
        z = r[~r.idx & (r.band == b) & (r.trig == tg)]
        print(f"\n{b} {tg}: n {len(z)}  best {z.best.median():.1f}  +10% {z.g1.mean():.0f}  +20% {z.g2.mean():.0f}  +30% {z.g3.mean():.0f}")
        st = z["VIX > 30"] | z["breadth <= 25%"]
        C = {"stress (VIX > 30 or breadth <= 25%)": st, "stress, not sideways": st & ~z["QQQ sideways (100d range < 15%)"],
             "stress + SPY weekly RSI < 40": st & z["SPY weekly RSI < 40"], "stress + QQQ RSI x SMA14 in 5d": st & z["QQQ RSI x SMA14 in 5d"]}
        for g in [*MKT, *C]:
            m = C[g] if g in C else z[g]
            y, n = z[m], z[~m]
            print(f"  {g:<34} on {len(y):>4} {y.best.median():>5.1f} {y.g1.mean():>4.0f} {y.g2.mean():>4.0f} {y.g3.mean():>4.0f}   off {len(n):>4} {n.best.median():>5.1f} {n.g1.mean():>4.0f} {n.g2.mean():>4.0f} {n.g3.mean():>4.0f}"
                  + (f"   +20% 99-12 / 13-26: on {y[~y.late].g2.mean():.0f} / {y[y.late].g2.mean():.0f}  off {n[~n.late].g2.mean():.0f} / {n[n.late].g2.mean():.0f}" if g in C else ""))
    raise SystemExit
H == 42 and pd.concat([r, pd.DataFrame(now)]).assign(date=lambda x: cal[x.i]).to_pickle("engine/.cache/bounce_rows.pkl")   # for engine/experiments/leaps_bounce.py
GATES = list(G)
NY = 28
pd.set_option("display.width", 250)


def half(z, k, nmin=10):
    return z[k].mean() if len(z) >= nmin else -np.inf


def score_both(z, k):  # worse half
    return min(half(z[~z.late], k), half(z[z.late], k))


def stats(z, k):
    return (f"{len(z):>5}{len(z) / NY:>5.1f}{z.best.median():>6.1f}" + "".join(f"{z[g].mean():>5.0f}" for g in ("g1", "g2", "g3", "g4"))
            + f"{z[~z.late][k].mean():>7.0f}{z[z.late][k].mean():>6.0f}")


HDR = f"{'':<44}{'n':>5}{'/yr':>5}{'best':>6}{'g1':>5}{'g2':>5}{'g3':>5}{'g4':>5}{'99-12':>7}{'13-26':>6}"


def greedy(z, k, nmin, score):
    m, path = np.ones(len(z), bool), []
    for _ in range(3):
        cand = [(score(z[m & z[g].values], k), g) for g in GATES if g not in path and (m & z[g].values).sum() >= nmin]
        if not cand or max(cand)[0] < score(z[m], k) + 2:
            break
        path.append(max(cand)[1])
        m &= z[path[-1]].values
    return path


def mask(z, trig, path):
    return (z.trig == trig).values & np.logical_and.reduce([z[g].values for g in path] + [np.ones(len(z), bool)])


EX = {"hold 42d": dict(n=42), "hold 63d": dict(n=63), "+10% / -20% stop": dict(tp=.1, sl=-.2), "+20% / -20% stop": dict(tp=.2, sl=-.2),
      "+30% / -20% stop": dict(tp=.3, sl=-.2), "+30%, no stop": dict(tp=.3), "RSI(14) > 70": dict(rx=70)}
RULES = {}
for idx in (False, True):
    for b in BANDS[idx]:
        z = r[(r.idx == idx) & (r.band == b)]
        k, nmin = ("g1" if idx else KEY[b]), (8 if idx else 40)
        print(f"\n===== {'SPY/QQQ' if idx else 'stocks'} {b:.0%} band, key {k}  (g1-g4 = +{'5/10/15/20' if idx else '10/20/30/40'}% before -20%)")
        print("step 1, triggers alone (any market), ranked by the worse half\n" + HDR)
        T = sorted(((score_both(y, k), tg) for tg, y in z.groupby("trig") if len(y) >= nmin), reverse=True)
        for tg in [tg for _, tg in T[:12]] + [tg for _, tg in T[12:] if tg.startswith(("2nd dip", "RSI 30 then", "RSI 35 then", "RSI > 30", "RSI > own", "Pine DD", "DD score", "RSI first"))]:   # + the user's variants
            print(f"{tg:<44}{stats(z[z.trig == tg], k)}")
        if not T:
            continue
        base = T[0][1]
        zb = z[z.trig == base]
        print(f"step 2, gates on '{base}' (base {zb[k].mean():.0f}%), ranked by the worse half\n" + HDR)
        for _, g in sorted(((score_both(zb[zb[g]], k), g) for g in GATES if zb[g].sum() >= nmin / 2), reverse=True)[:12]:
            print(f"+ {g:<42}{stats(zb[zb[g]], k)}")
        print("RSI divergence, 1/2/3 in a row (alone as trigger; as gate on the base trigger)")
        for m in (1, 2, 3):
            print(f"{f'div x{m} confirmed (trigger)':<44}{stats(z[z.trig == f'RSI divergence x{m} confirmed'], k)}")
            print(f"{f'{base} + div x{m} in 20d':<44}{stats(zb[zb[f'RSI divergence x{m} (last 20d)']], k)}")
        path = greedy(zb, k, nmin / 2, score_both)
        print(f"step 3, full-sample greedy: {base} + {path}\n{'':<44}{stats(z[mask(z, base, path)], k)}")
        ze = z[~z.late]
        wt = max((half(y, k, nmin / 2), tg) for tg, y in ze.groupby("trig"))[1]
        wp = greedy(ze[ze.trig == wt], k, nmin / 3, half)
        zl = z[z.late]
        RULES[(idx, b)] = (base, path, wt, wp)
        print(f"walk-forward (picked on 1999-2012): {wt} + {wp}")
        for lab, m in [("  2013-2026, picked rule", mask(zl, wt, wp)), ("  2013-2026, trigger alone", mask(zl, wt, [])),
                       ("  2013-2026, RSI first < 30 alone", mask(zl, "RSI first < 30", []))]:
            y = zl[m]
            print(f"{lab:<44}{len(y):>5}{'':>5}{y.best.median():>6.1f}" + "".join(f"{y[g].mean():>5.0f}" for g in ("g1", "g2", "g3", "g4")))
        y = zl[mask(zl, wt, wp)].drop_duplicates(["t", "i"])
        print("step 4, realized 2013-2026 for the picked rule: mean / med / win / >= +10% / >= +20% / days")
        for lab, kw in EX.items():
            x = np.array([ride(*D[e.t], e.i, **kw) for e in y.itertuples()], dtype=object)
            if not len(x):
                break
            ret = np.array([p / D[e.t][0][e.i + 1] - 1 for (p, _), e in zip(x, y.itertuples())]) * 100
            days = np.array([j - e.i for (_, j), e in zip(x, y.itertuples())])
            print(f"  {lab:<20}{len(ret):>5}{ret.mean():>7.1f}{np.median(ret):>6.1f}{(ret > 0).mean() * 100:>5.0f}"
                  f"{(ret >= 10).mean() * 100:>5.0f}{(ret >= 20).mean() * 100:>5.0f}{days.mean():>5.0f}")

print("\nfiring in the last 10 days (full-sample rules, then walk-forward rules)")
nw = pd.DataFrame(now)
for (idx, b), (base, path, wt, wp) in RULES.items():
    if nw.empty:
        break
    z = nw[(nw.idx == idx) & (nw.band == b) & (nw.i >= N - 10)]
    for lab, m in [("full", mask(z, base, path)), ("walk-fwd", mask(z, wt, wp))]:
        for e in z[m].itertuples():
            print(f"  {cal[e.i].date()} {e.t:<6} {b:.0%} {lab:<9} {e.trig} + {path if lab == 'full' else wp}")
