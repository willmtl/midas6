# choose the trend rule on modelled 2001-2010 only (before the real-quote window)
import sys; sys.path.insert(0,'/home/user/work')
import resale as r, pandas as pd
d=r.load('/home/user/data/ndx.csv','/home/user/data/vxn.csv','2001'); e=r.events(d); e=e[e.date<'2011-01-01'].reset_index(drop=True)
n=pd.read_csv('/home/user/data/ndx.csv',parse_dates=[0],index_col=0).iloc[:,0].dropna(); m=n.rolling(200).mean()
f=pd.DataFrame({'below200':n<m,'falling200':m.pct_change(21)<0,'dd10':n/n.rolling(252).max()<.9,'dd20':n/n.rolling(252).max()<.8,'drop5d':n.pct_change(5)<-.03}); f['bear']=f.below200&f.falling200
f=f.shift(1).reindex(e.date).reset_index(drop=True).fillna(False).astype(bool); f['ivrank80']=e['rank']>=.8; f['covers']=e.covers
for k in f: s=f[k]; g=lambda n,q:(e[f'atm{n}']-e[f'hold{n}'])[q].mean(); print(f'{k:10s} on n={s.sum():4d} 1m {g(1,s):+.2f} 3m {g(3,s):+.2f} | off 1m {g(1,~s):+.2f} 3m {g(3,~s):+.2f} | gain over always-hold 1m {g(1,s)*s.mean():+.2f} 3m {g(3,s)*s.mean():+.2f}')
print(len(e))
