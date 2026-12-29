import pandas as pd, numpy as np
R='/home/user/midas6-main/engine/reports/'
a=pd.read_csv(R+'buyback_authsize_rows.csv',parse_dates=['filed']); a['ticker']=a.ticker.astype(str)
x=pd.read_csv(R+'buyback_authsize_exec_rows.csv',parse_dates=['filed','day'])
# recompute the trade from raw open/close
x['re']=x.close/x.open-1-(x.spy_close/x.spy_open-1)
g=x[x.day-x.filed<pd.Timedelta(days=10)]
print('raw-price rows',len(x),'misdated dropped',len(x)-len(g),'| recomputed vs stored: corr %.4f, med abs diff %.2f bp'%(g.re.corr(g.oc_rows),1e4*(g.re-g.oc_rows).abs().median()))
rng=np.random.default_rng(0)
def st(d,c='oc',cost=.001):
    v=(d[c]-cost).dropna()
    if len(v)<8: return f'n {len(v)}'
    dd=d.loc[v.index]; days=v.groupby(dd.filed).mean()
    G=[z.values for _,z in v.groupby(dd.filed)]
    b=[np.concatenate([G[i] for i in rng.integers(0,len(G),len(G))]).mean() for _ in range(2000)]
    s=v.sort_values()
    return f'n {len(v):4d} mean {1e2*v.mean():+.2f}% med {1e2*v.median():+.2f}% win {100*(v>0).mean():.0f}% CI95 [{1e2*np.percentile(b,2.5):+.2f},{1e2*np.percentile(b,97.5):+.2f}] ex-best5 {1e2*s[:-5].mean():+.2f}%'
IS=lambda d:d[d.filed<'2021']; OOS=lambda d:d[d.filed>='2021']
def show(l,d,**k): print(f'{l:26s} ALL {st(d,**k)}\n{"":26s}  IS {st(IS(d),**k)}\n{"":26s} OOS {st(OOS(d),**k)}')
b=a[a.mcap>=1e9]
print('\nSIZE, company >= $1B, net 10bp vs SPY')
for lo,hi in((0,.015),(.015,.03),(.03,.05),(.05,.1),(.1,9)): show(f'{lo:.1%}-{hi:.1%}',b[(b.sz>=lo)&(b.sz<hi)])
show('<5%',b[b.sz<.05]); show('>=5%',b[b.sz>=.05])
d=[]
hi=(b[b.sz>=.05].oc-.001).dropna().values; lo=(b[b.sz<.05].oc-.001).dropna().values
d=[rng.choice(hi,len(hi)).mean()-rng.choice(lo,len(lo)).mean() for _ in range(5000)]
print('big minus small %.2f%% CI [%.2f,%.2f]'%(1e2*(hi.mean()-lo.mean()),*(1e2*np.percentile(d,[2.5,97.5]))))
print('\nCOMPANY SIZE, auth >=5%')
for lo_,hi_ in((1e9,5e9),(5e9,5e10),(5e10,1e14)): show(f'${lo_/1e9:.0f}-{hi_/1e9:.0f}B',b[(b.sz>=.05)&(b.mcap>=lo_)&(b.mcap<hi_)])
print('\nMOST LIKE NVIDIA: company >= $50B/$200B, auth <5%')
show('>=50B,<5%',b[(b.sz<.05)&(b.mcap>=5e10)]); show('>=200B,any',b[b.mcap>=2e11])
print('\nHOLD after filing-session close, y5/y21 vs SPY (no cost)')
for c in('y5','y21'):
  for l,q in(('<5%',b[b.sz<.05]),('>=5%',b[b.sz>=.05]),('>=5%, >=$50B',b[(b.sz>=.05)&(b.mcap>=5e10)])): show(c+' '+l,q,c=c,cost=0)
print(b[b.mcap>=2e11][['ticker','filed','auth','sz','oc','y21']].to_string())
s=pd.read_csv(R+'swing_borrow_split_rows.csv'); print(s.groupby('entry').agg(n=('r','size'),m=('r','mean'),a=('d_in','min'),z=('d_in','max'))); print(s.rule.value_counts()); 
c=pd.read_csv(R+'swing_cc_target_rows.csv'); print(c.groupby(['i','t','d_in']).ngroups,c.d_in.min(),c.d_in.max())
