"""1) 9Sig 9%-a-quarter rebalancing on stack/wheel vs fixed weight. 2) 4% rule slot size by EMA exit inside the stack. Usage: prove.py MIDAS6_MAIN_DIR"""
import sys; from judge import new,TT,np,pd,bt
from bt import rb
M6=sys.argv[1]
S={'stack':pd.read_csv(f'{M6}/backend/_stack_equity.csv',index_col=0,parse_dates=True)['A+3D take 4x, wait'].dropna(),'wheel':pd.read_csv(f'{M6}/backend/_wheel_equity.csv',index_col=0,parse_dates=True)['wheel'].dropna()}
C=pd.DataFrame({k:v.pct_change() for k,v in S.items()}).dropna(); f=rb.reindex(C.index).fillna(0); ix=C.index
per=[slice(None),slice(None,'2023-12-31'),slice('2024-01-01',None)]
sh=lambda x:(x-f.reindex(x.index)).mean()/(x-f.reindex(x.index)).std()*252**.5
def m(x):
    e=(1+x).cumprod(); return f"{100*(e.iloc[-1]**(252/len(x))-1):5.1f} {sh(x):5.2f} {100*(e/e.cummax().clip(lower=1)-1).min():6.1f}"
def show(n,x): print(f'P> {n:44}',' | '.join(m(x.loc[s]) for s in per))
print('P> CAGR Sharpe worst: all | to 2023 | 2024+')
q=pd.Series(ix.to_period('Q'),index=ix); QE=(q!=q.shift(-1)).values
def nine(r,w0,g=.09,fixed=None):
    A,B=w0,1-w0; t=A; o=[]; W=[]
    for i in range(len(r)):
        V0=A+B; A*=1+r[i]; B*=1+f.values[i]; V=A+B
        if QE[i]:
            goal=fixed*V if fixed else min(t*(1+g),V); c=abs(goal-A)*.0005; A,B=goal,V-goal-c; t=A
        o.append((A+B)/V0-1); W.append(A/(A+B))
    return pd.Series(o,ix),np.mean(W)
for b in C:
    show(b+' alone',C[b])
    for w in (.6,.8,.9):
        x,a=nine(C[b].values,w); show(f'{b} 9% rebalancing from {w:.0%} (avg {a:.0%} in)',x); show(f'{b} fixed {a:.0%} / T-bills',nine(C[b].values,a,fixed=a)[0])
D=pd.read_csv(f'{M6}/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out']); D=D[(D.entry=='pullback10')&(D.d_in>=ix[0])].sort_values(['d_in','t']).reset_index(drop=True)
px=pd.read_csv('data/swing_px.csv',index_col=0,parse_dates=True); ON=pd.Series(TT[id(new)]['ema10'],new.ix).shift(1); on=ON.reindex(D.d_in,method='ffill').values
paths=[]
for z in D.itertuples():      # daily path from closes, last day forced to the logged trade result
    k=ix[(ix>=z.d_in)&(ix<=z.d_out)]; t=z.t.replace('.','-'); s=px[t].reindex(k).ffill() if t in px else pd.Series(np.nan,k)
    if len(k)<1 or z.d_out>ix[-1]: paths.append(None); continue
    e0=s.iloc[-1]/(1+z.r) if s.notna().all() else np.nan
    v=(s/e0).values if e0==e0 else np.linspace(1,1+z.r,len(k)+1)[1:]
    v=v.copy(); v[-1]=1+z.r-.001; paths.append((k,np.diff(np.r_[1.,v])))
def sleeve(on,sz_on,sz_off,cap=.30,order=None):
    pnl=pd.Series(0.,ix); use=pd.Series(0.,ix); n=0
    for i in range(len(D)):
        if paths[i] is None: continue
        s=sz_on if on[i]>0 else sz_off; k,d=paths[i]
        if s==0 or use[k].max()+s>cap+1e-9: continue
        use[k]+=s; pnl[k]+=s*d; n+=1
    return (1-use)*C['stack']+pnl,n,use.mean()
print('P> trades in window',sum(p is not None for p in paths),'during exit',sum((p is not None) and o==0 for p,o in zip(paths,on)))
base=None
for n,a,b in (('6% always (live)',.06,.06),('skip during exit',.06,0),('3% during exit',.06,.03),('9% during exit',.06,.09),('12% during exit',.06,.12),('only during exit, 6%',0,.06),('3% normal, 6% during exit',.03,.06),('6% x0.75 always',.045,.045)):
    x,k,u=sleeve(on,a,b); show(f'stack+4% rule: {n} ({k} tr, {u:.0%} used)',x)
x0=sleeve(on,.06,.06)[0]; 
for nm,a,b in (('9% during exit',.06,.09),('12% during exit',.06,.12)):
    x=sleeve(on,a,b)[0]; rng=np.random.default_rng(0); d=(x-x0).values; N=len(d); X=x.values-f.values; Y=x0.values-f.values; o=[]
    for _ in range(2000):
        j=((rng.integers(0,N,N//42+1)[:,None]+np.arange(42))%N).ravel()[:N]; o.append((X[j].mean()/X[j].std()-Y[j].mean()/Y[j].std())*252**.5)
    print('P>',nm,'vs live: Sharpe diff 90%',np.percentile(o,[5,95]).round(2),'extra %/yr',round(d.mean()*25200,2))
print('P> bigger total cap')
for cap in (.45,.60):
    for n,a,b in (('6% always',.06,.06),('9% during exit',.06,.09),('12% during exit',.06,.12)):
        x,k,u=sleeve(on,a,b,cap); show(f'cap {cap:.0%}: {n} ({k} tr)',x)
# extra room only during exits: normal days keep the 30% cap
def sl2(cap_off,sz):
    pnl=pd.Series(0.,ix); use=pd.Series(0.,ix); n=0
    for i in range(len(D)):
        if paths[i] is None: continue
        s,c=(.06,.30) if on[i]>0 else (sz,cap_off); k,d=paths[i]
        if use[k].max()+s>c+1e-9: continue
        use[k]+=s; pnl[k]+=s*d; n+=1
    return (1-use)*C['stack']+pnl,n
rng=np.random.default_rng(0)
for c,s in ((.45,.06),(.60,.06),(.45,.09),(.60,.12)):
    x,n=sl2(c,s); show(f'exit-only cap {c:.0%}, slot {s:.0%} ({n} tr)',x)
    X=(x-f).values;Y=(x0-f).values;L=len(X);o=[]
    for _ in range(2000):
        j=((rng.integers(0,L,L//42+1)[:,None]+np.arange(42))%L).ravel()[:L]; o.append((X[j].mean()/X[j].std()-Y[j].mean()/Y[j].std())*252**.5)
    print('P>    Sharpe diff vs live 90%',np.percentile(o,[5,95]).round(2),'extra %/yr',round((x-x0).mean()*25200,2),'by year',{y:round(100*v,1) for y,v in (x-x0).groupby(ix.year).sum().items() if abs(v)>.001})
