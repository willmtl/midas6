import sys; sys.argv=["x",*__import__("sys").argv[1:3]]
exec(open(__import__("pathlib").Path(__file__).parent/"stack_addon.py").read().split("R = {")[0])
g=st["below"].shift(1).reindex(s.index).astype(bool); rng=np.random.default_rng(0)
import numpy as np
for n,w in W.items():
    a,b=s[w][g[w]],s[w][~g[w]]; print(n,"below minus rest %.1fbp t %.2f"%(1e4*(a.mean()-b.mean()),(a.mean()-b.mean())/np.sqrt(a.var()/len(a)+b.var()/len(b))))
    qr=q.close.pct_change().reindex(s.index)[w]; print("   QQQ itself: below %.1fbp rest %.1fbp"%(1e4*qr[g[w]].mean(),1e4*qr[~g[w]].mean()))
bor=f+.01/252
def lev(m,x): p=pd.Series(np.where(m,x,1.),s.index); return p*s-(p-1)*bor-.0002*p.diff().abs().fillna(0)
base=score(s); 
for x in (1.25,1.5): 
    r=score(lev(g,x)); c=1+(x-1)*g.mean(); r2=score(s*c-(c-1)*bor); print(x,"after below",np.round(r,2),"| same average size every day",np.round(r2,2))
    sh=np.array([score(lev(np.roll(g.values,k),x)) for k in rng.integers(20,len(s)-20,1000)]); print("   shifted copies at least as good, tune CAGR/Sharpe, held CAGR/Sharpe %:",[round(100*(sh[:,i]>=r[i]).mean(),1) for i in (0,1,3,4)])
print("base",np.round(base,2))
