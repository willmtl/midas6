# Idea 91: express the adopted BTC sleeves with IBIT call spreads vs IBIT shares vs bills, on real 15:50 IBIT quotes.
# Episodes: holding spells of the main sleeve (trend + NUPL + DI, QQQ > 200d) and the OI-reset sleeve (signals.py), from the
# first IBIT option day. Entry on the first IBIT session >= spell start, exit on the first session >= spell end.
# Call spread: ~45 DTE, strikes ~100% / ~110% of spot, buy at ask, sell at bid; roll when <= 7 days left.
# Sleeve with spreads: 10% of sleeve capital in premium at each (re)entry, the rest in bills (4.5%/yr).
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signals import pos_m, pos_r
from opts import chains, on_or_after, spread_leg
C = chains('IBIT'); days = C.index.get_level_values(0).unique().sort_values()
Y = pd.read_parquet('yf.parquet'); S = Y['IBIT'].Close.reindex(days)   # IBIT pays no dividend: adjusted = unadjusted
PREM, RF = .10, .045

def episodes(pos):
    s = pos.diff().fillna(pos.iloc[0]); st, en = pos.index[s > 0], pos.index[s < 0]
    en = list(en) + [pos.index[-1]] * (len(st) - len(en)); return list(zip(st, en))

rows = []
for name, pos in (('main', pos_m), ('OI reset', pos_r)):
    for s, e in episodes(pos[pos.index >= days[0]]):
        d0, d1 = on_or_after(days, s), on_or_after(days, e)
        if d0 is None or d1 is None or d1 <= d0: continue
        sh = S[d1] / S[d0] - 1; sp, n = spread_leg(C, S, days, d0, d1, PREM, RF)
        rows.append(dict(sleeve=name, entry=d0.date(), exit=d1.date(), days=(d1 - d0).days, shares=sh, spread_sleeve=sp,
                         bills=RF * (d1 - d0).days / 365, legs=n))
R = pd.DataFrame(rows).dropna()
pd.set_option('display.width', 200)
print(R.round(3).to_string(index=False))
for name, g in R.groupby('sleeve'):
    print(f"\n{name}: episodes {len(g)} ({g.entry.min()} -> {g.exit.max()})")
    for c in ('shares', 'spread_sleeve', 'bills'):
        x = g[c]; srt = x.sort_values()
        print(f"  {c:14s} sum {x.sum():+.3f} | median {x.median():+.3f} | worst {srt.iloc[0]:+.3f} | best {srt.iloc[-1]:+.3f} | "
              f"sum without best {srt.iloc[:-1].sum():+.3f} | win {(x > 0).mean():.2f}")
    print(f"  spread sleeve / shares, by episode sign: up episodes capture {g[g.shares > 0].spread_sleeve.sum() / g[g.shares > 0].shares.sum():.2f}, "
          f"down episodes lose {g[g.shares <= 0].spread_sleeve.sum() / g[g.shares <= 0].shares.sum():.2f} of the share move")
