"""Variants and rule fixed up front. Pick on 1989-2009; judge on 2010-2026 (NDX) and 1972-1988 (Nasdaq Composite, price only).
Pick 1 = best Sharpe; Pick 2 = best CAGR with worst fall no deeper than 50%. Signals act at next day's close; 5bp cost."""
import numpy as np, pandas as pd, itertools
import bt
from bt import idx,ntr,rb,bond,r,make,y
class W: pass
def world(ix,ret,bills,bnd,t3,qfee=.002):
    w=W(); w.ix=ix; w.r=ret; w.rb=bills; w.b=bnd; w.t=t3; w.q=ret-qfee/252; w.p=(1+ret).cumprod()
    f=lambda c:(lambda s:(s!=s.shift(-1)).to_numpy(copy=True))(pd.Series(ix.to_period(c),index=ix))
    w.WE,w.ME,w.QE=f('W-FRI'),f('M'),f('Q'); w.vol=ret.rolling(20).std()*252**.5
    return w
new=world(idx,r,rb,bond,make(.007))
def rd(i): return pd.to_numeric(pd.read_csv(f'{bt.D}old_{i}.csv',index_col=0,parse_dates=True).iloc[:,0],errors='coerce').dropna()
c=rd('NASDAQCOM'); ix=c.index; g=pd.Series(ix,index=ix).diff().dt.days.fillna(1)
al=lambda i:rd(i).reindex(ix,method='ffill')/100
bl,fd,y5=al('DTB3'),al('DFF'),al('DGS5'); cr=c.pct_change().fillna(0)
old=world(ix,cr,bl*g/360,(y5.shift(1)*g/365-4.3*y5.diff()).fillna(0),3*cr-2*(fd.shift(1).bfill()+.007)*g/360-.0084*g/365)
def band(w,wk,b):
    p=w.p[w.WE]; e=p.ewm(span=wk,adjust=False).mean(); on=True; o=[]
    for a,m in zip(p.values,e.values):
        if on and a<m*(1-b): on=False
        elif not on and a>m: on=True
        o.append(on)
    return pd.Series(o,index=p.index).reindex(w.ix).ffill().fillna(True).astype(float).values
def mom(w,k=12):
    p=w.p[w.ME]; b=(1+w.rb).cumprod()[w.ME]; s=(p/p.shift(k)>b/b.shift(k))|p.shift(k).isna()
    return s.astype(float).reindex(w.ix).ffill().fillna(1.).values
def trends(w):
    a,a5,m=band(w,39,.10),band(w,39,.05),mom(w)
    return {'none':np.ones(len(w.ix)),'ema10':a,'ema5':a5,'mom':m,'split':(a+m)/2,'agree':a*m,'split5':(a5+m)/2}
def run(w,x,start,end,out='bills',cost=.0005):
    """x = wanted Nasdaq exposure (0-3). Up to 1 in QQQ, above that QQQ/TQQQ mix. Trade weekly, or at once when signal moves >0.25."""
    i0=w.ix.searchsorted(pd.Timestamp(start),side='right')-1; i1=w.ix.searchsorted(pd.Timestamp(end),side='right')
    q,t,o=w.q.values,w.t.values,(w.rb if out=='bills' else w.b).values
    def wt(v): 
        l=max(0,(v-1)/2); return (v if v<1 else 1-l),l
    a,b=wt(x[i0]); Q,Tq,O=a,b,1-a-b; eq=np.empty(i1-i0); eq[0]=1; last=x[i0]; n=0
    for i in range(i0+1,i1):
        Q*=1+q[i];Tq*=1+t[i];O*=1+o[i]; V=Q+Tq+O; v=x[i-1]
        if abs(v-last)>.25 or (w.WE[i-1] and abs((Q+3*Tq)/V-v)>.10):
            a,b=wt(v); c=(abs(a*V-Q)+abs(b*V-Tq))*cost; V-=c; Q,Tq,O=a*V,b*V,(1-a-b)*V; last=v; n+=1
        eq[i-i0]=V
    e=pd.Series(eq,index=w.ix[i0:i1]); e.attrs['trades']=n; return e
def st(w,e):
    d=e.pct_change().dropna(); x=d-w.rb.reindex(d.index); yr=(e.index[-1]-e.index[0]).days/365.25
    return ((e.iloc[-1]/e.iloc[0])**(1/yr)-1)*100, x.mean()/x.std()*252**.5, (e/e.cummax()-1).min()*100
grid=[(t,v,L,o) for t in ('none','ema10','ema5','mom','split','agree','split5') for v in (None,.15,.20,.25,.30) for L in (1,1.5,2,3) for o in ('bills','bonds')]
def expo(w,T,g):
    t,v,L,_=g; x=np.full(len(w.ix),float(L)) if v is None else np.minimum(L,v/w.vol.bfill().values); return x*T[t]
PER={'train':(new,'1988-12-30','2009-12-31'),'hold':(new,'2009-12-31','2026-12-24'),'old':(old,'1972-02-29','1988-12-30')}
if __name__=='__main__':
    TT={id(w):trends(w) for w in (new,old)}; R=[]
    for g in grid:
        z={'g':g}
        for p,(w,a,b) in PER.items():
            e=run(w,expo(w,TT[id(w)],g),a,b,g[3]); z.update(zip((p+'_c',p+'_s',p+'_d'),st(w,e))); z[p+'_n']=e.attrs['trades']/((e.index[-1]-e.index[0]).days/365.25)
        R.append(z)
    R=pd.DataFrame(R).set_index('g'); R.to_pickle('grid.pkl'); pd.set_option('display.width',220); pd.set_option('display.max_columns',20)
    B={p:st(w,(1+w.q.loc[a:b].where(w.q.loc[a:b].index>w.q.loc[a:b].index[0],0)).cumprod()) for p,(w,a,b) in PER.items()}
    print('QQQ / index',{k:tuple(round(float(x),2) for x in v) for k,v in B.items()})
    p1=R.train_s.idxmax(); p2=R[R.train_d>=-50].train_c.idxmax(); print('PICK1',p1,'PICK2',p2)
    print(R.loc[[p1,p2]].round(2).T); print('TOP10 by train sharpe'); print(R.sort_values('train_s',ascending=False).head(10).round(2))
    print('TOP10 by CAGR dd>=-50'); print(R[R.train_d>=-50].sort_values('train_c',ascending=False).head(10).round(2))
    print('rank corr train->hold/old sharpe',R[['train_s','hold_s','old_s']].corr('spearman').round(2).to_string())
    for p in PER: print(p,'share beating QQQ sharpe',(R[p+'_s']>B[p][1]).mean().round(2),'cagr',(R[p+'_c']>B[p][0]).mean().round(2),'median sharpe',R[p+'_s'].median().round(2))
