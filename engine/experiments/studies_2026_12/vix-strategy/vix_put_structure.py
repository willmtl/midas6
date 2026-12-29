"""Round 2. (a) placebo on max drawdown for the skip rules, incl. without 2008.
(b) Use the VIX to pick WHAT to hold, not whether to: in the 'on' state use structure A, else B.
Structures are 28-day QQQ put ladders by delta; by put-call parity a covered call sold at 0.30 delta equals a
0.70-delta put, so 0.70 stands for 'assigned, selling calls' and STOCK for 'assigned, just hold the shares'.
Usage: python vix_put_structure.py DATA_DIR OUT_CSV   (same folder as vix_put_timing.py)"""
import sys, io, contextlib, numpy as np, pandas as pd
import importlib.util, pathlib
src = (pathlib.Path(__file__).parent / "vix_put_timing.py").read_text().split("pd.set_option")[0]
g = {"__name__": "x"}; exec(compile(src, "timing", "exec"), g)
df, S, ladder, ts, regime, rank1y, back, b = [g[k] for k in "df S ladder ts regime rank1y back b".split()]
v, spiked, hi10, m20, vrp = [g[k] for k in "v spiked hi10 m20 vrp".split()]
OUT = sys.argv[2]; rng = np.random.default_rng(1)
sh = lambda z: z.mean(-1) / z.std(-1) * 252**.5
def dd(z): e = np.cumprod(1 + z, -1); return 100 * (e / np.maximum.accumulate(e, -1) - 1).min(-1)
def cagr(z): return 100 * (np.prod(1 + z, -1)**(252 / z.shape[-1]) - 1)
print("(a) drawdown placebo: share of random-date versions with a drawdown at least as small")
rows = []
for k in ["OLD skip spiking regime", "1 sell only if VIX<VIX3M", "3 sell only if VIX9D<VIX", "4 sell only if VXN>realized vol"]:
    for lab, st in [("full", "1990"), ("2010on", "2010")]:
        d = df.assign(s=S[k]).dropna(subset=["s", "VXN", "IRX"]); d = d[d.index >= st]
        ent, M = ladder(d); w = d.s.values[ent]; rf = d.IRX.values / 25200; x = w @ M / 4 + rf
        W = np.stack([np.roll(w, o) for o in rng.integers(8, len(w) - 8, 1000)]); p = dd(W @ M / 4 + rf)
        rows.append(dict(rule=k, period=lab, dd=dd(x), always=dd(M.sum(0) / 4 + rf), placebo_med=np.median(p), p=(1 + (p >= dd(x)).sum()) / 1001))
A = pd.DataFrame(rows); print(A.round(3).to_string())
def stock(d, H=20):
    q = d.q.values; ent, M = ladder(d); K = np.zeros_like(M); r = d.IRX.values / 25200
    for j, i in enumerate(ent): K[j, i+1:i+H+1] = np.diff(q[i:i+H+1]) / q[i] - r[i+1:i+H+1]
    return K
states = {"VIX above its 1y median": b(rank1y > .5, rank1y), "VIX in bottom 20% of year": b(rank1y <= .2, rank1y),
  "VIX>VIX3M (backwardation)": b(ts >= 1, ts), "backwardation ended <10d ago": b(~back & (back.rolling(10).max() == 1), ts),
  "VIX spike faded 15%": b(spiked & (v < .85 * hi10), m20), "VXN below realized vol": b(vrp <= 0, vrp)}
out = []
for n, s in states.items():
    d = df.assign(s=s).dropna(subset=["s", "VXN", "IRX"]); rf = d.IRX.values / 25200
    L = {k: ladder(d, delta=k)[1] for k in (.16, .30, .70)}; L["stock"] = stock(d); ent = ladder(d)[0]; w = d.s.values[ent]
    off = rng.integers(8, len(w) - 8, 1000); W = np.stack([np.roll(w, o) for o in off])
    for a, c in [(.16, .30), (.30, .70), ("stock", .70), ("stock", .30)]:
        X = (L[a] - L[c]) / 4; B = L[c].sum(0) / 4; f = lambda u: u @ X + B
        on, pl, mix = f(w), W @ X + B, w.mean() * X.sum(0) + B; half = len(d) // 2
        p_hi = (1 + (sh(pl) >= sh(on)).sum()) / 1001
        out.append(dict(state=n, on_frac=w.mean(), on=a, off=c, sharpe=sh(on), mix_sharpe=sh(mix), cagr=cagr(on + rf), mix_cagr=cagr(mix + rf),
          dd=dd(on + rf), mix_dd=dd(mix + rf), p_better=p_hi, p_reverse=1 - p_hi, gain_h1=sh(on[:half]) - sh(mix[:half]), gain_h2=sh(on[half:]) - sh(mix[half:])))
O = pd.DataFrame(out); O.to_csv(OUT, index=False); print("\n(b)\n", O.round(3).to_string())
d = df.dropna(subset=["VXN", "IRX"]); rf = d.IRX.values / 25200
print("\nalways:"); 
for k in (.16, .30, .50, .70, "stock"):
    x = (stock(d) if k == "stock" else ladder(d, delta=k)[1]).sum(0) / 4; print(k, "sharpe %.2f cagr %.1f dd %.1f" % (sh(x), cagr(x + rf), dd(x + rf)))
