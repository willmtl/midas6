"""Hindenburg Omen (video T0b8Gard-us, StockCharts' Dave Keller: clustered 2026 signals; "5 of 6 clusters since 2010 marked
major peaks"). Breadth from the whole-market Polygon grouped days (engine/.cache/grouped, 2017+): tickers ^[A-Z]{1,5}$,
close >= $3, volume >= 100k (common stocks + ETFs, not NYSE-only). 52-week high/low on daily high/low over the prior 252
sessions; a ticker is void for 252 sessions after a +-60% day (unadjusted splits). Signal day: NH and NL both >= 2.2% of
issues, NH <= 2 * NL, SPY above its close 50 sessions ago, McClellan (19/39 EMA of (A-D)/(A+D)) < 0. Confirmed: a second
signal within 36 sessions. Forward SPY/QQQ from the confirming close: 20/60/120-session return and max drawdown within 60,
vs all days; first confirmation per 60 sessions only (independent episodes listed)."""
import glob
import numpy as np
import pandas as pd
from engine import data

fs = sorted(glob.glob('engine/.cache/grouped/*.parquet'))
C, H, L = {}, {}, {}
for f in fs:
    g = pd.read_parquet(f)
    g = g[g.ticker.str.fullmatch(r'[A-Z]{1,5}') & (g.volume >= 1e5)]
    if len(g) < 2000:   # holidays / partial days
        continue
    d = pd.Timestamp(f[-18:-8])
    g = g.set_index('ticker')
    C[d], H[d], L[d] = g.close.astype('float32'), g.high.astype('float32'), g.low.astype('float32')
C, H, L = (pd.DataFrame(x).T.sort_index() for x in (C, H, L))
r = C / C.shift() - 1
void = (r.abs() > 0.6).astype(float).rolling(252, min_periods=1).max() > 0
hh = H.shift().rolling(252, min_periods=240).max()
ll = L.shift().rolling(252, min_periods=240).min()
ok = (C >= 3) & ~void & hh.notna()
nh = ((H > hh) & ok).sum(1)
nl = ((L < ll) & ok).sum(1)
iss = ok.sum(1)
adv, dec = ((r > 0) & ok).sum(1), ((r < 0) & ok).sum(1)
net = (adv - dec) / (adv + dec)
mcc = net.ewm(span=19, adjust=False).mean() - net.ewm(span=39, adjust=False).mean()
b = pd.DataFrame({'nh%': nh / iss * 100, 'nl%': nl / iss * 100, 'iss': iss, 'mcc': mcc})
b = b[iss > 1000]
spy = data.bars('SPY', '2016-01-01')['adj_close'].reindex(b.index)
qqq = data.bars('QQQ', '2016-01-01')['adj_close'].reindex(b.index)
sig = (b['nh%'] >= 2.2) & (b['nl%'] >= 2.2) & (nh <= 2 * nl).reindex(b.index) & (spy > spy.shift(50)) & (b.mcc < 0)
pos = np.flatnonzero(sig.values)
conf = [j for k, j in enumerate(pos) if k and j - pos[k - 1] <= 36]
ep, last = [], -999
for j in conf:
    if j - last > 60:
        ep.append(j)
    last = j if j - last > 60 else last


def fwd(px, idx):
    o = []
    for j in idx:
        if j + 120 >= len(px):
            o.append([px.iloc[min(j + h, len(px) - 1)] / px.iloc[j] - 1 if j + h < len(px) else np.nan for h in (20, 60, 120)]
                     + [px.iloc[j:j + 61].min() / px.iloc[j] - 1])
        else:
            o.append([px.iloc[j + h] / px.iloc[j] - 1 for h in (20, 60, 120)] + [px.iloc[j:j + 61].min() / px.iloc[j] - 1])
    return pd.DataFrame(o, columns=['20', '60', '120', 'dd60'], index=px.index[idx]) * 100


out = [f'Hindenburg Omen from grouped breadth {b.index[0].date()}..{b.index[-1].date()}, issues median {b.iss.median():.0f}',
       f'signal days {sig.sum()}, confirmed days {len(conf)}, episodes (first confirmation per 60 sessions) {len(ep)}']
allj = np.arange(len(b) - 1)
for nm, px in (('SPY', spy), ('QQQ', qqq)):
    base = fwd(px, allj[allj + 120 < len(px)])
    e = fwd(px, ep)
    cd = fwd(px, [j for j in conf if j + 120 < len(px)])
    out.append(f'{nm} all days      mean 20/60/120 {base["20"].mean():+.2f}/{base["60"].mean():+.2f}/{base["120"].mean():+.2f}'
               f'  median dd60 {base.dd60.median():+.2f}  P(dd60 <= -10%) {(base.dd60 <= -10).mean()*100:.0f}%')
    out.append(f'{nm} confirmed days mean 20/60/120 {cd["20"].mean():+.2f}/{cd["60"].mean():+.2f}/{cd["120"].mean():+.2f}'
               f'  median dd60 {cd.dd60.median():+.2f}  P(dd60 <= -10%) {(cd.dd60 <= -10).mean()*100:.0f}%  n {len(cd)}')
    out.append(f'{nm} episodes:')
    for d, x in e.iterrows():
        out.append(f'  {d.date()}  20d {x["20"]:+6.2f}  60d {x["60"]:+6.2f}  120d {x["120"]:+6.2f}  dd60 {x.dd60:+6.2f}')
out.append('signal days by year: ' + ', '.join(f'{k}:{v}' for k, v in sig[sig].index.year.value_counts().sort_index().items()))
txt = '\n'.join(out)
print(txt)
open('engine/reports/hindenburg.txt', 'w').write(txt + '\n')
