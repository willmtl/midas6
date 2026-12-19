"""Swing after a drop: which drop situation, and which buy-back signal, gives +10% to +40%?
Drop situation = how far the stock is off its 252d high (band), how fast it fell, earnings-gap crash or not, and the
market regime (QQQ drawdown / 200d, VIX, breadth = % of the 68 above their 50d). Buy-back signal = RSI(14) first < 30,
RSI(14) back above 30, or close back above the 20d MA. Buy the next open.
Step 1, per drop band: median best high in 42d (hindsight) and % hitting +10/+20/+30/+40% before a -20% low; kept only if
both 1999-2012 and 2013-2026 clear 35% on the band's key target. Step 2: real exits on the best entries, hold and take
profit side by side (max 63d). Step 3: all bands together as one system, full sample and walk-forward (picked on
1999-2012, traded 2013-2026). Same 68 survivors (flatters crash buys), no costs.
Run: deck-stack exec backend -- python bounce_system.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import exits

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
M, TS, TI = 63, (.1, .2, .3, .4), (.05, .1, .15, .2)
BS, BI = (-.2, -.25, -.3, -.4, -.5, -1), (-.1, -.15, -.2, -.3, -1)  # drop bands: (-.25, -.2] ... (-1, -.5]
px = yf.download(ST + ["QQQ", "SPY", "^VIX"], start="1996-01-01", auto_adjust=True, progress=False, group_by="ticker")
cal = px["SPY"].Close.dropna().index
CL = pd.DataFrame({t: px[t].Close.reindex(cal) for t in ST})
q = px["QQQ"].Close.reindex(cal)
qdd, q200 = (q / q.rolling(252, min_periods=1).max() - 1).values, (q > q.rolling(200).mean()).values
vix = px["^VIX"].Close.reindex(cal).values
breadth = (CL > CL.rolling(50).mean()).sum(axis=1).values / CL.notna().sum(axis=1).clip(lower=1).values * 100
REG = {"any market": np.ones(len(cal), bool), "QQQ <= -10%": qdd <= -.1, "QQQ <= -15%": qdd <= -.15, "QQQ > -10%": qdd > -.1,
       "QQQ above 200d": q200, "QQQ below 200d": ~q200, "VIX > 25": vix > 25, "VIX > 30": vix > 30,
       "breadth <= 25%": breadth <= 25, "breadth <= 40%": breadth <= 40}


def rsi14(C):
    dc = C.diff()
    return (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / 14).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / 14).mean())).values


def ride(o, h, l, c, rs, i, n=M, tp=None, sl=None, rx=None):
    """exit price and day: stop, then target (gaps fill at the open; stop first on a day touching both), RSI(14) close, else day n"""
    e = o[i + 1]
    for j in range(i + 1, i + n + 1):
        if sl and l[j] <= e * (1 + sl):
            return min(e * (1 + sl), o[j]), j
        if tp and h[j] >= e * (1 + tp):
            return max(e * (1 + tp), o[j]), j
        if rx and rs[j] > rx:
            return c[j], j
    return c[i + n], i + n


D, TRIG, FILT = {}, ("RSI(14) first < 30", "RSI(14) back above 30", "close back above 20d"), ("any", "fast, no earnings gap")
for t in ST + ["SPY", "QQQ"]:
    d = px[t].reindex(cal)
    C = d.Close
    o, h, l, c = d.Open.values, d.High.values, d.Low.values, C.values
    rs, dd = rsi14(C), c / C.rolling(252, min_periods=1).max().values - 1
    m20 = C.rolling(20).mean().values
    tr = {TRIG[0]: (rs < 30) & ~np.r_[False, rs[:-1] < 30], TRIG[1]: (rs > 30) & np.r_[False, rs[:-1] <= 30],
          TRIG[2]: (c > m20) & np.r_[False, c[:-1] <= m20[:-1]]}
    hiday = pd.Series(np.where(c >= C.rolling(252, min_periods=1).max().values, np.arange(len(c)), np.nan)).ffill().values
    earn = np.zeros(len(c), bool)
    if t in ST and (ed := pd.read_pickle(f"dd_cache/.data/earn_{t}.pkl")) is not None:  # reaction day, as in big_moves.py
        p = [cal.searchsorted(ts.tz_localize(None).normalize(), "right" if ts.hour >= 12 else "left") for ts in ed[ed["Reported EPS"].notna()].index]
        earn[[k for k in p if 0 < k < len(c)]] = True
    egap = pd.Series(earn & (o / np.r_[np.nan, c[:-1]] - 1 <= -.1)).rolling(252, min_periods=1).max().values > 0
    D[t] = dict(o=o, h=h, l=l, c=c, rs=rs, dd=dd, tr=tr, fast=np.arange(len(c)) - hiday <= 196, egap=egap)


def band(dd, bands):
    """upper edge of the band dd falls in, or nan if above the first edge"""
    k = np.searchsorted(-np.array(bands), -dd, side="right") - 1
    return np.where((k >= 0) & (k < len(bands) - 1), np.array(bands)[np.clip(k, 0, len(bands) - 1)], np.nan)


def entries(t, x, k, idx):
    """every entry label that fires on day k"""
    lv = band(x["dd"][k], BI if idx else BS)
    if np.isnan(lv):
        return []
    return [f"{lv:.0%} {tg} | {rg} | {f}" for tg, s in x["tr"].items() if s[k] for rg, rm in REG.items() if rm[k]
            for f in FILT if f == "any" or not (idx or not x["fast"][k] or x["egap"][k])]


rows = []
for t, x in D.items():
    idx = t in ("SPY", "QQQ")
    for k in np.flatnonzero(np.any(list(x["tr"].values()), axis=0)):
        if not (504 <= k < len(cal) - M - 1 and cal[k].year >= 1999) or np.isnan(x["o"][k + 1]):
            continue
        en = entries(t, x, k, idx)
        if en:
            b = exits(x["o"], x["h"], x["l"], k, 42, -.2, TI if idx else TS)
            r42 = (x["c"][k + 42] / x["o"][k + 1] - 1) * 100
            rows += [(t, k, cal[k].year, idx, float(e.split("%")[0]) / 100, e, *b, r42) for e in en]
r = pd.DataFrame(rows, columns=["t", "i", "yr", "idx", "lv", "entry", "best", "g1", "g2", "g3", "g4", "r42"])
r["late"] = r.yr >= 2013
NY = 2026 - 1999 + 1
pd.set_option("display.width", 250)


def rank(z, nmin, key):
    """per entry: n, per year, median best high 42d, % hitting each target before -20%, 42d mean; both halves must clear 35% on key"""
    g = z.groupby("entry")
    s = pd.concat([g.size().rename("n"), (g.size() / NY).rename("/yr"), g.best.median().rename("best"),
                   g[["g1", "g2", "g3", "g4"]].mean(), g.r42.mean().rename("r42"),
                   z[~z.late].groupby("entry")[key].mean().rename(f"{key} 99-12"), z[z.late].groupby("entry")[key].mean().rename(f"{key} 13-26")], axis=1)
    s = s[(s.n >= nmin) & (s[f"{key} 99-12"] >= 35) & (s[f"{key} 13-26"].fillna(100) >= 35)]  # walk-forward: no late half yet
    return s.sort_values(key, ascending=False).round(1)


KEY = {-.2: "g1", -.25: "g1", -.3: "g2", -.4: "g2", -.5: "g3"}  # what a drop that deep can be expected to give: +10 / +20 / +30%
print("step 1: per drop band, the drop situation + buy-back signal, ranked by the band's key target; 42d window\n"
      "best = median best high; g1-g4 = % hitting +10/+20/+30/+40% (index +5/+10/+15/+20%) before a -20% low")
TOP = {}
for lv, key in KEY.items():
    S = rank(r[~r.idx & (r.lv == lv)], 40, key)
    TOP[lv] = S.index[:3]
    base = r[r.entry == f"{lv:.0%} RSI(14) first < 30 | any market | any"]
    print(f"\nstocks {lv:.0%} band, key {key}  (baseline RSI(14) first < 30, any market: n {len(base)}, best {base.best.median():.0f}, "
          f"g1 {base.g1.mean():.0f} g2 {base.g2.mean():.0f} g3 {base.g3.mean():.0f})")
    print(S.head(6).to_string())
I = rank(r[r.idx], 8, "g1")
print("\nSPY + QQQ, key +5%\n" + I.head(8).to_string())

EX = {"hold 42d": dict(n=42), "hold 63d": dict(n=63), "+10% / -20% stop": dict(tp=.1, sl=-.2), "+20% / -20% stop": dict(tp=.2, sl=-.2),
      "+30% / -20% stop": dict(tp=.3, sl=-.2), "+20%, no stop": dict(tp=.2), "+30%, no stop": dict(tp=.3), "+40%, no stop": dict(tp=.4),
      "RSI(14) > 70": dict(rx=70), "+30% or RSI(14) > 70": dict(tp=.3, rx=70)}


def trades(z, kw):
    """realized % and days per signal (max 63d)"""
    out = []
    for _, e in z.drop_duplicates(["t", "i"]).iterrows():
        x = D[e.t]
        p, j = ride(x["o"], x["h"], x["l"], x["c"], x["rs"], e.i, **kw)
        out.append(((p / x["o"][e.i + 1] - 1) * 100, j - e.i, e.late))
    return np.array(out)


print("\nstep 2: exits on the top 2 entries per band, per trade (max 63d): n / mean / med / win / >= +10% / >= +20% / days / mean 99-12 | 13-26")
for lv, top in TOP.items():
    for en in top[:2]:
        print(f"\n{en}")
        for lab, kw in EX.items():
            o_ = trades(r[r.entry == en], kw)
            x, lt = o_[:, 0], o_[:, 2] == 1
            print(f"  {lab:<24}{len(x):>5}{x.mean():>7.1f}{np.median(x):>6.1f}{(x > 0).mean() * 100:>5.0f}{(x >= 10).mean() * 100:>5.0f}"
                  f"{(x >= 20).mean() * 100:>5.0f}{o_[:, 1].mean():>5.0f}  {x[~lt].mean():5.1f} | {x[lt].mean():5.1f}")

sp = px["SPY"].Close.reindex(cal).pct_change().fillna(0).values


def system(z, kw, slots, start="1999"):
    """portfolio: slots of 1/slots, signals by date (deepest drop first on a tie) while a slot is free and the stock not held"""
    ret, inv, busy, out = np.zeros(len(cal)), np.zeros(len(cal)), {}, []
    for _, e in z.sort_values(["i", "lv"]).drop_duplicates(["t", "i"]).iterrows():
        busy = {k: v for k, v in busy.items() if v > e.i}
        if len(busy) >= slots or e.t in busy:
            continue
        x = D[e.t]
        p_, j = ride(x["o"], x["h"], x["l"], x["c"], x["rs"], e.i, **kw)
        busy[e.t] = j
        out.append((p_ / x["o"][e.i + 1] - 1) * 100)
        p = np.r_[x["o"][e.i + 1], x["c"][e.i + 1:j], p_]
        ret[e.i + 1:j + 1] += (p[1:] / p[:-1] - 1) / slots
        inv[e.i + 1:j + 1] += 1 / slots
    s0 = cal.searchsorted(pd.Timestamp(start))
    p = pd.Series(np.nan_to_num(ret[s0:]), cal[s0:])
    eq, eq2 = (1 + p).cumprod(), (1 + p + (1 - inv[s0:]) * sp[s0:]).cumprod()  # idle cash 0 | idle in SPY
    cg = lambda e_: (e_.iloc[-1] ** (252 / len(p)) - 1) * 100
    dd_ = lambda e_: (e_ / e_.cummax() - 1).min() * 100
    yr = (1 + p).groupby(p.index.year).prod() - 1
    return np.array(out), inv[s0:].mean() * 100, cg(eq), dd_(eq), cg(eq2), dd_(eq2), (yr < 0).sum(), len(yr)


for start in ("1999", "2013"):
    e_ = (1 + pd.Series(sp[cal.searchsorted(pd.Timestamp(start)):])).cumprod()
    print(f"\nSPY {start}-2026: CAGR {(e_.iloc[-1] ** (252 / len(e_)) - 1) * 100:.1f}%, DD {(e_ / e_.cummax() - 1).min() * 100:.0f}%")
# walk-forward: the top entries per band picked on 1999-2012 only, then traded 2013-2026
WF = {lv: rank(r[~r.idx & ~r.late & (r.lv == lv)], 20, key).index[:2] for lv, key in KEY.items()}
print("\nwalk-forward pick (1999-2012):", {f"{k:.0%}": list(v) for k, v in WF.items()})
print("\nstep 3: all bands as one system: per trade mean / win / >= +10% / >= +20%, trades per year, invested %, "
      "CAGR / DD idle cash | idle in SPY, losing years")
for lab, pick, start in [("full-sample pick", TOP, "1999"), ("walk-forward pick", WF, "2013")]:
    for k_ in (1, 2):
        z = r[~r.idx & r.entry.isin([e for v in pick.values() for e in v[:k_]]) & (r.yr >= int(start))]
        for ex in ("RSI(14) > 70", "+20% / -20% stop", "+30%, no stop", "+30% or RSI(14) > 70", "hold 63d"):
            for slots in (5, 10):
                o_, inv, c0, d0, c1, d1, ly, ny = system(z, EX[ex], slots, start)
                print(f"  {lab:<18} top {k_} {ex:<22}{slots:>3} slots  n {len(o_):>4} {o_.mean():6.1f}% win {(o_ > 0).mean() * 100:3.0f}"
                      f" >=10 {(o_ >= 10).mean() * 100:3.0f} >=20 {(o_ >= 20).mean() * 100:3.0f}  /yr {len(o_) / (2027 - int(start)):4.1f}"
                      f"  inv {inv:3.0f}%  {c0:5.1f}% {d0:4.0f}% | {c1:5.1f}% {d1:4.0f}%  losing yrs {ly}/{ny}")

print("\nfiring in the last 10 days (top entries per band, top 5 index)")
want = {e for v in TOP.values() for e in v} | set(I.index[:5])
for t, x in D.items():
    for k in range(len(cal) - 10, len(cal)):
        for e in set(entries(t, x, k, t in ("SPY", "QQQ"))) & want:
            print(f"  {cal[k].date()} {t:<6} {e}")
