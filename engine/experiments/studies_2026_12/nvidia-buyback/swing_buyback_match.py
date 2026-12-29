import pandas as pd, numpy as np
R='/home/user/midas6-main/engine/reports/'
a=pd.read_csv(R+'buyback_authsize_rows.csv',parse_dates=['filed']); a['ticker']=a.ticker.astype(str).str.replace('.','-')
s=pd.read_csv(R+'swing_borrow_split_rows.csv',parse_dates=['d_in']); s=s[s.entry=='pullback10'].reset_index(drop=True)
al={'META':['FB'],'GOOGL':['GOOG'],'GOOG':['GOOGL']}
def st(v): 
    v=pd.Series(v); return f'n {len(v)} mean {100*v.mean():+.1f}% med {100*v.median():+.1f}% win {100*(v>0).mean():.0f}%' if len(v) else 'n 0'
print('trades',len(s),'names',s.t.nunique(),st(s.r)); cov=s.t.isin(a.ticker); print('trades whose name has ANY parsed authorization ever',cov.sum(),'names',s.t[cov].nunique())
for days in(30,90,180,365):
  for z in(0,.02,.05):
    f=np.array([((a.ticker.isin([r.t]+al.get(r.t,[])))&(a.sz>=z)&(a.filed>r.d_in-pd.Timedelta(days=days+10))&(a.filed<r.d_in)).any() for r in s.itertuples()])
    print(days,z,'| match',st(s.r[f]),'| rest',st(s.r[~f]),'| same names only',st(s.r[~f&cov]))
print(s.groupby('t').size().sort_values(ascending=False).to_string().replace('\n',' '))
print(s[s.t.isin(['NVDA'])][['t','d_in','r']])
