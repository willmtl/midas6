import pandas as pd,numpy as np
R=pd.read_pickle('R.pkl');SW=.25   # % cost of leaving the stock early (spread, commission)
rng=np.random.default_rng(0)
def ci(x,m):
    g=x.groupby(m).agg(['sum','count']).values
    if len(g)<4: return '   n/a'
    z=g[rng.integers(0,len(g),(2000,len(g)))].sum(1);a=np.percentile(z[:,0]/z[:,1],[5,95]);return f'{a[0]:+.1f}..{a[1]:+.1f} ({len(g)}mo)'
def tab(D,w,key,bins,ttl):
    print('\n##',ttl)
    D=D.dropna(subset=[w])
    for iv,g in D.groupby(pd.cut(D[key],bins,right=False),observed=True):
        x=g[w]-SW-g.stk;tr=g.groupby(['t','din']).ngroups
        print(f'{str(iv):16s} days {len(g):4d} trades {tr:3d} stay {g.stk.mean():+5.1f} wheel {g[w].mean():+5.1f} switch-stay {x.mean():+5.1f} [{ci(x,g.d.dt.to_period("M"))}] switch wins {100*(x>0).mean():3.0f}%  p5 stay {g.stk.quantile(.05):+.0f} wheel {g[w].quantile(.05):+.0f}')
B=[0,20,25,30,35,45,200]
P=R[R.e=='pullback10']
for w,n in(('wh','fresh put wheel, real quotes to 2025'),('wb','your logged wheel 2020-03..2026')):
    tab(P,w,'vxn',B,'pullback10 by VXN; '+n)
tab(P,'wh','rk',[0,25,50,75,90,101],'by VXN 1y rank')
tab(P,'wh','dv',[-90,-20,-5,5,20,300],'by VXN change since entry %')
tab(P,'wh','cur',[-90,-10,-5,0,5,10,50],'by open profit %')
tab(P[P.cur<0],'wh','vxn',B,'losing trades only, by VXN'); tab(P[P.cur>=0],'wh','vxn',B,'winning trades, by VXN'); tab(P[P.cur>=10],'wh','vxn',[0,25,35,200],'up 10%+ by VXN')
tab(P[P.d<'2023'],'wh','vxn',B,'to 2022');tab(P[P.d>='2023'],'wb','vxn',B,'2023+ (logged wheel)')
tab(R[R.e=='k0'],'wh','vxn',B,'next-open entry, by VXN')
print('\n## policy: leave at first close VXN crosses level; mean per-trade result over the trade window, %')
for w in('wh','wb'):
  D=P.dropna(subset=[w]).sort_values('k');G=[g for _,g in D.groupby(['t','din'])]
  for per,H in(('all',G),('<2023',[g for g in G if g.din.iloc[0]<pd.Timestamp('2023')]),('2023+',[g for g in G if g.din.iloc[0]>=pd.Timestamp('2023')])):
    b=np.mean([g.r.iloc[0] for g in H]);o=[f'{w} {per} n{len(H)} stay {b:.1f}']
    for nm,f in [(f'VXN>={x}',lambda g,x=x:g.vxn>=x) for x in(25,30,35,40,50)]+[(f'VXN<{x}',lambda g,x=x:g.vxn<x) for x in(20,25,30)]+[(f'+{x}%',lambda g,x=x:g.dv>=x) for x in(10,20,40)]:
        v=[];n=0
        for g in H:
            m=g[f(g)&(g.k>0)]
            if len(m): z=m.iloc[0];v.append(((1+z.cur/100)*(1+(z[w]-SW)/100)-1)*100);n+=1
            else: v.append(g.r.iloc[0])
        o.append(f'{nm}: {np.mean(v):.1f} ({n})')
    print(' | '.join(o))
