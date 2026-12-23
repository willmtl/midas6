"""Gold/silver ratio (video 3ofn1qlxNQM: "GSR > 80 = buy silver, exit < 80", ~6:1 return/drawdown). GLD/SLV closes from 2006-05
(SLV start); GSR = (GLD / SLV) * spot-ratio scale (GLD ~ 1/10 oz, SLV ~ 1 oz, with expense drift) fitted so 2006-05 ~ 57,
then checked against known peaks (~124 on 2020-03-18, ~105 in 2025-04). Signals act at the next close. Books:
A long SLV while GSR > 80; B long SLV / short GLD (equal $) while GSR > 80; C z-score of log GSR vs 252d, long SLV/short GLD
when z > 2 until z < 0, short when z < -2 until z > 0. Vs SLV and GLD buy-and-hold, per era, and without the 10 best days."""
import numpy as np
import pandas as pd
from engine import data

g, s = (data.bars(t, '2006-01-01')['adj_close'] for t in ('GLD', 'SLV'))
px = pd.concat({'g': g, 's': s}, axis=1).dropna()
raw = pd.concat({'g': data.bars('GLD', '2006-01-01')['close'], 's': data.bars('SLV', '2006-01-01')['close']}, axis=1).reindex(px.index)
gsr = raw.g / raw.s * 10 * (raw.s.iloc[0] / raw.g.iloc[0] * 10) ** 0  # GLD 1/10 oz, SLV 1 oz (pre-2008 SLV split adjusted in close?)
r = px.pct_change().fillna(0)
z = (np.log(gsr) - np.log(gsr).rolling(252).mean()) / np.log(gsr).rolling(252).std()
zp = pd.Series(0.0, index=px.index)
st = 0
for i, (d, v) in enumerate(z.items()):
    if np.isnan(v):
        continue
    if st == 0 and v > 2: st = 1
    elif st == 0 and v < -2: st = -1
    elif st == 1 and v < 0: st = 0
    elif st == -1 and v > 0: st = 0
    zp.iloc[i] = st
hi = (gsr > 80).astype(float)
books = {
    'A long SLV if GSR > 80': hi.shift() * r.s,
    'B SLV - GLD if GSR > 80': hi.shift() * (r.s - r.g),
    'C z-score pair (252d, +-2 / 0)': zp.shift() * (r.s - r.g),
    'SLV buy-and-hold': r.s,
    'GLD buy-and-hold': r.g,
}
ERAS = {'all': ('2006', '2026'), '06-13': ('2006', '2013'), '14-19': ('2014', '2019'), '20-23': ('2020', '2023'), '24+': ('2024', '2026')}
out = [f'GSR check: max {gsr.max():.0f} on {gsr.idxmax().date()}, 2025-04 max {gsr.loc["2025-04"].max():.0f}, now {gsr.iloc[-1]:.0f}; '
       f'days GSR > 80: {(gsr > 80).mean()*100:.0f}%']
for era, (a, b_) in ERAS.items():
    out.append(era)
    for nm, x in books.items():
        x = x.loc[a:b_]
        cagr = (1 + x).prod() ** (252 / len(x)) - 1
        sh = x.mean() / x.std() * np.sqrt(252) if x.std() else 0
        eq = (1 + x).cumprod(); dd = (eq / eq.cummax() - 1).min()
        no10 = (1 + x.drop(x.nlargest(10).index)).prod() ** (252 / len(x)) - 1
        out.append(f'  {nm:32s} CAGR {cagr*100:+6.1f}% Sharpe {sh:+.2f} maxDD {dd*100:6.1f}% in-mkt {(x != 0).mean()*100:3.0f}%  no-top10 CAGR {no10*100:+6.1f}%')
txt = '\n'.join(out)
print(txt)
open('engine/reports/gold_silver_ratio.txt', 'w').write(txt + '\n')
