"""After a QQQ short put is assigned at a loss: hold shares vs sell shares + sell a new put.
usage: resale.py prices.csv(date,close) iv.csv(date,iv pct) label [start]"""
import sys, numpy as np, pandas as pd
from scipy.stats import norm
R=0.03; HS=21; FR=0.02; STK=0.0002   # 21 trading-day puts; option haircut; share sale cost
def put(S,K,v,T=HS/252):
    d1=(np.log(S/K)+(R+v*v/2)*T)/(v*T**.5); d2=d1-v*T**.5
    return K*np.exp(-R*T)*norm.cdf(-d2)-S*norm.cdf(-d1)
def call(S,K,v,T=HS/252): return put(S,K,v,T)+S-K*np.exp(-R*T)
def smile(S,K,vx,T=HS/252):          # VXN sits above ATM vol; puts below spot cost more vol
    return vx*np.clip(0.92-0.12*np.log(K/S)/(vx*T**.5),0.8,1.4)
def k_delta(S,vx,d=.30,T=HS/252):
    K=S
    for _ in range(4):
        v=smile(S,K,vx); K=S*np.exp(norm.ppf(d)*v*T**.5+(R+v*v/2)*T)
    return K
def load(p,iv,start):
    a=pd.read_csv(p,parse_dates=[0],index_col=0).iloc[:,0]; b=pd.read_csv(iv,parse_dates=[0],index_col=0).iloc[:,0]
    d=pd.concat([a,b],axis=1,keys=['c','v']).dropna().loc[start:]; d.v/=100
    d['rank']=d.v.rolling(252).rank(pct=True); return d
def events(d,cycles=3):
    c,v,rk=d.c.values,d.v.values,d['rank'].values; g=np.exp(R*HS/252)-1; rows=[]
    for i in range(252,len(c)-HS*(cycles+1)):
        K0=k_delta(c[i],v[i]); p0=put(c[i],K0,smile(c[i],K0,v[i]))*(1-FR); j=i+HS; S=c[j]
        if S>=K0: continue
        loss=S+p0-K0
        if loss>=0: continue                      # assigned but not underwater
        r=dict(date=d.index[j],loss=loss/K0*100,iv=v[j]*100,rank=rk[j],iv_up=v[j]>v[i],K0=K0)
        prem_atm=put(S,S,smile(S,S,v[j]))*(1-FR); prem_old=put(S,K0,smile(S,K0,v[j]))*(1-FR)
        r['atm_prem']=prem_atm/K0*100; r['covers']=prem_atm>=-loss
        r['old_tv']=(prem_old-(K0-S))/K0*100
        for n in (1,cycles):
            r[f'hold{n}']=(c[j+HS*n]-S)/K0*100
            for nm in ('atm','otm','old'):
                pl=-STK*S
                for m in range(n):
                    s,e=c[j+HS*m],c[j+HS*(m+1)]; vx=v[j+HS*m]
                    K={'atm':s,'otm':k_delta(s,vx),'old':K0}[nm]
                    pl+=put(s,K,smile(s,K,vx))*(1-FR)-max(K-e,0)+g*K
                r[f'{nm}{n}']=pl/K0*100
        rows.append(r)
    return pd.DataFrame(rows)
def ci(x,dates,B=2000):                           # resample whole quarters: entries overlap
    q=dates.dt.to_period('Q'); gs=x.groupby(q.values).agg(['sum','count']).values
    rng=np.random.default_rng(0); ix=rng.integers(0,len(gs),(B,len(gs))); s=gs[ix].sum(1)
    return np.percentile(s[:,0]/s[:,1],[5,95]),len(gs)
def table(e,n):
    L=e.loss; out=[]
    segs={'all':e.loss<0,'loss <3%':L>-3,'loss 3-6%':(L<=-3)&(L>-6),'loss >6%':L<=-6,'IV rank <50':e['rank']<.5,'IV rank 50-80':e['rank'].between(.5,.8,inclusive='left'),'IV rank >80':e['rank']>=.8,'IV up':e.iv_up,'IV down':~e.iv_up,'new prem covers loss':e.covers,'does not cover':~e.covers}
    for k,m in segs.items():
        s=e[m]
        if len(s)<15: continue
        r=dict(seg=k,n=len(s),iv=s.iv.mean(),loss=s.loss.mean(),atm_prem=s.atm_prem.mean())
        for nm in ('hold','atm','otm','old'):
            x=s[f'{nm}{n}']; r[nm]=x.mean(); r[nm+'_ok']=(x+s.loss>=0).mean()*100; r[nm+'_p5']=x.quantile(.05)
        (lo,hi),q=ci(s[f'atm{n}']-s[f'hold{n}'],s.date); r['atm-hold90']=f'{lo:+.1f}..{hi:+.1f}'; r['qtrs']=q; out.append(r)
    return pd.DataFrame(out).round(1)
if __name__=='__main__':
    d=load(sys.argv[1],sys.argv[2],sys.argv[4] if len(sys.argv)>4 else '1990'); e=events(d)
    S,K,v=100.,104.,.3; a=put(S,K,v); b=call(S,K,v)      # parity check
    x=np.array([80,100,104,120.]); T=HS/252
    assert np.allclose((S+a)*np.exp(R*T)-np.maximum(K-x,0), x+b*np.exp(R*T)-np.maximum(x-K,0))
    print('##',sys.argv[3],d.index[0].date(),d.index[-1].date(),'underwater assignments',len(e),'of',len(d)-252-84)
    pd.set_option('display.width',250,'display.max_columns',40)
    for n in (1,3): print(f'-- {n} cycle(s), % of old strike'); print(table(e,n).to_string(index=False))
    e.to_csv(f'events_{sys.argv[3]}.csv',index=False)
