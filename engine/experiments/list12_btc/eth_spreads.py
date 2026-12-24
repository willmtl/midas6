# Idea 92: ETHA call spread only when ETH leads BTC, vs simple ETH trend, vs an IBIT spread on the same dates.
# Signals (prior close, yfinance ETH-USD / BTC-USD): ETH trend = ETH close > close 20d ago; ETH leads = ETH trend AND ETH 20d
# return > BTC 20d return. Spread sleeve: opts.spread_leg (10% premium in ~45 DTE 100/110 call spreads, rest bills, real 15:50 quotes).
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opts import chains, on_or_after, spread_leg
Y = pd.read_parquet('yf.parquet')
e, b = Y['ETH-USD'].Close.dropna(), Y['BTC-USD'].Close.dropna()
trend = e > e.shift(20); lead = trend & (e / e.shift(20) > b.reindex(e.index) / b.reindex(e.index).shift(20))
CE, CB = chains('ETHA'), chains('IBIT')
de, db = CE.index.get_level_values(0).unique().sort_values(), CB.index.get_level_values(0).unique().sort_values()
SB = Y['IBIT'].Close.reindex(db)
# yfinance ETHA is adjusted for a later reverse split; the chain is not. Unadjusted spot from put-call parity at the nearest expiry.
def parity_spot(C, d):
    q = ((C.bid + C.ask) / 2).loc[d]
    for x in sorted(q.index.get_level_values(1).unique()):
        m = q.xs(x, level=1).unstack(0).dropna(axis=0)
        if {'C', 'P'} <= set(m.columns) and len(m):
            k = (m.C - m.P).abs().idxmin(); return k + m.C[k] - m.P[k]
    return np.nan
SE = pd.Series([parity_spot(CE, d) for d in de], index=de)
RE = Y['ETHA'].Close.reindex(de)   # adjusted, for share returns

def episodes(pos):
    s = pos.diff().fillna(pos.iloc[0]); st, en = pos.index[s > 0], pos.index[s < 0]
    en = list(en) + [pos.index[-1]] * (len(st) - len(en)); return list(zip(st, en))

rows = []
for name, sig in (('ETH leads BTC', lead), ('ETH trend', trend)):
    pos = sig.shift(1).fillna(False).astype(float); pos = pos[(pos.index >= de[0]) & (pos.index <= de[-1])]
    for s, t in episodes(pos):
        d0, d1 = on_or_after(de, s), on_or_after(de, t)
        if d0 is None or d1 is None or d1 <= d0: continue
        r = dict(signal=name, entry=d0.date(), exit=d1.date(), ETHA_shares=RE[d1] / RE[d0] - 1, ETHA_spread=spread_leg(CE, SE, de, d0, d1)[0])
        b0, b1 = on_or_after(db, d0), on_or_after(db, d1)
        r['IBIT_spread'] = spread_leg(CB, SB, db, b0, b1)[0] if b0 is not None and b1 is not None and b1 > b0 else np.nan
        rows.append(r)
R = pd.DataFrame(rows)
pd.set_option('display.width', 200)
print(R.round(3).to_string(index=False))
for name, g in R.groupby('signal'):
    print(f"\n{name}: episodes {len(g)}")
    for c in ('ETHA_shares', 'ETHA_spread', 'IBIT_spread'):
        x = g[c].dropna().sort_values()
        print(f"  {c:12s} n {len(x)} sum {x.sum():+.3f} | median {x.median():+.3f} | worst {x.iloc[0]:+.3f} | best {x.iloc[-1]:+.3f} | sum without best {x.iloc[:-1].sum():+.3f} | win {(x > 0).mean():.2f}")
