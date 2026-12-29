import pandas as pd,numpy as np
from endsig import RULES
from audit import eps
from core import pos,cal
rng=np.random.default_rng(3)
A={n:pd.read_pickle(f'E_{n}.pkl') for n in('pullback10','k0')}
print('rest of trade by day held');P=A['pullback10'];print(P.groupby(pd.cut(P.k,[0,3,6,10,15,21])).rem.agg(['mean','median',lambda x:100*(x<0).mean(),'count']).round(1).to_string())
# is any rule worse than an ordinary open trade on the same day number? (all trades of that entry type and era); placebo = same-day draws from other trades
out=[]
for a,D in A.items():
    for p,q in(('early',D.din<'2023'),('late',D.din>='2023')):
        X=D[q];pool={k:g.rem.values for k,g in X.groupby('k')}
        for n,f in RULES.items():
            s=X[f(X).fillna(False)].sort_values('k').drop_duplicates('id')
            if len(s)<8: continue
            ex=s.rem.values-np.array([pool[k].mean() for k in s.k]);g=pd.DataFrame(dict(e=s.id.map(eps(s.id)).values,x=ex)).groupby('e').x.agg(['sum','count']).values
            hi=np.nan
            if len(g)>3: z=g[rng.integers(0,len(g),(1000,len(g)))].sum(1);hi=np.percentile(z[:,0]/z[:,1],95)
            out.append((n,a[:2]+'_'+p,ex.mean(),hi))
o=pd.DataFrame(out,columns='rule set x hi'.split());w=o.pivot(index='rule',columns='set',values='x');h=o.pivot(index='rule',columns='set',values='hi')
print('\nrest of trade vs an ordinary trade on the same day (negative = weaker than usual); rules negative in all four sets:')
m=(w<0).all(axis=1);print(w[m].join(h[m],rsuffix='_hi95').round(1).sort_values('pu_early').to_string());print('negative in all four',m.sum(),'of',len(w),'; of those with 95% bound < 0 in all four',((h[m]<0).all(axis=1)).sum())
# account view: exit rule applied to every trade, mean per trade, cash or wheel after
print('\nwhole-trade result per rule, freed cash idle | early / late (hold rule in brackets)')
for n in('volume fades: 3d avg < 0.6x its 50d avg','day 15 and gain still under 5%','exhaustion: 2-day RSI over 95','no new closing high for 7 sessions, trade up 5%+ at best','gave back 33% of a 10%+ peak gain'):
    r=[]
    for a,D in A.items():
        for q in(D.din<'2023',D.din>='2023'):
            X=D[q];b=X.drop_duplicates('id').set_index('id').r;s=X[RULES[n](X).fillna(False)].sort_values('k').drop_duplicates('id').set_index('id');u=b.copy();u[s.index]=s.sold;r.append(f'{u.mean():.1f} ({b.mean():.1f}), {len(s)}/{len(b)} sold, worst5% {u.quantile(.05):.0f} ({b.quantile(.05):.0f})')
    print(n,'|',' | '.join(r))
# hand check of one signal
R=RULES['volume fades: 3d avg < 0.6x its 50d avg'];s=P[R(P)&(P.din>='2023')].sort_values('k').drop_duplicates('id').iloc[0];t=s.id.split()[0];x=pd.read_pickle(f'st/{t}.pkl');i=x.index.get_loc(s.d)
print('\nhand check',s.id,'signal',s.d.date(),'day',s.k,'vol3/50 by hand',round(x.v.iloc[i-2:i+1].mean()/x.v.iloc[i-49:i+1].mean(),3),'code',round(s.v3,3),'sell open',round(x.o.iloc[i+1],2),'entry open',round(x.o[s.din],2),'sold % by hand',round((x.o.iloc[i+1]/x.o[s.din]-1)*100,2),'code',round(s.sold,2),'trade r',round(s.r,1),'rest by hand',round(((1+s.r/100)/(1+s.sold/100)-1)*100,2),'code',round(s.rem,2))
