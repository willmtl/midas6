"""Target picked per trade at entry, 10-30% (scanner = weak_combo.py all 68, RSI(2) < 5, 5 slots, idle in SPY, day-42 exit).
Fixed 10..30% vs rules known on the signal day, clipped to 10-30%: k x stock volatility (63d daily std x sqrt(42)),
back to the 20d high close, back to the 50d average. 1999+, no costs, same 68 survivors.
Run: deck-stack exec backend -- python target_rules.py
"""
exec(open("weak_combo.py").read().split("spy = pd.Series(spy_c, ix)")[0])
C = pd.DataFrame({t: D[t].Close for t in ST})
vol = (C.pct_change().rolling(63).std() * 42 ** .5).values
hi20, ma50 = (C.rolling(20).max() / C - 1).values, (C.rolling(50).mean() / C - 1).values
col = {t: j for j, t in enumerate(ST)}
clip = lambda a: lambda t, i: float(np.clip(np.nan_to_num(a[i, col[t]], nan=.15), .1, .3))
R = {f"fixed +{x:.0%}": x for x in (.1, .15, .2, .25, .3)}
R |= {"1.0 x vol": clip(vol), "1.5 x vol": clip(1.5 * vol), "back to 20d high": clip(hi20), "back to 50d avg": clip(ma50)}
print("median rule target: " + ", ".join(f"{k} {np.nanmedian(np.clip(a, .1, .3)):.0%}" for k, a in
                                        (("1.0 x vol", vol), ("1.5 x vol", 1.5 * vol), ("20d high", hi20), ("50d avg", ma50))))
P = (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))
print(f"{'target':20} trades  mean%  hit%   " + "".join(f"{a}-{b[2:]} CAGR / DD   " for a, b in P))
for k, tp in R.items():
    E, T = sim(lambda d: set(ST), tp)
    print(f"{k:20} {len(T):5} {T.r.mean() * 100:6.1f} {(T.r > .099).mean() * 100:5.0f}   "
          + "".join(f"     {stats(W(E, a, b))[0]:5.1f}% / {stats(W(E, a, b))[1]:4.0f}%" for a, b in P))
