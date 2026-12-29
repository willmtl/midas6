"""Robustness of the one consistent lead: stock held up while its own sector fell normally -> lags over 20d"""
import sys,ast
from study import *
W=int(sys.argv[1]);D0=build(W,-.02)
src=ast.parse(open('/home/user/willmtl/midas6/sector_holdings.py').read())
H=next(ast.literal_eval(n.value) for n in src.body if isinstance(n,ast.Assign) and n.targets[0].id=='HOLDINGS')
sec={}
for s,v in H.items():
    for k in (v if isinstance(v,(list,tuple,set)) else sum([list(z) for z in v.values() if isinstance(z,(list,tuple))],[]) if isinstance(v,dict) else []):
        k=k[0] if isinstance(k,(tuple,list)) else k
        sec.setdefault(str(k),s)
D0['sec']=D0.k.map(sec);g=D0.groupby(['d','sec']).cap;D0['scap']=g.transform('median').where(g.transform('count')>=5)
for thr in(-.02,-.025,-.03,-.035,-.04):
    D=D0[D0.qr<=thr];D=D.assign(ep=D.d.map(episodes(D.d.unique())));l=f'W{W} {thr}'
    for nm,X in(('first day',first(D)),('all days',D)):
        o=X.scap.between(.7,1.3);a=X[(X.cap<=.5)&o];c=X[X.cap.between(.5,1.5)&o]
        s=(a.groupby(['ep','d']).x20.mean()-c.groupby(['ep','d']).x20.mean()).dropna().groupby('ep').mean()
        # same-sector control
        cs=c.groupby(['d','sec']).x20.mean().rename('cs');z=a.join(cs,on=['d','sec']);z=(z.x20-z.cs).groupby(z.ep).mean()
        l+=f' | {nm} {s.mean()*100:+.2f} t{t(s):+.1f} n{len(s)}, vs own sector {z.mean()*100:+.2f} t{t(z):+.1f}'
    print(l)
