"""Do 9Sig, its two picks or its exits help the live stack / wheel (saved daily equity) or the 4% rule (saved trades)? Usage: mix.py MIDAS6_MAIN_DIR"""
import sys; from judge import new,trends,expo,run,sig9,TT,P,bh,np,pd
from bt import rb
M6=sys.argv[1]
st_=pd.read_csv(f'{M6}/backend/_stack_equity.csv',index_col=0,parse_dates=True)['A+3D take 4x, wait'].dropna()
wh=pd.read_csv(f'{M6}/backend/_wheel_equity.csv',index_col=0,parse_dates=True)['wheel'].dropna()
S={'stack':st_,'wheel':wh}
for k in S: S[k].index=S[k].index.normalize()
a,b='2009-12-31','2026-12-24'; C=pd.DataFrame({k:v.pct_change() for k,v in S.items()}).dropna()
nine=sig9(new,a,b); C['9sig']=nine.pct_change()
for n,g in (('safe',P['P1']),('growth',P['P2'])): C[n]=run(new,expo(new,TT[id(new)],g),a,b,g[3]).pct_change()
C['qqq']=bh(new,a,b).pct_change(); C=C.dropna(); f=rb.reindex(C.index).fillna(0); print(C.index[0].date(),C.index[-1].date(),len(C)); print(C.corr().round(2).to_string())
per=[('all',slice(None)),('<=2023',slice(None,'2023-12-31')),('2024+',slice('2024-01-01',None))]
def m(x): 
    e=(1+x).cumprod(); y=len(x)/252; z=x-f.reindex(x.index); return f"{100*(e.iloc[-1]**(1/y)-1):5.1f} {z.mean()/z.std()*252**.5:5.2f} {100*(e/e.cummax().clip(lower=1)-1).min():6.1f}"
def show(n,x): print(f'{n:34}',' | '.join(m(x.loc[s]) for _,s in per))
for k in ('stack','wheel','9sig','safe','growth','qqq'): show(k,C[k])
for base in ('stack','wheel'):
    print()
    for w in (.05,.1,.2):
        for k in ('9sig','safe','growth'): show(f'{base} + {w:.0%} {k}',(1-w)*C[base]+w*C[k])
        show(f'{base} + {w:.0%} T-bills',(1-w)*C[base]+w*f)
T=TT[id(new)]; ix=new.ix; sg={'ema10':T['ema10'],'ema5':T['ema5'],'mom12':T['mom'],'both':T['ema10']*T['mom']}
print('\nexit used as a filter: strategy only while signal is on (2-day lag to act), else T-bills; placebo = same signal rotated in time')
rng=np.random.default_rng(0)
for base in ('stack','wheel'):
    for n,x in sg.items():
        on=pd.Series(x,ix).shift(2).reindex(C.index).fillna(1.); y=on*C[base]+(1-on)*f; show(f'{base} only while {n} on',y)
        sh=lambda q:(q-f).mean()/(q-f).std()*252**.5; pl=[]
        for _ in range(500):
            o=np.roll(on.values,rng.integers(60,len(on)-60)); pl.append(sh(o*C[base]+(1-o)*f))
        off=C[base][on==0]; print(f"{'':10} days off {100*(on==0).mean():.0f}%, return missed on them {100*((1+off).prod()-1):+.1f}% (Sharpe on those days {off.mean()/off.std()*252**.5:.2f}); beats {np.mean(sh(y)>np.array(pl)):.0%} of placebos")
R=pd.read_csv(f'{M6}/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out']); print()
for en in ('pullback10',):
    D=R[R.entry==en].copy(); print('4% rule trades',len(D),D.d_in.min().date(),D.d_in.max().date())
    for n,x in sg.items():
        s=pd.Series(x,ix).shift(1).reindex(D.d_in,method='ffill').values
        for per_,q in (('all',D.d_in>'1900'),('<=2022',D.d_in<'2023'),('2023+',D.d_in>='2023')):
            z=D[q.values]; t=s[q.values]; h=lambda v:f"n {len(v):3d} mean {100*v.mean():+5.1f}% median {100*v.median():+5.1f}% win {100*(v>0).mean():3.0f}% worst {100*v.min():+.0f}%" if len(v) else 'n 0'
            print(f'{n:6} {per_:7} signal ON: {h(z.r[t>0])}  | OFF: {h(z.r[t==0])}')
        o=D[s==0]; print('       separate OFF months:',o.d_in.dt.to_period('M').nunique())
