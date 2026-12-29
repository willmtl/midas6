# Run: python stress.py  (prices: Yahoo Finance; index total return and rates: FRED; data to 2026-12-24)
import bt; from bt import *
T=make(.007); s0='1988-12-30'; A=band();M=mom(); Q=r-.002/252; N=dict(spike=False)
def row(n,e):
    a=stats(e);b=stats(e,'1999-12-31','2009-12-31');c=stats(e,'2010-03-31')
    print(f"{n:30} full {a['CAGR']:5.1f} dd {a['DD']:6.1f} sh {a['Sh']:.2f} | 00-09 x{b['mult']:.2f} | 10+ {c['CAGR']:5.1f} dd {c['DD']:.1f} sh {c['Sh']:.2f}")
print('NaN left',T[idx>='1988-12-30'].isna().sum(),rb.isna().sum())
L=[('plain',[ON]),('band',[A]),('mom',[M]),('split',[A,M]),('agree',[A&M])]
for nm,kw in (('WITH reset',{}),('NO reset',N),('NO reset same-close',dict(spike=False,lag=0)),('NO reset bills',dict(spike=False,off=rb))):
    for q,s in L: row(nm+' '+q,leg_run(s,T,s0,**kw))
row('QQQ',hold(Q,s0));row('QQQ split 1x',leg_run([A,M],Q,s0,mode='fixed',w0=1.))
for q in ('band','split'):
    e=leg_run(dict(L)[q],T,s0,**N); print(q,'2008 worst fall',stats(e,'2007-10-31','2009-12-31'),'\n 2000-02',stats(e,'2000-01-01','2003-06-30'))
print('spike quarters'); tq=(1+T).cumprod()[QE]; g=tq.pct_change(); print(g[g>=.9])
print('-- neighbours, no reset, split')
for w,b in ((26,.1),(39,0),(39,.05),(39,.075),(39,.125),(39,.15),(52,.1)): row(f'EMA{w} {b}',leg_run([band(w,b),M],T,s0,**N))
row('SMA40 .1',leg_run([band(40,.1,'sma'),M],T,s0,**N))
for k in (6,8,10,14): row(f'mom{k}',leg_run([A,mom(k)],T,s0,**N))
for g_ in (.06,.075,.105,.12): row(f'target {g_}',leg_run([A,M],T,s0,g=g_,**N))
print('-- quarter-day shifted'); q0=bt.QE.copy()
for k in (-42,-21,-10,-5,5,10,21,42):
    bt.QE=np.roll(q0,k)
    row(f'shift {k} noreset',leg_run([A,M],T,s0,**N)); row(f'shift {k} reset',leg_run([A,M],T,s0))
bt.QE=q0
al=[d for d,f in zip(idx,ME) if f and pd.Timestamp(s0)<=d<=pd.Timestamp('2016-12-20')][::3]
for nm,kw in (('noreset',N),('reset',{})):
    C=pd.DataFrame({q:[leg_run(s,T,d,d+pd.DateOffset(years=10),**kw).iloc[-1] for d in al] for q,s in L}|{'QQQ':[hold(Q,d,d+pd.DateOffset(years=10)).iloc[-1] for d in al]},index=al)
    print(nm,len(C),'\n',C.describe(percentiles=[.05,.5]).round(2),'\nbeat QQQ',C.gt(C.QQQ,axis=0).mean().round(2).to_dict(),'\nlost',(C<1).mean().round(2).to_dict()); print(C.loc['1999-09':'2000-10'].round(2))
print('-- now'); q=y['QQQ'].dropna(); 
for nm,p in (('QQQ adj',q),('NDX price',ndx)):
    w=p[p.index.isin(idx[WE])]; e=w.ewm(span=39,adjust=False).mean(); print(nm,(w/e-1).tail(6).mul(100).round(2).to_dict())
print(y.loc['2026-11-18':,['TQQQ','QQQ']].round(2))
