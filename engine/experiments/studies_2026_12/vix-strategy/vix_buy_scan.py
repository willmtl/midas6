"""Round 6: is any VIX state a good time to BUY? Discovery = before 2013, holdout = 2013 on.
Edge = mean forward return when the state is on minus all days (percent). p = one-sided, circular-shift placebo
(tests whether buying in the state beats buying on random dates with the same clustering). Holdout uses the
direction found in discovery. Entry at the signal close; also entry one day later. Dividends included.
Usage: python vix_buy_scan.py DATA_DIR OUT_CSV"""
import sys, json, numpy as np, pandas as pd
D, OUT = sys.argv[1:3]
def load(n, adj=True):
    r = json.load(open(f"{D}/{n}.json"))["chart"]["result"][0]; q = r["indicators"]
    s = pd.Series(q["adjclose"][0]["adjclose"] if adj and "adjclose" in q else q["quote"][0]["close"], pd.to_datetime(np.array(r["timestamp"]) + r["meta"]["gmtoffset"], unit="s").normalize(), dtype=float).dropna()
    s = s[~s.index.duplicated()]; return s[s.index < "2026-12-28"]
v = load("VIX"); ix = v.index; g = lambda n: load(n).reindex(ix).ffill(limit=3)
v3, v9, vv, vxn, q, spx = g("VIX3M"), g("VIX9D"), g("VVIX"), g("VXN"), g("NDX"), g("GSPC")
m20, sd20 = v.rolling(20).mean(), v.rolling(20).std(); z = (v - m20) / sd20; ts = v / v3
rv = np.log(spx).diff().rolling(20).std() * 252**.5 * 100; rk = v.rolling(252).rank(pct=True); hi20 = v.rolling(20).max()
c = lambda s, *n: s.astype(float).where(pd.concat(n, axis=1).notna().all(axis=1))
S = {
 "VIX>30": c(v > 30, v), "VIX<13": c(v < 13, v), "VIX z>2 (sharp spike)": c(z > 2, z), "VIX z<-1.5 (sharp drop)": c(z < -1.5, z),
 "VIX 1-day jump>15%": c(v.pct_change() > .15, v.shift()), "VIX 1-day fall>10%": c(v.pct_change() < -.10, v.shift()),
 "VIX 5-day fall>20%": c(v.pct_change(5) < -.2, v.shift(5)), "VIX down 30% from 20d high": c(v < .7 * hi20, hi20),
 "VIX top 10% of year": c(rk > .9, rk), "VIX bottom 10% of year": c(rk < .1, rk),
 "z crossed back below 2": c((z < 2) & (z.shift() >= 2), z.shift()), "VIX closes below 20d avg after 5d above": c((v < m20) & ((v > m20).shift().rolling(5).sum() == 5), m20.shift(5)),
 "backwardation": c(ts > 1, ts), "backwardation just ended": c((ts < 1) & (ts.shift() >= 1), ts.shift()), "steep contango (<.82)": c(ts < .82, ts),
 "VIX9D>1.1xVIX": c(v9 > 1.1 * v, v9), "VVIX>120": c(vv > 120, vv), "VVIX falls >8% 1d": c(vv.pct_change() < -.08, vv.shift()),
 "VIX>realized+6": c(v - rv > 6, rv), "VIX<realized": c(v < rv, rv),
 "stocks & VIX both up 1d >0.5%/3%": c((spx.pct_change() > .005) & (v.pct_change() > .03), v.shift()),
 "new 20d low in S&P, VIX no new 20d high": c((spx <= spx.rolling(20).min()) & (v < .9 * hi20), hi20),
 "Nasdaq fear gap: VXN/VIX top 10% yr": c((vxn / v).rolling(252).rank(pct=True) > .9, (vxn / v).shift(251)),
}
rng = np.random.default_rng(0)
def edge(s, f, lo, hi, n=1000, sign=None):
    d = pd.DataFrame({"s": s, "f": f}).dropna(); d = d[(d.index >= lo) & (d.index < hi)]
    if len(d) < 400 or d.s.sum() < 15: return None
    s_, f_ = d.s.values, d.f.values; e = f_[s_ > 0].mean() - f_.mean(); sg = sign or (1 if e > 0 else -1); T = len(s_)
    F = np.fft.rfft(f_ - f_.mean()); cc = np.fft.irfft(np.conj(np.fft.rfft(s_)) * F, T) / s_.sum()     # every circular shift
    ok = np.arange(T); ok = (ok > 60) & (ok < T - 60); return dict(n=int(s_.sum()), edge=100 * e, p=float((sg * cc[ok] >= sg * e).mean()), sign=sg)
R = []
for tk in ["NDX", "RUT", "GSPC", "XLK", "XLF", "XLE", "XLV", "XLI", "XLP", "XLU", "XLB", "XLY", "SMH", "IWN"]:
    p = load(tk).reindex(ix)
    for H in (1, 5, 20, 60):
        f, fl = p.shift(-H) / p - 1, p.shift(-H - 1) / p.shift(-1) - 1
        for k, s in S.items():
            a = edge(s, f, "1990", "2013"); 
            if not a: continue
            b = edge(s, f, "2013", "2100", sign=a["sign"]); l = edge(s, fl, "1990", "2100", sign=a["sign"])
            if b: R.append(dict(asset=tk, H=H, signal=k, n1=a["n"], edge1=a["edge"], p1=a["p"], n2=b["n"], edge2=b["edge"], p2=b["p"], edge_lag=l["edge"], p_lag=l["p"]))
R = pd.DataFrame(R); R.to_csv(OUT, index=False); pd.set_option("display.width", 220, "display.max_colwidth", 45, "display.max_rows", 200)
M = R[R.asset.isin(["NDX", "GSPC", "RUT"])]; sel = M[M.p1 < .05]
print(f"index tests {len(M)}; discovery p<.05: {len(sel)}; of those holdout p<.05: {(sel.p2 < .05).sum()} (chance ~{.05 * len(sel):.1f}); same sign {(np.sign(sel.edge1) == np.sign(sel.edge2)).mean():.0%}")
print(sel.sort_values("p2").round(3).head(30).to_string())
print("\nNasdaq-100, 20 days, all signals"); print(R[(R.asset == "NDX") & (R.H == 20)].round(2).to_string())
A = R[~R.asset.isin(["GSPC"])]; piv = A[(A.p1 < .1) & (A.p2 < .1)].groupby(["signal", "H"]).asset.agg(["count", lambda x: ",".join(x)]); print("\nassets passing both halves at 10%"); print(piv.sort_values("count", ascending=False).head(15).to_string())
