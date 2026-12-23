"""(1) rank cluster names within a day; (2) add index RSI2 mean-reversion stream (unhedged) to the T-bill book; (3) hedge only stock positions with IWM."""
from opt import *
import opt
px1 = pd.read_pickle("clus_px.pkl")
iwm = px1["IWM"].Close.reindex(days).ffill().values
meta = pd.concat([pd.read_pickle("clus3.pkl")[["tk","d","dd","vr"]], pd.read_pickle("clus_cap.pkl")[["tk","d","dd","vr"]]]).drop_duplicates(["tk","d"])
opt.S = S.merge(meta, on=["tk","d"], how="left")
def trades_r(key, tgt=.10, mh=63):
    T = trades("now", 10, tgt, mh)
    m = opt.S.set_index(["tk","i"]); out = []
    for j, tk, cl, p in T:
        r = m.loc[(tk, j-1)] if (tk, j-1) in m.index else None
        if isinstance(r, pd.DataFrame): r = r.iloc[0]
        sc_ = {"order": 0, "deep": r.dd if r is not None else 0, "shallow": -(r.dd) if r is not None else 0, "vol": -(r.vr) if r is not None else 0}[key]
        out.append((j, tk, sc_, p))
    out.sort(key=lambda x: (x[0], x[2])); return out
# RSI2 index mean reversion paths
def rsi(c, n):
    d = np.diff(c, prepend=np.nan); s = pd.Series(d); u = s.clip(lower=0).ewm(alpha=1/n).mean(); v = (-s.clip(upper=0)).ewm(alpha=1/n).mean(); return (100 - 100/(1+u/v)).values
def mr(tk, lo=10, mh=10):
    b = px1[tk].reindex(days); o, c = b.Open.values, b.Close.values
    r2 = rsi(c, 2); ma200 = pd.Series(c).rolling(200).mean().values; ma5 = pd.Series(c).rolling(5).mean().values
    out, k = [], 200
    while k < N - 2:
        if r2[k] < lo and c[k] > ma200[k]:
            j = k + 1; e = o[j]; path = []
            for m in range(j, min(j + mh, N)):
                path.append(c[m] / e)
                if c[m] > ma5[m]: break
            out.append((j, "MR_" + tk, 0, np.array(path))); k = j + len(path)
        else: k += 1
    return out
def book(T, K, pdy, v0, h, mrT=(), mrw=0.0):
    cash, pos, eq = 1.0, [], np.ones(N); by = {}
    for t in T: by.setdefault(t[0], []).append(("stk",) + t)
    for t in mrT: by.setdefault(t[0], []).append(("mr",) + t)
    held = set(); hs = 0.0
    for k in range(N):
        cash *= 1 + tb[k]
        if hs and k > 0: cash -= hs * (iwm[k] - iwm[k-1])
        cur = lambda p: p["amt"]*p["path"][min(k-p["j"]-1, len(p["path"])-1)] if k > p["j"] else p["amt"]
        new = 0
        for kind, j, tk, scr, path in sorted(by.get(k, []), key=lambda x: x[0] != "mr"):
            if tk in held: continue
            inv = sum(cur(p) for p in pos); tot = cash + inv
            if kind == "mr": amt = min(mrw * tot, cash)
            else:
                if sum(p["kind"] == "stk" for p in pos) >= K or new >= pdy: continue
                amt = min(tot / K * (min(1.0, v0 / vix[k-1]) if v0 else 1.0), cash); new += 1
            if amt <= 0.002*tot: continue
            cash -= amt; pos.append(dict(j=k, amt=amt, path=path, tk=tk, kind=kind)); held.add(tk)
        val = sval = 0.0; keep = []
        for p in pos:
            n = k - p["j"]
            if n >= len(p["path"]) - 1: cash += p["amt"]*p["path"][-1]; held.discard(p["tk"]); continue
            v = p["amt"]*p["path"][n]; val += v; sval += v if p["kind"] == "stk" else 0; keep.append(p)
        pos = keep; eq[k] = cash + val; hs = h * sval / iwm[k]
    return pd.Series(eq, index=days)
def show(name, e):
    s = st(e); sp = st(e[e.index < "2021-01-01"]); s21 = st(e, "2021-01-01")
    print(f"{name:60s} cagr {s['cagr']:5.2f} sharpe {s['sharpe']:.2f} xs {s['xs_sharpe']:.2f} dd {s['maxdd']:6.2f} vol {s['vol']:5.2f} | xs pre {sp['xs_sharpe']:.2f} 21+ {s21['xs_sharpe']:.2f}", flush=True)
if __name__ == "__main__":
    for key in ("order", "deep", "shallow", "vol"):
        show(f"cluster K20 2/day VIX IWM-hedge, rank {key}", book(trades_r(key), 20, 2, 20, 1.0))
    MR = {tk: mr(tk) for tk in ("SPY", "QQQ", "IWM")}
    for tk, T in MR.items():
        w = np.mean([t[3][-1] > 1 for t in T]); show(f"MR {tk} alone (n {len(T)}, win {100*w:.0f}%), 100% per trade", book([], 1, 0, None, 0, T, 1.0))
    allmr = sorted(sum(MR.values(), []), key=lambda x: x[0])
    show("MR SPY+QQQ+IWM, 33% each", book([], 1, 0, None, 0, allmr, 1/3))
    Tc = trades_r("deep")
    for mrw in (1/3, 0.5):
        show(f"cluster (K20 hedged) + MR 3 ETFs {mrw:.0%} each", book(Tc, 20, 2, 20, 1.0, allmr, mrw))
