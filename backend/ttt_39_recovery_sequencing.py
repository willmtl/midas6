"""Item 39, recovery sequencing. Episode = first close with SPY at least 10% below its running high (DB closes, price only),
next episode only after SPY regains that high. For each SPDR sector ETF (XLC from 2018): sessions from the episode start
until it regains its own pre-episode high (max close before the start), unrecovered marked. Order consistency between
episodes (Spearman rank correlation of recovery order). Walk-forward: at each episode start, rank sectors by average
recovery rank in EARLIER episodes only, hold the 3 earliest recoverers for 63 sessions (entry next close) vs equal-weight
sectors. Rates/credit/breadth classification of episodes is not attempted (too few episodes to split)."""
import numpy as np, pandas as pd, ttt_common as C

tk = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC"]
px = C.closes(tk + ["SPY"], start="2015-11-01").ffill()
spy = px.SPY; hi = spy.cummax(); dd = spy / hi - 1
eps, i, n = [], 0, len(spy)
while i < n:
    if dd.iloc[i] <= -.10 and i >= 120:                    # need a known pre-episode high
        h = hi.iloc[i]; eps.append(i)
        j = i
        while j < n and spy.iloc[j] < h: j += 1
        i = j
    i += 1
rec, rows = {}, []
for e in eps:
    d0 = px.index[e]; r = {}
    for t in tk:
        s = px[t]; pre = s.iloc[:e].dropna()
        if len(pre) < 60: continue
        after = s.iloc[e:]; hit = np.where(after.values >= pre.max())[0]
        r[t] = int(hit[0]) if len(hit) else np.nan
    rec[d0.date()] = pd.Series(r)
REC = pd.DataFrame(rec)
RK = REC.rank(na_option="bottom")
sp = [RK.iloc[:, k].rank().corr(RK.iloc[:, k + 1].rank()) for k in range(RK.shape[1] - 1)]
wf = []
for k, e in enumerate(eps):
    if k == 0 or e + 64 >= n: continue
    known = pd.DataFrame({m: REC.iloc[:, m].where(REC.iloc[:, m] + eps[m] <= e) for m in range(k)})   # recoveries seen by e only
    prior = known.rank(na_option="bottom").mean(1).dropna().sort_values()
    pick = [t for t in prior.index if pd.notna(px[t].iloc[e])][:3]
    alln = [t for t in tk if pd.notna(px[t].iloc[e])]
    g = lambda ts: (px[ts].iloc[e + 64] / px[ts].iloc[e + 1] - 1).mean() * 100
    wf.append(dict(start=px.index[e].date(), pick=",".join(pick), top3=g(pick), ew=g(alln), diff=g(pick) - g(alln)))
W = pd.DataFrame(wf).round(2)
body = (f"Episodes: {[px.index[e].date() for e in eps]}\n\n## Sessions to regain the pre-episode high (NaN = not yet)\n\n```\n" + REC.to_string() +
        f"\n```\n\nSpearman correlation of recovery order between consecutive episodes: {np.round(sp, 2).tolist()}\n\n## Walk-forward 63-session allocation\n\n```\n" +
        W.to_string() + f"\n```\n\nMean difference {W['diff'].mean():.2f} pt over {len(W)} episodes; leave-one-out means: " +
        str([round(W['diff'].drop(k).mean(), 2) for k in W.index]) + "\n")
C.write("ttt_39_recovery_sequencing", __doc__, body)
