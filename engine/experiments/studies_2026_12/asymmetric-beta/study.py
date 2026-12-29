"""Beta-break study. Signal uses data to close t only; beta window ends BEFORE the drop window."""
import pandas as pd,numpy as np,warnings;warnings.filterwarnings('ignore')
P=pd.read_pickle('data/px.pkl')
eq=[k for k,(i,d) in P.items() if i=='EQUITY' and len(d)>300]
idx=P['QQQ'][1].index; idx=idx[idx<'2026-12-28']
f=lambda c,ks:pd.DataFrame({k:P[k][1][c] for k in ks}).reindex(idx).astype(float)
A=f('a',eq);C=f('c',eq);V=f('v',eq);O=f('o',eq)
q=P['QQQ'][1]['a'].reindex(idx).astype(float)
R=A.pct_change(fill_method=None).where(lambda x:x.abs()<.8);rq=q.pct_change()
DV=(C*V).rolling(20,min_periods=15).median().shift(1)
B=120
def beta(W):
    m=R.rolling(B,min_periods=100)
    x=rq; cov=R.mul(x,axis=0).rolling(B,min_periods=100).mean()-m.mean().mul(x.rolling(B).mean(),axis=0)
    var=x.rolling(B).var(ddof=0); b=cov.div(var,axis=0)
    cor=cov.div(m.std(ddof=0)).div(x.rolling(B).std(ddof=0),axis=0)
    rs=np.sqrt((m.var(ddof=0)-b.pow(2).mul(var,axis=0)).clip(lower=0))
    return b.shift(W),cor.shift(W),rs.shift(W)
HZ=[1,3,5,10,20]
def build(W,thr,lo=-1,delay=0,up=False):
    b,cor,rs=beta(W); SR=A/A.shift(W)-1; QR=q/q.shift(W)-1
    days=(QR>=-thr) if up else (QR<=thr)
    days=days&(QR>lo)
    fw={h:(A.shift(-h-delay)/A.shift(-delay)-1) for h in HZ}; fq={h:(q.shift(-h-delay)/q.shift(-delay)-1) for h in HZ}
    rows=[]
    for d in idx[days.values]:
        o=pd.DataFrame({'b':b.loc[d],'cor':cor.loc[d],'rs':rs.loc[d],'sr':SR.loc[d],'dv':DV.loc[d],'px':C.loc[d],
          'mx':R.loc[:d].iloc[-W:].sub(rq.loc[:d].iloc[-W:],axis=0).abs().max()})
        for h in HZ:o[f'f{h}']=fw[h].loc[d];o[f'x{h}']=fw[h].loc[d]-b.loc[d]*fq[h].loc[d]
        o['d']=d;o['qr']=QR.loc[d];rows.append(o.reset_index(names='k'))
    D=pd.concat(rows).dropna(subset=['b','cor','sr','dv'])
    D=D[(D.dv>50e6)&(D.b>=.7)&(D.cor>=.4)]
    D['cap']=D.sr/(D.b*D.qr)          # 1 = usual, .5 = half the usual drop
    D['z']=(D.sr-D.b*D.qr)/(D.rs*np.sqrt(W))
    return D
def episodes(ds,gap=20):
    """group event days; new episode when > gap trading days since the episode's first day"""
    pos={d:i for i,d in enumerate(idx)};s=None;e={};n=-1
    for d in sorted(ds):
        if s is None or pos[d]-s>gap:s=pos[d];n+=1
        e[d]=n
    return e
def first(D):
    e=episodes(D.d.unique());D=D.assign(ep=D.d.map(e))
    return D[D.d==D.groupby('ep').d.transform('min')]
def t(x):x=x.dropna();return x.mean()/(x.std()/np.sqrt(len(x))) if len(x)>2 else np.nan
def spread(D,mask,ctl,col='x'):
    """same-date signal minus control mean, equal weight per episode"""
    out={}
    for h in HZ:
        c=f'{col}{h}';s=(D[mask].groupby('d')[c].mean()-D[ctl].groupby('d')[c].mean()).dropna()
        out[h]=f'{s.mean()*1e2:+.2f}% t={t(s):+.1f} win={100*(s>0).mean():.0f}% n={len(s)}'
    return out
