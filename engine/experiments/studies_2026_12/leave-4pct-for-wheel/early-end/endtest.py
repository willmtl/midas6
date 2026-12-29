import pandas as pd,numpy as np
from endsig import RULES
from audit import eps
rng=np.random.default_rng(2);A={n:pd.read_pickle(f'E_{n}.pkl') for n in('pullback10','k0')}
def res(D,m):
    f=D[m].sort_values('k').drop_duplicates('id')
    if len(f)<4: return None
    e=f.id.map(eps(f.id));g=f.groupby(e).rem.agg(['sum','count']).values;hi=lo=np.nan
    if len(g)>3: z=g[rng.integers(0,len(g),(2000,len(g)))].sum(1);lo,hi=np.percentile(z[:,0]/z[:,1],[5,95])
    w=f.dropna(subset=['wf']);return dict(n=len(f),ep=len(g),rest=f.rem.mean(),lo=lo,hi=hi,fell=100*(f.rem<0).mean(),vsw=(w.wf-w.kf).mean(),sold=f.sold.mean())
rows=[]
for n,f in RULES.items():
    r=dict(rule=n)
    for a,D in A.items():
        for p,q in(('early',D.din<'2023'),('late',D.din>='2023')):
            x=res(D[q],f(D[q]).fillna(False));k=('PB' if a=='pullback10' else 'NO')+'_'+p
            if x: r.update({f'{k}_n':x['n'],f'{k}_ep':x['ep'],f'{k}_rest':x['rest'],f'{k}_ci':f"{x['lo']:+.1f}..{x['hi']:+.1f}",f'{k}_fell%':x['fell'],f'{k}_wheel-keep':x['vsw']})
    rows.append(r)
R=pd.DataFrame(rows).sort_values('PB_early_rest');pd.set_option('display.width',400,'display.max_columns',60,'display.max_colwidth',62)
print('base: rest of trade from the first open after entry day');
for a,D in A.items():
    for p,q in(('early',D.din<'2023'),('late',D.din>='2023')): b=D[q&(D.k==1)];print(a,p,len(b),'mean',b.rem.mean().round(2),'fell%',(100*(b.rem<0).mean()).round())
print('\n"rest" = average return still to come after the signal (positive = selling cost you that). wheel-keep > 0 = switching won')
c=[x for x in R.columns if x.startswith('PB') or x=='rule'];print(R[c].round(1).to_string(index=False))
c=['rule']+[x for x in R.columns if x.startswith('NO')];print(R[c].round(1).to_string(index=False))
R.to_csv('end_rules.csv',index=False)
for k in('PB_early','PB_late','NO_early','NO_late'):
    g=R.dropna(subset=[k+'_rest']);print(k,'rules',len(g),'rest<0:',(g[k+'_rest']<0).sum(),'wheel beat keep:',(g[k+'_wheel-keep']>0).sum())
g=R.dropna(subset=['PB_early_rest','PB_late_rest']);print('rank corr early vs late, pullback:',g.PB_early_rest.corr(g.PB_late_rest,method='spearman').round(2));g=R.dropna(subset=['NO_early_rest','NO_late_rest']);print('next-open:',g.NO_early_rest.corr(g.NO_late_rest,method='spearman').round(2))
