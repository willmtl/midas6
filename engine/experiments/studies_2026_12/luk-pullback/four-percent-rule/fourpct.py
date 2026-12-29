"""Luk's selection / entry / stop / exit ideas on the live 4% rule (scanner BUY 4%-day rules -> first close <= 97% of the signal close within 10
sessions -> next open; +20% limit or 21 sessions, no stop). usage: fourpct.py <panel.npz> <midas6 checkout>
Universe: S&P 500 members on the date, top 100 by the prior year's mean dollar volume (stand-in for pit_top). 10 bp round trip."""
import sys, re, os, numpy as np, pandas as pd, port
src = open(sys.argv[2] + "/backend/swing_scanner.py").read(); ns = dict(np=np, pd=pd, os=os)
a = src.index("up = lambda"); exec(src[a:src.index("def atm_iv")] + src[src.index("def scan("):src.index('if __name__')], ns); scan = ns["scan"]
p = port.load(sys.argv[1]); D = p.days; yr = D.year.values; n = len(D)
rk = np.zeros(p.c.shape, bool)
for y in range(2010, 2027):
    m = np.nanmean(np.where(yr[:, None] == y - 1, p.dv, np.nan), axis=0); m = np.nan_to_num(m, nan=-1); m[~p.mem[np.flatnonzero(yr == y)[0]]] = -1
    rk[np.ix_(yr == y, np.argsort(-m)[:100])] = True
q = pd.Series(p.etf["QQQ"][1]); w = pd.Series(p.etf["IWM"][1]); iwm = ((w / w.shift(20)) < (q / q.shift(20))).values
C = pd.DataFrame(p.c); m63 = p.score["m63"]; pct = pd.DataFrame(np.where(rk, m63, np.nan)).rank(axis=1, pct=True).values; pc12 = pd.DataFrame(np.where(rk, p.score["m252x21"], np.nan)).rank(axis=1, pct=True).values
run = (C / C.shift(126) - 1).rolling(252, min_periods=60).max().values
def ex(k, i, tp=.2, H=21, stop=None, ema=None, half=False):
    """entered at open i+1; returns net return, sessions held. stop checked before the target in a bar"""
    o, h, l, c = p.o[:, k], p.h[:, k], p.l[:, k], p.c[:, k]; e = o[i + 1]; last = e
    s = None if stop is None else (l[i] if stop == "low" else e * (1 - stop))
    if s is not None and s >= e: s = e * .98
    for j in range(i + 1, i + 1 + H):
        if j >= n: return np.nan, 0
        if not np.isfinite(c[j]): return last / e - 1 - .001, j - i
        if s is not None and l[j] <= s: return min(o[j], s) / e - 1 - .001, j - i
        if tp and h[j] >= e * (1 + tp): return max(o[j], e * (1 + tp)) / e - 1 - .001, j - i
        if ema is not None and c[j] < ema[j, k] and c[j - 1] >= ema[j - 1, k] and j > i + 1: return c[j] / e - 1 - .001, j - i
        last = c[j]
    return c[j] / e - 1 - .001, H
R = []
for k in range(len(p.T)):
    s = pd.Series(p.c[:, k], D).dropna()
    if len(s) < 320: continue
    for d, _, lab, dd, rs, ret in scan(p.T[k], s, len(s)):
        t = D.get_loc(pd.Timestamp(d))
        if "4% day" not in lab or not rk[t, k] or t < 252 or t + 34 >= n: continue
        c, l, h, o = p.c[:, k], p.l[:, k], p.h[:, k], p.o[:, k]; f = lambda ok, a=1, b=11: next((j for j in range(t + a, t + b) if ok(j)), None)
        pb = f(lambda j: c[j] <= .97 * c[t])
        E = {"live": pb, "next open": t,
             "reclaim 9EMA after dip": f(lambda j: l[j] < p.e9[j, k] and c[j] > p.e9[j, k] and c[j] > o[j]),
             "reclaim 21EMA after dip": f(lambda j: l[j] < p.e21[j, k] and c[j] > p.e21[j, k] and c[j] > o[j]),
             "live dip, then close > prior high": None if pb is None else next((j for j in range(pb + 1, pb + 6) if c[j] > h[j - 1]), None),
             "live dip, then close > 9EMA": None if pb is None else next((j for j in range(pb, pb + 6) if c[j] > p.e9[j, k]), None)}
        base = dict(t=p.T[k], sig=D[t], k=k, i=t, rs3=pct[t, k], rs12=pc12[t, k], big_run=run[t, k] >= 1, sec_top=p.sectop[t, k], iwm_lags=iwm[t], under50=c[t] < p.e50[t, k])
        for nm, i in E.items():
            if i is not None and i + 23 < n and np.isfinite(o[i + 1]): r, H = ex(k, i); R.append({**base, "entry": nm, "j": i, "r": r * 100, "hold": H})
R = pd.DataFrame(R).dropna(subset=["r"]); per = lambda s: np.select([s.dt.year <= 2016, s.dt.year <= 2023], ["2010-16", "2017-23"], "2024-26"); R["p"] = per(R.sig)
L = R[R.entry == "live"].copy(); pd.set_option("display.width", 250)
def show(d, lab):
    out = [lab.ljust(46)]
    for q_ in ("2010-16", "2017-23", "2024-26"):
        x = d[d.p == q_].r; k = max(1, round(len(x) * .05)) if len(x) else 0
        out.append("%4d %6.1f %6.1f %4.0f%%/%3.0f%% %6.1f" % (len(x), x.mean(), x.median(), (x >= 19).mean() * 100, (x <= -10).mean() * 100, x.sort_values().iloc[:-k].mean() if len(x) > 5 else np.nan) if len(x) else " " * 34)
    x = d.r; mm = d.groupby(d.sig.dt.to_period("M")).r.mean(); out.append("all n%4d mean %5.1f per-session %.2f worst %.0f months %d" % (len(x), x.mean(), x.sum() / d.hold.sum(), x.min(), len(mm))); print(" | ".join(out))
print("each period: n, mean %, median %, big win/big loss, mean without best 5%"); print("\nENTRIES")
for e, d in R.groupby("entry", sort=False): show(d, e)
print("\nSTOCK SELECTION on live trades")
for nm, m in {"3m strength: top half": L.rs3 >= .5, "3m strength: bottom half": L.rs3 < .5, "3m strength: bottom fifth": L.rs3 < .2, "12m strength: top half": L.rs12 >= .5, "12m strength: bottom half": L.rs12 < .5, "sector in top 3": L.sec_top, "sector not in top 3": ~L.sec_top,
              "doubled in 6m within past year (fake-out risk)": L.big_run, "never doubled": ~L.big_run, "IWM lags QQQ": L.iwm_lags, "IWM leads QQQ": ~L.iwm_lags}.items(): show(L[m], nm)
print("\nSTOPS AND EXITS on live trades")
def var(lab, **a):
    if a.get("ema") is not None: a["ema"] = getattr(p, a["ema"])
    d = L.copy(); z = [ex(int(k), int(j), **a) for k, j in zip(d.k, d.j)]; d["r"], d["hold"] = [x[0] * 100 for x in z], [x[1] for x in z]; show(d.dropna(subset=["r"]), lab)
    return d.r
for lab, a in {"live exit": {}, "stop under entry-signal day low": dict(stop="low"), "stop -5%": dict(stop=.05), "stop -10%": dict(stop=.1), "stop -15%": dict(stop=.15), "sell on close back under 9EMA": dict(ema="e9"), "sell on close back under 21EMA": dict(ema="e21"),
               "no target, close under 9EMA or 42 sessions": dict(tp=None, ema="e9", H=42), "no target, close under 21EMA or 42 sessions": dict(tp=None, ema="e21", H=42), "no target, 21 sessions": dict(tp=None), "target 30%": dict(tp=.3)}.items(): var(lab, **a)
L.to_csv(os.path.expanduser("~/luk/fourpct_trades.csv"), index=False)
