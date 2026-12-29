"""Which skipped days create the 'no call unless QQQ gamma<0' gain? Usage as calls.py"""
import os
_s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"calls.py")).read();exec(_s[:_s.index("V={'base'")])
sh=lambda v:(lambda r:r.mean()/r.std()*252**.5)(v.pct_change().dropna());l=L['QQQ gamma<0'];b=wheel(one,0)[0]
days=[d for d in ix if sig[d] and not l[d]];f=lambda v:(round(sh(v[:'2019'])-sh(b[:'2019']),3),round(sh(v['2019-12-31':])-sh(b['2019-12-31':]),3))
g=one.where(l,0);print('all skipped',f(wheel(g,0)[0]),'days',len(days))
for d in days:
    x=one.copy();x[d]=0;y=g.copy();y[d]=.5;a,c=f(wheel(x,0)[0]),f(wheel(y,0)[0])
    if a!=(0,0) or c!=f(wheel(g,0)[0]):print(d.date(),'skip only this day',a,'| skip all but this day',c)
