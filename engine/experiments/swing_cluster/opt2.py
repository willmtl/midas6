from opt import *
import itertools
def port2(T, K, cap=1.0, per_day=99, v0=None, hedge=0.0):
    """cap: max fraction of equity in trades; per_day: max new entries a day; v0: slot x min(1, v0/VIX); hedge: short SPY = hedge x invested (T-bill on proceeds ignored)."""
    cash, pos, eq = 1.0, [], np.ones(N); by = {}
    for t in T: by.setdefault(t[0], []).append(t)
    held = set(); hs = 0.0   # SPY short shares (negative exposure)
    for k in range(N):
        cash *= 1 + tb[k]
        if hs and k > 0: cash -= hs * (sc[k] - sc[k-1])   # short P&L
        cur = lambda p: p["amt"]*p["path"][min(k-p["j"]-1, len(p["path"])-1)] if k > p["j"] else p["amt"]
        new = 0
        for t in by.get(k, []):
            if len(pos) >= K or t[1] in held or new >= per_day: continue
            inv = sum(cur(p) for p in pos); tot = cash + inv
            slot = tot / K * (min(1.0, v0 / vix[k-1]) if v0 else 1.0)
            amt = min(slot, cap*tot - inv, cash)
            if amt <= 0.002*tot: continue
            cash -= amt; pos.append(dict(j=k, amt=amt, path=t[3], tk=t[1])); held.add(t[1]); new += 1
        val = 0.0; keep = []
        for p in pos:
            n = k - p["j"]
            if n >= len(p["path"]) - 1: cash += p["amt"]*p["path"][-1]; held.discard(p["tk"]); continue
            val += p["amt"]*p["path"][n]; keep.append(p)
        pos = keep; eq[k] = cash + val
        hs = hedge * val / sc[k] if hedge else 0.0
    return pd.Series(eq, index=days)
if __name__ == "__main__":
    rows = []
    cache = {}
    for tgt, mh in itertools.product((.05, .08, .10), (10, 21, 63)):
        cache[(tgt, mh)] = trades("now", 10, tgt, mh)
    for (tgt, mh), T in cache.items():
        for K, cap, pdy, v0 in itertools.product((10, 20, 40), (1.0, .5, .3), (99, 2), (None, 20)):
            e = port2(T, K, cap, pdy, v0); s = st(e); s21 = st(e, "2021-01-01")
            rows.append(dict(tgt=tgt, mh=mh, K=K, cap=cap, pday=pdy, v0=v0, **{k: round(v, 2) for k, v in s.items()}, sh21=round(s21["sharpe"], 2)))
        print(tgt, mh, "done", flush=True)
    R = pd.DataFrame(rows); R.to_pickle("opt2.pkl")
    pd.set_option("display.width", 220); print(R.sort_values("xs_sharpe", ascending=False).head(25).to_string(index=False))
