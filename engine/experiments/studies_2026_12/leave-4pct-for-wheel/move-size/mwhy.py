import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from msize import *
# distinct families, highest early-AUC sign of each: market selloff, fear, stock volatility, signal size. cuts = early top-100 medians
cut={s:T[s][E0].median() for s in('qdd','vxn','volj','sigday')};print('cuts',{k:round(v,2) for k,v in cut.items()})
sc=(T.qdd<=cut['qdd']).astype(int)+(T.vxn>=cut['vxn'])+(T.volj>=cut['volj'])+(T.sigday>=cut['sigday']);T['sc']=pd.cut(sc,[-1,0,2,4],labels=['0 signs','1-2 signs','3-4 signs'])
tg={x:score(play(full(x))) for x in(.05,.10,.15,.20,.30)}
def tab(v,lab,by='sc'):
    r=[]
    for g,ix in T[v].groupby(by,observed=True).groups.items(): r.append(dict(set=lab,grp=g,n=len(ix),small=100*(T.mfe[ix]<10).mean(),mid=100*T.mfe[ix].between(10,20,inclusive='left').mean(),big=100*(T.mfe[ix]>=20).mean(),**{f'+{x*100:g}%':tg[x][ix].mean() for x in tg},loss10=100*(play(full(.2))[0][ix]<=-.10).mean(),win=100*(play(full(.2))[0][ix]>0).mean()))
    return pd.DataFrame(r)
print(pd.concat([tab(v,k) for k,v in S.items()]+[tab(~T.early,'ALL 2021+'),tab(T.early,'ALL <=2020')]).round(1).to_string(index=False))
d=T[~T.early&((T.mfe<10)|(T.mfe>=20))];print('score AUC late',round(auc(d.mfe>=20,sc[d.index]),2))
# is the 5-day sign real, or only counting gains already made? judge what is still to come after day 5
fwd=(Hh[:,5:].max(1)/C[:,4]-1)*100;rem=(C[:,-1]/C[:,4]-1)*100
for s in('high5','gain5'):
    for k,v in S.items():
        a=T[s][v];print(s,k,'AUC for a further +10%% from day 5: %.2f'%auc(fwd[v]>=10,a),'| rest of trade, weak third %.1f vs strong third %.1f'%(rem[v][(a<=a.quantile(1/3)).values].mean(),rem[v][(a>=a.quantile(2/3)).values].mean()))
# ceiling: what a perfect forecast of the peak would be worth, and why low targets lose
mf=T.mfe.values
for k,v in S.items():
    for lo in(.05,.10):
        small=(mf<10)&v.values;big=(mf>=20)&v.values
        print(k,f'+{lo*100:g}% vs +20%: gain on trades peaking <10% {(tg[lo]-tg[.2])[small].mean():+.1f} (n{small.sum()}), cost on trades peaking 20%+ {(tg[lo]-tg[.2])[big].mean():+.1f} (n{big.sum()})',end=' ; ')
    print()
# do the four signs hold on the repo's own logged trades?
R=pd.read_csv('m6/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in']);R=R[R.entry=='pullback10'].merge(T[['t','din','sc','mfe']],left_on=['t','d_in'],right_on=['t','din']);print('repo-logged trades (r with the live exit):');print(R.groupby(['sc',R.d_in.dt.year>2020],observed=True).agg(n=('r','size'),r=('r',lambda x:x.mean()*100),big=('mfe',lambda x:100*(x>=20).mean())).round(1).to_string())
# within-month test: does the sign separate stocks inside the same selloff?
for s in('volj','sigday','vr','mom12','beta'):
    u=[]
    for _,g in T.groupby(T.din.dt.to_period('M')):
        h=g[(g.mfe<10)|(g.mfe>=20)]
        if (h.mfe>=20).nunique()==2 and len(h)>=6: u.append((auc(h.mfe>=20,h[s].fillna(0)),len(h)))
    u=np.array(u);print('same-month AUC',NAME[s],round((u[:,0]*u[:,1]).sum()/u[:,1].sum(),2),'months',len(u))
x=T[(T.t=='GS')&(T.din=='2025-04-11')].iloc[0];s=pd.read_pickle('ax/GS.pkl');i=s.index.get_loc(x.din);print('hand check GS',s.index[i].date(),'open',s.o.iloc[i],'max high 21',s.h.iloc[i:i+21].max(),'mfe',round((s.h.iloc[i:i+21].max()/s.o.iloc[i]-1)*100,2),'code',round(x.mfe,2),'| 20d vol',round(s.c.pct_change().iloc[i-20:i].std()*100,3),round(x.volj,3),'| signal',x.sig.date(),round(x.sigday,2),round((s.c[x.sig]/s.c.shift()[x.sig]-1)*100,2))
print('today: QQQ off high',round((Q_:=pd.read_pickle('QQQ.pkl').c).iloc[-1]/Q_.iloc[-252:].max()*100-100,1),'VXN',pd.read_pickle('VXN.pkl').c.iloc[-1])
