"""Bounce system search: drawdown x trigger x market regime x stock filter, on single stocks and on SPY / QQQ.
Goal: capture the bounce, not an arbitrary X-day return. Step 1 ranks every entry by best high (hindsight) and targets
hit before a -20% low, plus 42d return; kept only if both 1999-2012 and 2013-2026 are positive and n >= 60 (stocks).
Step 2 runs real exits (targets, RSI(14) > 70, stops, holds; max 63d) on the best entries, per trade and as a portfolio
(stocks: 10 slots of 10%; index: all in), vs SPY. Same 68 survivors (flatters crash buys), no costs.
Run: deck-stack exec backend -- python bounce_system.py
"""
import numpy as np
import pandas as pd
import yfinance as yf

from exits import exits

ST = ("AAPL MSFT NVDA GOOGL META V MA CSCO ORCL INTC IBM ADBE CRM AMD QCOM TXN AVGO AMZN TSLA HD MCD NKE SBUX LOW TGT F GM "
      "NFLX DIS CMCSA BRK-B JPM GS MS BAC C WFC AXP UNH JNJ MRK ABBV PFE LLY BMY AMGN GILD TMO ABT MDT CVS XOM CVX PG KO "
      "PEP COST WMT BA CAT GE MMM HON LMT RTX UPS T VZ").split()
M, SLOTS = 63, 10
px = yf.download(ST + ["QQQ", "SPY", "^VIX"], start="1996-01-01", auto_adjust=True, progress=False, group_by="ticker")
cal = px["SPY"].Close.dropna().index
CL = pd.DataFrame({t: px[t].Close.reindex(cal) for t in ST})
q = px["QQQ"].Close.reindex(cal)
qdd = (q / q.rolling(252, min_periods=1).max() - 1).values
vix = px["^VIX"].Close.reindex(cal).values
breadth = (CL > CL.rolling(50).mean()).sum(1).values / CL.notna().sum(1).clip(lower=1).values * 100
REG = {"any market": np.ones(len(cal), bool), "QQQ <= -15%": qdd <= -.15, "QQQ > -15%": qdd > -.15, "VIX > 30": vix > 30,
       "breadth <= 25%": breadth <= 25}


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

rows = []
for t, x in D.items():
    idx = t in ("SPY", "QQQ")
    for lv in ((-.1, -.15, -.2, -.3) if idx else (-.3, -.4, -.5)):
        for tg, s in x["tr"].items():
            for i in np.flatnonzero(s & (x["dd"] <= lv)):
                if not (504 <= i < len(cal) - M - 1 and cal[i].year >= 1999) or np.isnan(x["o"][i + 1]):
                    continue
                for rg, rm in REG.items():
                    if not rm[i]:
                        continue
                    for f in FILT:
                        if f != "any" and (idx or not x["fast"][i] or x["egap"][i]):
                            continue
                        b = exits(x["o"], x["h"], x["l"], i, 42, -.2, (.1, .2, .3) if not idx else (.05, .1, .2))
                        rows.append((t, i, cal[i].year, idx, f"{lv:.0%} {tg} | {rg} | {f}", *b, (x["c"][i + 42] / x["o"][i + 1] - 1) * 100))
r = pd.DataFrame(rows, columns=["t", "i", "yr", "idx", "entry", "best", "g1", "g2", "g3", "r42"])
r["late"] = r.yr >= 2013


def rank(z, nmin):
    g = z.groupby("entry")
    s = pd.concat([g.size().rename("n"), g.t.nunique().rename("stk"), g.best.median().rename("best"), g.g1.mean().rename("g1"),
                   g.g2.mean().rename("g2"), g.g3.mean().rename("g3"), g.r42.mean().rename("r42"),
                   g.apply(lambda y: (y.r42 <= -20).mean() * 100).rename("<=-20"),
                   z[~z.late].groupby("entry").r42.mean().rename("99-12"), z[z.late].groupby("entry").r42.mean().rename("13-26")], axis=1)
    s = s[(s.n >= nmin) & (s["99-12"] > 0) & (s["13-26"] > 0)]
    return s.assign(worst=s[["99-12", "13-26"]].min(1)).sort_values("worst", ascending=False).round(1)


pd.set_option("display.width", 250)
print("step 1, stocks: entries ranked by the worse half's 42d mean; best = median best high 42d; g1/g2/g3 = % hitting +10/+20/+30% before -20%")
S = rank(r[~r.idx], 60)
print(S.head(20).to_string())
print("\nstep 1, SPY + QQQ: g1/g2/g3 = +5/+10/+20%")
I = rank(r[r.idx], 8)
print(I.head(12).to_string())

sp = px["SPY"].Close.reindex(cal).pct_change().loc["1999":].fillna(0).values
EX = {"hold 21d": dict(n=21), "hold 42d": dict(n=42), "hold 63d": dict(n=63), "hold 42d, -20% stop": dict(n=42, sl=-.2),
      "hold 63d, -30% stop": dict(n=63, sl=-.3), "+20% or 63d": dict(tp=.2), "+30% or 63d": dict(tp=.3), "+40% or 63d": dict(tp=.4),
      "RSI(14) > 70 or 63d": dict(rx=70), "+30% or RSI > 70 or 63d": dict(tp=.3, rx=70)}
EXI = {"hold 21d": dict(n=21), "hold 42d": dict(n=42), "hold 63d": dict(n=63), "+5% or 63d": dict(tp=.05), "+10% or 63d": dict(tp=.1),
       "+15% or 63d": dict(tp=.15), "RSI(14) > 70 or 63d": dict(rx=70), "hold 63d, -15% stop": dict(n=63, sl=-.15)}


def system(z, kw, slots, start="1999"):
    """per trade realized %, days held, and the portfolio: slots of 1/slots, signals in date order while a slot is free"""
    ret, inv, busy, out = np.zeros(len(cal)), np.zeros(len(cal)), {}, []
    for _, e in z.drop_duplicates(["t", "i"]).sort_values("i").iterrows():
        x = D[e.t]
        px_, j = ride(x["o"], x["h"], x["l"], x["c"], x["rs"], e.i, **kw)
        out.append((px_ / x["o"][e.i + 1] - 1, j - e.i, e.late))
        busy = {k: v for k, v in busy.items() if v > e.i}
        if len(busy) >= slots or e.t in busy:
            continue
        busy[e.t] = j
        p = np.r_[x["o"][e.i + 1], x["c"][e.i + 1:j], px_]
        ret[e.i + 1:j + 1] += (p[1:] / p[:-1] - 1) / slots
        inv[e.i + 1:j + 1] += 1 / slots
    p = pd.Series(np.nan_to_num(ret), cal).loc[start:]
    eq = (1 + p).cumprod()
    eq2 = (1 + p + (1 - inv[-len(p):]) * sp[-len(p):]).cumprod()  # idle cash in SPY
    cg = lambda q_: (q_.iloc[-1] ** (252 / len(p)) - 1) * 100
    o_ = np.array(out)
    return o_, inv[-len(p):].mean() * 100, cg(eq), (eq / eq.cummax() - 1).min() * 100, cg(eq2), (eq2 / eq2.cummax() - 1).min() * 100


spe = (1 + pd.Series(sp)).cumprod()
print(f"\nSPY buy and hold: CAGR {(spe.iloc[-1] ** (252 / len(sp)) - 1) * 100:.1f}%, max DD {(spe / spe.cummax() - 1).min() * 100:.0f}%")
print("step 2: exits on the top entries; per trade mean / med / win / % >= +20% / days, then portfolio (idle cash 0 | idle in SPY)")
for z, top, ex, slots in [(r[~r.idx], S.index[:4], EX, SLOTS), (r[r.idx], I.index[:3], EXI, 1)]:
    for en in top:
        print(f"\n{en}")
        for lab, kw in ex.items():
            o_, inv, c0, d0, c1, d1 = system(z[z.entry == en], kw, slots)
            x = o_[:, 0] * 100
            print(f"  {lab:<26}{len(x):>5}{x.mean():>7.1f}{np.median(x):>6.1f}{(x > 0).mean() * 100:>5.0f}{(x >= 20).mean() * 100:>5.0f}"
                  f"{o_[:, 1].mean():>5.0f}  99-12 {x[o_[:, 2] == 0].mean():5.1f} 13-26 {x[o_[:, 2] == 1].mean():5.1f}"
                  f"  inv {inv:3.0f}%  CAGR {c0:5.1f}% DD {d0:4.0f}% | +SPY {c1:5.1f}% DD {d1:4.0f}%")

print("\nstep 3: SPY core, crash buys funded from it: union of the top K stock entries, RSI(14) > 70 or 63d exit, slot = 1/slots")
for K in (1, 3, 5, 10):
    for slots in (3, 5, 10):
        o_, inv, c0, d0, c1, d1 = system(r[~r.idx & r.entry.isin(S.index[:K])], EX["RSI(14) > 70 or 63d"], slots)
        print(f"  top {K:>2}, {slots:>2} slots  trades {len(o_):>4}  mean {o_[:, 0].mean() * 100:5.1f}%  inv {inv:3.0f}%  "
              f"CAGR {c1:5.1f}%  DD {d1:4.0f}%")
# walk-forward: entries picked on 1999-2012 only, traded 2013-2026 (the full-sample pick above is in-sample)
E = r[~r.idx & ~r.late].groupby("entry").r42.agg(["size", "mean"])
E = E[E["size"] >= 40].sort_values("mean", ascending=False)
spl = (1 + pd.Series(sp[-len(pd.Series(0, cal).loc["2013":]):])).cumprod()
print(f"\nstep 4, walk-forward 2013-2026 (SPY: CAGR {(spl.iloc[-1] ** (252 / len(spl)) - 1) * 100:.1f}%, DD {(spl / spl.cummax() - 1).min() * 100:.0f}%); "
      f"early top 5: {list(E.index[:5])}")
for K in (1, 3, 5, 10):
    for slots in (5, 10):
        o_, inv, c0, d0, c1, d1 = system(r[~r.idx & r.late & r.entry.isin(E.index[:K])], EX["RSI(14) > 70 or 63d"], slots, "2013")
        print(f"  top {K:>2}, {slots:>2} slots  trades {len(o_):>4}  mean {o_[:, 0].mean() * 100:5.1f}%  inv {inv:3.0f}%  "
              f"CAGR {c1:5.1f}%  DD {d1:4.0f}%")
print("\nfiring in the last 10 days (top 10 stock entries, top 5 index entries)")
for t, x in D.items():
    for k in range(len(cal) - 10, len(cal)):
        for en in list(S.index[:10]) + list(I.index[:5]):
            lv, rest = en.split(" ", 1)
            tg, rg, f = rest.split(" | ")
            if (t in ("SPY", "QQQ")) != (en in I.index) or not x["tr"][tg][k] or x["dd"][k] > float(lv[:-1]) / 100 or not REG[rg][k]:
                continue
            if f != "any" and (not x["fast"][k] or x["egap"][k]):
                continue
            print(f"  {cal[k].date()} {t:<6} {en}")
