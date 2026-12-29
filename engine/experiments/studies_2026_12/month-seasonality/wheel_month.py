"""The repo's saved QQQ wheel equity by calendar month and in flagged months. usage: wheel_month.py <midas6>"""
import sys,pandas as pd,numpy as np
d=pd.read_csv(sys.argv[1]+"/backend/_wheel_equity.csv",index_col=0,parse_dates=True)
q=pd.read_pickle("px/QQQ.pkl").a;qm=q.groupby(q.index.to_period("M")).last();fl=(qm<qm.rolling(10).mean()).shift(1)
for c in d.select_dtypes("number"):
    m=d[c].groupby(d.index.to_period("M")).last().pct_change().dropna();print(c,len(m),m.index[0],m.index[-1])
    print((m.groupby(m.index.month).mean()*100).round(2).to_dict());f=m.index.month.isin([2,6,9]);b=fl.reindex(m.index).fillna(False).astype(bool).values
    print("  Feb/Jun/Sep %.2f vs rest %.2f | flagged:"%(m[f].mean()*100,m[~f].mean()*100),(m[f&b]*100).round(1).to_dict())
