"""Does anything in the stock's own tape say a 4% trade's move is over? Signal known at close t, sell at the open of t+1.
keep = hold to the rule's exit j (+20% / 21 sessions); vs cash (0) and vs the simple wheel from close t+1, all to the 21-session end H."""
import pandas as pd,numpy as np
from core import wheel,pos,cal,Q
SEC=pd.read_csv('m6/engine/experiments/swing_cluster/sectors.csv',index_col=0).sector.to_dict()
ETF={'Industrials':'XLI','Financials':'XLF','Information Technology':'XLK','Consumer Discretionary':'XLY','Health Care':'XLV','Real Estate':'XLRE','Materials':'XLB','Consumer Staples':'XLP','Energy':'XLE','Utilities':'XLU','Communication Services':'XLC'}
MAN=dict(ASML='XLK',TSM='XLK',SHOP='XLK',SPOT='XLC',**{x:'XLY' for x in 'BABA JD PDD SE W XPEV'.split()})
E={e:pd.read_pickle(e+'.pkl').a.reindex(cal) for e in set(ETF.values())};qa=Q.a.values;COST=.10
def feats(s,e):
    c,o,h,l,v=(s[k].reindex(cal).ffill() for k in 'cohlv');r=c.pct_change();e=e.fillna(pd.Series(qa,cal)*np.nan)
    d=c.diff();rs=lambda n:100-100/(1+d.clip(lower=0).ewm(alpha=1/n,adjust=False).mean()/(-d.clip(upper=0)).ewm(alpha=1/n,adjust=False).mean())
    v50=v.rolling(50).mean();up=(v*(r>0)).rolling(5).sum();dn=(v*(r<0)).rolling(5).sum()
    return pd.DataFrame(dict(c=c,o=o,h=h,l=l,r1=r*100,r5=c.pct_change(5)*100,v3=v.rolling(3).mean()/v50,vr=v/v50,vraw3=v.rolling(3).mean(),udv=up/(up+dn),
      rng5=(h.rolling(5).max()/l.rolling(5).min()-1)*100,clv=(c-l)/(h-l).replace(0,np.nan),nh=(h>h.shift().rolling(5).max()),dstr=(r<0).astype(int).rolling(3).sum(),
      gapdn=(o/c.shift()-1)*100,rsi2=rs(2),rsi14=rs(14),bb=(c-c.rolling(20).mean())/c.rolling(20).std(),atr=((h-l)/c).rolling(14).mean()*100,
      sec5=(c.pct_change(5)-e.pct_change(5))*100,q5=(c.pct_change(5)-pd.Series(qa,cal).pct_change(5))*100)),e
def build(entry):
    T=pd.read_csv('m6/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out']);out=[];mem={}
    for z in T[T.entry==entry].itertuples():
        try: s=pd.read_pickle(f'st/{z.t}.pkl')
        except FileNotFoundError: continue
        if z.d_in not in s.index or z.d_out not in pos: continue
        if z.t not in mem: mem[z.t]=feats(s,E[MAN.get(z.t) or ETF[SEC[z.t]]])
        F,e=mem[z.t];o0=s.o[z.d_in];i,j=pos[z.d_in],pos[z.d_out];H=max(min(i+20,len(cal)-1),j)
        if z.r<.199 and abs(F.c.iloc[j]/o0-1-z.r)>.03: continue
        pk=pkc=0;last=i
        v0=F.vraw3.iloc[min(i+2,j)]
        for t in range(i,j):       # t = signal close; the trade is still open after it
            f=F.iloc[t];pk=max(pk,f.h/o0-1);cc=f.c/o0-1
            if cc>pkc or t==i: pkc=max(cc,pkc) if t>i else max(cc,0);last=t
            rem=(1+z.r)/(F.o.iloc[t+1]/o0);d=dict(id=f'{z.t} {z.d_in.date()}',din=z.d_in,d=cal[t],k=t-i+1,left=j-t,cur=cc*100,pk=pk*100,pkc=pkc*100,since=t-last,rem=(rem-1)*100,r=z.r*100,sold=(F.o.iloc[t+1]/o0-1)*100,
              vfade=f.vraw3/v0 if t>=i+5 else np.nan,secE=(f.c/F.c.iloc[i-1]-e.iloc[t]/e.iloc[i-1])*100,**{k:f[k] for k in 'r1 r5 v3 vr udv rng5 clv nh dstr gapdn rsi2 rsi14 bb atr sec5 q5'.split()})
            d['oc']=(f.c/f.o-1)*100
            if cal[H]<=pd.Timestamp('2025-12-12'): d['kf']=(rem*(1-COST/100)*wheel(j,H)-1)*100;d['wf']=((1-COST/100)*wheel(t+1,H)-1)*100
            out.append(d)
    return pd.DataFrame(out)
RULES={}
def add(n,f): RULES[n]=f
for x in(.6,.7,.8): add(f'volume fades: 3d avg < {x}x its 50d avg',lambda D,x=x:(D.v3<x)&(D.k>=3));add(f'volume fades: 3d avg < {x}x the first 3 days',lambda D,x=x:D.vfade<x)
for x in(.6,.8): add(f'up day on volume < {x}x avg, trade up',lambda D,x=x:(D.r1>0)&(D.vr<x)&(D.cur>0))
for x in(2,3): add(f'heavy down day <= -{x}% on 1.5x volume',lambda D,x=x:(D.r1<=-x)&(D.vr>=1.5))
add('churn: 1.5x volume, move < 0.5%',lambda D:(D.vr>=1.5)&(D.r1.abs()<.5))
for x in(.25,.4): add(f'up-volume share of 5d < {x}',lambda D,x=x:(D.udv<x)&(D.k>=5))
for n in(3,5,7): add(f'no new closing high for {n} sessions',lambda D,n=n:D.since>=n);add(f'no new closing high for {n} sessions, trade up 5%+ at best',lambda D,n=n:(D.since>=n)&(D.pkc>=5))
add('failed new high: 5d high, closes down in bottom third',lambda D:D.nh.astype(bool)&(D.r1<0)&(D.clv<1/3));add('same, trade up 5%+',lambda D:D.nh.astype(bool)&(D.r1<0)&(D.clv<1/3)&(D.cur>5))
for k in(5,10): 
    for x in(1,2): add(f'stall: 5d move under {x}% from day {k}',lambda D,k=k,x=x:(D.k>=k)&(D.r5.abs()<x))
for x in(4,6): add(f'stall: 5d range under {x}%',lambda D,x=x:(D.k>=5)&(D.rng5<x))
for k,x in((5,2),(5,5),(10,2),(10,5),(15,5),(15,10)): add(f'day {k} and gain still under {x}%',lambda D,k=k,x=x:(D.k==k)&(D.cur<x))
for p in(5,10,15):
    for g in(.25,.33,.75): add(f'gave back {int(g*100)}% of a {p}%+ peak gain',lambda D,p=p,g=g:(D.pk>=p)&(D.cur<=(1-g)*D.pk))
for x in(3,5,8): add(f'behind its sector by {x}% since entry',lambda D,x=x:D.secE<=-x)
for x in(3,5): add(f'behind its sector by {x}% in 5d',lambda D,x=x:(D.sec5<=-x)&(D.k>=5));add(f'behind QQQ by {x}% in 5d',lambda D,x=x:(D.q5<=-x)&(D.k>=5))
add('3 down closes in a row',lambda D:(D.dstr==3)&(D.k>=3))
add('gaps up 2%+ and closes below the open',lambda D:(D.gapdn>=2)&(D.oc<0))
for x in(5,7): add(f'exhaustion: up day of {x}%+',lambda D,x=x:(D.r1>=x)&(D.k>=2))
for x in(95,98): add(f'exhaustion: 2-day RSI over {x}',lambda D,x=x:(D.rsi2>x)&(D.k>=2))
for x in(60,65): add(f'exhaustion: 14-day RSI over {x}',lambda D,x=x:D.rsi14>x)
add('exhaustion: above the upper Bollinger band',lambda D:D.bb>2)
if __name__=='__main__':
    for e in('pullback10','k0'): D=build(e);D.to_pickle(f'E_{e}.pkl');print(e,D.id.nunique(),len(D),'last entry',D.din.max().date())
    print('rules',len(RULES))
