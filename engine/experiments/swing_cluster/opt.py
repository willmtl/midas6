"""Fast portfolio sim: cash in T-bills, K slots of 1/K equity, entry variants (indicators), +tgt limit / max hold exit."""
import pandas as pd, numpy as np
D = pd.read_pickle("opt.pkl"); days, S, F, tb = D["days"], D["S"], D["F"], D["tb"]
sc, sh, vix, nsig = D["spy_c"], D["spy_h"], D["vix"], D["nsig"]
N = len(days); di = {d: i for i, d in enumerate(days)}
S = S[S.d.isin(di)].copy(); S["i"] = S.d.map(di)
def entry_day(tk, i, how, wait=10):
    f = F[tk]; c, h, r = f["c"], f["h"], f["rsi"]
    for k in range(i, min(i + wait + 1, N - 2)):
        if how == "now": ok = k == i
        elif how == "stock_up": ok = k > i and c[k] > h[k-1]                       # stock closes above prior day's high
        elif how == "spy_up": ok = sc[k] > sc[k-1] * 1.01                         # SPY up >1% day
        elif how == "spy_5dhi": ok = sc[k] >= np.nanmax(sh[k-5:k])                # SPY closes at/above its 5-day high
        elif how == "vix_off": ok = vix[k] <= 0.9 * np.nanmax(vix[max(0,k-10):k+1])  # VIX 10% off its 10-day peak
        elif how == "fade": ok = nsig[k] <= 0.5 * nsig[max(0, k-15):k+1].max()    # cluster count half its 15-day peak
        elif how == "rsi30": ok = k > i and r[k] > 30 and r[k-1] <= 30              # RSI crosses back above 30
        elif how == "stock_up+vix_off": ok = k > i and c[k] > h[k-1] and vix[k] <= 0.9 * np.nanmax(vix[max(0,k-10):k+1])
        else: raise ValueError(how)
        if ok and np.isfinite(f["o"][k+1]): return k + 1
    return None
def trades(how, cl, tgt, mh, wait=10):
    out = []
    for r in S[S.clus >= cl].itertuples():
        j = entry_day(r.tk, r.i, how, wait)
        if j is None: continue
        f = F[r.tk]; e = f["o"][j]; path = []
        for k in range(j, min(j + mh, N)):
            if k > j - 1 and f["h"][k] >= e*(1+tgt): path.append(max(e*(1+tgt), f["o"][k]) / e); break
            v = f["c"][k] / e
            path.append(v if np.isfinite(v) else (path[-1] if path else 1.0))
        out.append((j, r.tk, r.clus, np.array(path)))
    out.sort(key=lambda x: (x[0], -x[2])); return out
def port(T, K, cap=1.0):
    cash, pos, eq = 1.0, [], np.ones(N); by = {}
    for t in T: by.setdefault(t[0], []).append(t)
    held = set()
    for k in range(N):
        cash *= 1 + tb[k]
        for t in by.get(k, []):
            if len(pos) >= K or t[1] in held: continue
            tot = cash + sum(p["amt"]*p["path"][min(k - p["j"] - 1, len(p["path"])-1)] if k > p["j"] else p["amt"] for p in pos)
            inv = sum(p["amt"]*p["path"][min(k-p["j"]-1, len(p["path"])-1)] if k > p["j"] else p["amt"] for p in pos)
            amt = min(tot / K, cap*tot - inv, cash)
            if amt <= 0.002*tot: continue
            cash -= amt; pos.append(dict(j=k, amt=amt, path=t[3], tk=t[1])); held.add(t[1])
        val = 0.0; keep = []
        for p in pos:
            n = k - p["j"]
            if n >= len(p["path"]) - 1:
                cash += p["amt"]*p["path"][-1]; held.discard(p["tk"]); continue
            val += p["amt"]*p["path"][n]; keep.append(p)
        pos = keep
        eq[k] = cash + val
    return pd.Series(eq, index=days)
def st(e, a="2008-01-01"):
    e = e[e.index >= a]; r = e.pct_change().dropna(); rf = pd.Series(tb, index=days).reindex(r.index)
    y = len(r)/252; x = r - rf
    return dict(cagr=100*((e.iloc[-1]/e.iloc[0])**(1/y)-1), sharpe=r.mean()/r.std()*np.sqrt(252), xs_sharpe=x.mean()/x.std()*np.sqrt(252),
                maxdd=100*(e/e.cummax()-1).min(), vol=100*r.std()*np.sqrt(252))
if __name__ == "__main__":
    rows = []
    for how in ("now", "stock_up", "spy_up", "spy_5dhi", "vix_off", "fade", "rsi30", "stock_up+vix_off"):
        T = trades(how, 10, .10, 63)
        win = np.mean([t[3][-1] > 1 for t in T])
        for K in (10, 20):
            e = port(T, K); s = st(e); s21 = st(e, "2021-01-01")
            rows.append(dict(entry=how, K=K, n=len(T), win=100*win, **{k: round(v, 2) for k, v in s.items()}, sh21=round(s21["sharpe"], 2), dd21=round(s21["maxdd"], 1)))
            print(rows[-1], flush=True)
    pd.DataFrame(rows).to_pickle("opt_entry.pkl")
