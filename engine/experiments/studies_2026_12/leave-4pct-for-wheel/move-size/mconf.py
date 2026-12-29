import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from mwhy import *
from core import wheel,pos,cal
b=tg[.20]
def boot(v,ref=None):
    x=pd.DataFrame(dict(m=T.month[v].astype(str),r=b[v]));g=[a.r.values for _,a in x.groupby('m')];z=[np.concatenate([g[i] for i in rng.integers(0,len(g),len(g))]).mean() for _ in range(3000)];return round(b[v].mean(),1),np.percentile(z,[5,95]).round(1).tolist(),f'n{v.sum()} months{len(g)}'
late=(~T.early).values;hi=(T.sc=='3-4 signs').values;lo=(T.sc=='0 signs').values;mid=~hi&~lo
for nm,v in(('late 0',late&lo),('late 1-2',late&mid),('late 3-4',late&hi),('early 0',~late&lo),('early 3-4',~late&hi)): print(nm,boot(v),'biggest month',T.month[v].value_counts().head(3).to_dict())
big=T.month[late&hi].value_counts().index[0];print('late 3-4 without',big,boot(late&hi&(T.month!=big).values))
# late difference hi-lo with months resampled jointly
M=T.month.astype(str).values;u=np.unique(M[late]);D=[]
for _ in range(3000):
    k=np.concatenate([np.flatnonzero(late&(M==m)) for m in rng.choice(u,len(u))]);h,l=k[hi[k]],k[lo[k]]
    if len(h) and len(l): D.append(b[h].mean()-b[l].mean())
print('late, 3-4 minus 0 signs',round(b[late&hi].mean()-b[late&lo].mean(),1),np.percentile(D,[5,95]).round(1))
# against the simple 7-day put wheel over the same 21 sessions (real quotes, 2017 to 12 Dec 2025)
w=np.full(len(T),np.nan)
for i,d in enumerate(T.din):
    p=pos[d]
    if d>=pd.Timestamp('2017-01-10') and p+20<len(cal) and cal[p+20]<=pd.Timestamp('2025-12-12'): w[i]=(wheel(p,p+20)-1)*100
ok=~np.isnan(w)
for nm,v in(('0',lo),('1-2',mid),('3-4',hi)):
    for a,q in(('2017-20',~late),('2021+',late)): k=v&q&ok;print('vs wheel, signs',nm,a,'n',k.sum(),'trade %.1f wheel %.1f, trade won %.0f%%'%(b[k].mean(),w[k].mean(),100*(b[k]>w[k]).mean()))
Qc=pd.read_pickle('QQQ.pkl').c;X=pd.read_pickle('VXN.pkl').c;print('last 25 sessions: VXN max',X.iloc[-25:].max(),'QQQ off high min',round((Qc/Qc.rolling(252).max()-1).iloc[-25:].min()*100,1))
