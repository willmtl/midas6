# Underlying check for swing_name_hedge.py: per 4% day trade, QQQ return over the hold, worst daily close and worst open gap of the name.
import numpy as np, pandas as pd, engine.data as D
from engine.experiments.swing_wheel.swing_cc_fetch import G
q = D.bars('QQQ', '2019-01-01')
rows = []
for i, x in G.iterrows():
    b = D.bars(x.t, '2019-01-01'); s = b.loc[x.d_in:x.d_out]
    qq = q.loc[x.d_in:x.d_out]
    rq = qq.close.iloc[-1] / qq.open.iloc[0] - 1
    dmin = (s.close / s.close.shift()).iloc[1:].min() - 1 if len(s) > 1 else np.nan
    gap = (s.open / s.close.shift()).iloc[1:].min() - 1 if len(s) > 1 else np.nan
    rows.append(dict(t=x.t, d_in=x.d_in, r=x.r, rq=rq, dmin=dmin, gap=gap, hold=len(s)))
R = pd.DataFrame(rows); R['oos'] = R.d_in >= '2024'
print(R.r.describe().round(3).to_dict()); print('corr r,rq', R.r.corr(R.rq).round(2))
for o, h in R.groupby('oos'):
    w = h.nsmallest(max(1, len(h)//10), 'r')
    print('OOS' if o else 'IS', 'n', len(h), 'worst10% r mean', round(w.r.mean(),3), 'their QQQ mean', round(w.rq.mean(),3), 'QQQ<-5% among worst', (w.rq < -.05).sum(),
          '| trades with name gap<=-5%', (h.gap <= -.05).sum(), 'of which QQQ hold>-2%', ((h.gap <= -.05) & (h.rq > -.02)).sum(), '| QQQ hold<-5%', (h.rq < -.05).sum())
print(R.nsmallest(15, 'r').round(3).to_string())
