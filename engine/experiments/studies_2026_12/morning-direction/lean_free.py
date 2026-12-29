import sys,json,numpy as np,pandas as pd
u=pd.read_parquet('/tmp/opt/chains/qqq/underlying_prices.parquet'); u['date']=pd.to_datetime(u.date); u=u[u.date>='2015-01-01']
ts=lambda i:[int(x.timestamp()) for x in i.tz_localize('America/New_York')+pd.Timedelta(hours=9,minutes=30)]
def w(n,i,o,h,l,c,a): json.dump({'chart':{'result':[{'timestamp':ts(i),'indicators':{'quote':[dict(open=list(o),high=list(h),low=list(l),close=list(c))],'adjclose':[{'adjclose':list(a)}]}}]}},open(f'/tmp/yh/a_{n}.json','w'))
i=pd.DatetimeIndex(u.date); w('QQQ',i,u.open,u.high,u.low,u.close,u.adjusted_close)
d=pd.read_csv('/home/user/midas6-main/engine/reports/DFF.csv',index_col=0,parse_dates=True).DFF.reindex(i,method='ffill').bfill(); w('IRX',i,d,d,d,d,d)
sys.argv=['x','/tmp/yh','/tmp/opt/chains/qqq','/home/user/midas6-main']; sys.path[:0]=['/home/user/midas6-main','/data/studies/put-selling/live-addon']
import wheel_replay as A
e,log=A.W.wheel(A.bt,'QQQ',A.calls,True,pd_=.20,dte=7,exp_same=True,cd=.5,cap=200000,puts=A.ok,fill=.5); idle=pd.Series(e.attrs['idle'])
for l in log:
    if l[1]=='sold P':
        c=l[2]*100*e.attrs['n'][l[0]]
        if idle[l[0]]>=c: idle[l[0]]-=c
fr=(idle/e).clip(0,1); sv=pd.read_csv('/home/user/midas6-main/backend/_wheel_equity.csv',index_col=0,parse_dates=True).wheel
print('replay vs saved corr %.3f'%pd.concat([e.pct_change(),sv.pct_change()],axis=1).dropna().corr().iloc[0,1],'CAGR/Sharpe/DD',A.st(e,None,A.END),'free mean %.1f median %.1f'%(fr.mean()*100,fr.median()*100),len(fr),fr.index[0],fr.index[-1])
pd.DataFrame({'free':fr,'wheel':e.pct_change()}).to_csv('/tmp/out/free.csv')
