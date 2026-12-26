"""Box-spread borrowing rate from XSP quotes (user 2026-12-26: "how cheap of a leverage is the box"). Selling the box at the touch
(sell K1 call and K2 put at bid, buy K2 call and K1 put at ask) vs at mid, every K1 < 0.9 spot, K2 > 1.1 spot, last cached day.
Usage: python -m engine.experiments.box_rate engine/.cache/chain_eod/XSP/<file>.parquet > engine/reports/box_rate.txt"""
import pandas as pd, numpy as np, sys
c = pd.read_parquet(sys.argv[1], columns=['date','expiration','strike','right','bid','ask'])
d = c.date.max(); c = c[(c.date == d) & (c.bid > 0)]
print("date", d, "expiries", sorted(c.expiration.unique())[-3:])
for e, g in c.groupby('expiration'):
    T = (pd.Timestamp(e) - pd.Timestamp(d)).days / 365
    if T < 20/365: continue
    C = g[g.right == 'C'].set_index('strike'); P = g[g.right == 'P'].set_index('strike')
    ks = sorted(set(C.index) & set(P.index)); S = np.median(ks)
    best = []
    for k1 in ks:
        for k2 in ks:
            if not (k1 < S * .9 and k2 > S * 1.1): continue
            w = k2 - k1
            sell = C.bid[k1] - C.ask[k2] - P.ask[k1] + P.bid[k2]      # cash in when selling the box at the touch
            mid = (C.bid[k1]+C.ask[k1])/2 - (C.bid[k2]+C.ask[k2])/2 - (P.bid[k1]+P.ask[k1])/2 + (P.bid[k2]+P.ask[k2])/2
            best.append((w, (w / sell) ** (1 / T) - 1, (w / mid) ** (1 / T) - 1))
    if best:
        b = pd.DataFrame(best, columns=['w', 'touch', 'mid'])
        print(f"{pd.Timestamp(e).date()} T {T*365:.0f}d boxes {len(b)} | rate at mid median {b.mid.median():.2%} | at the touch best {b.touch.min():.2%} median {b.touch.median():.2%}")
