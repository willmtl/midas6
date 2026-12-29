import pandas as pd,numpy as np,sys
rng=np.random.default_rng(1);cols={'f':('kf','wf'),'l':('kl','wl')}
def eps(ids):   # independent clusters: entries whose 21-session windows overlap are one episode
    d=pd.Series({i:pd.Timestamp(i.split()[-1]) for i in ids}).sort_values();e={};n=0;last=None
    for i,x in d.items():
        if last is not None and (x-last).days>30: n+=1
        e[i]=n;last=x
    return e
def stat(D,w):   # D: rows; average within a trade first, then across trades; bootstrap whole episodes
    k,v=cols[w];D=D.dropna(subset=[v]);
    if D.empty: return None
    a=D.groupby('id')[[k,v]].mean();a['x']=a[v]-a[k];a['e']=pd.Series(eps(a.index));g=a.groupby('e').x.agg(['sum','count']).values
    if len(g)>3:
        z=g[rng.integers(0,len(g),(3000,len(g)))].sum(1);ci='%+.1f..%+.1f'%tuple(np.percentile(z[:,0]/z[:,1],[5,95]))
    else: ci='n/a'
    return dict(trades=len(a),episodes=len(g),keep=a[k].mean(),wheel=a[v].mean(),diff=a.x.mean(),ci90=ci,sw_wins=100*(a.x>0).mean(),median_diff=a.x.median(),ep_wins=100*(a.groupby('e').x.mean()>0).mean())
def show(t,L):
    r=[dict(row=n,**s) for n,s in L if s];print('\n##',t);print(pd.DataFrame(r).round(1).to_string(index=False) if r else 'none')
B=[0,20,25,30,35,45,200]
def lev(D): return [(str(b),g) for b,g in D.groupby(pd.cut(D.vxn,B,right=False),observed=True)]
def first(D,m): return D[m&(D.k>0)].sort_values('k').drop_duplicates('id')
if __name__=='__main__':
    R=pd.read_pickle('A_pullback10.pkl');K=pd.read_pickle('A_k0.pkl')
    top=R.drop_duplicates('id').nlargest(0,'r')
    # biggest gains from keeping rather than switching, per trade
    a=R.dropna(subset=['wf']).groupby('id')[['kf','wf']].mean();big=(a.kf-a.wf).nlargest(16).index
    for w,n in(('f','simple wheel, real quotes, to 2025'),('l','logged wheel 2020-03..2026')):
        show('LEVEL '+n,[(b,stat(g,w)) for b,g in lev(R)]+[('ALL',stat(R,w))])
    show('LEVEL without 2020, simple wheel',[(b,stat(g,'f')) for b,g in lev(R[R.din.dt.year!=2020])]+[('ALL',stat(R[R.din.dt.year!=2020],'f'))])
    show('LEVEL without the 16 trades (10%) that most favoured keeping',[(b,stat(g,'f')) for b,g in lev(R[~R.id.isin(big)])]+[('ALL',stat(R[~R.id.isin(big)],'f'))])
    show('LEVEL next-open entries, simple wheel',[(b,stat(g,'f')) for b,g in lev(K)]+[('ALL',stat(K,'f'))])
    show('ALL by year, simple wheel',[(y,stat(g,'f')) for y,g in R.groupby(R.din.dt.year)]);show('ALL by year, logged wheel',[(y,stat(g,'l')) for y,g in R.groupby(R.din.dt.year)])
    show('losing and VXN<20',[(n,stat(D[(D.cur<0)&(D.vxn<20)],w)) for n,D,w in(('pull f',R,'f'),('pull l',R,'l'),('k0 f',K,'f'),('k0 l',K,'l'))])
    print('\n===================== RISING IV (VXN known the evening before, act at next close) =====================')
    S={'1d':('c1',[3,5,10,15]),'3d':('c3',[5,10,20]),'5d':('c5',[5,10,20,30]),'10d':('c10',[10,20,30]),'since entry':('ent',[5,10,20,30]),'vs 20d avg':('ma',[0,10,20])}
    for nm,D in(('pullback10',R),('next-open',K)):
      for w in 'fl':
        L=[]
        for n,(c,ths) in S.items():
            L+=[(f'{n} >= +{x}%',stat(first(D,D[c]>=x),w)) for x in ths]
        L.append(('new high since entry',stat(first(D,D.rng),w)))
        show(f'first trigger, {nm}, wheel={w}',L)
    show('contrast: 5d change buckets, simple',[(str(b),stat(g,'f')) for b,g in R.groupby(pd.cut(R.c5,[-90,-10,0,10,20,300]),observed=True)])
    show('contrast: 5d change buckets, logged',[(str(b),stat(g,'l')) for b,g in R.groupby(pd.cut(R.c5,[-90,-10,0,10,20,300]),observed=True)])
    show('rising 5d>=10 split',[(f'{n} {w}',stat(first(D,m),w)) for w in 'fl' for n,D,m in(('trade losing',R,(R.c5>=10)&(R.cur<0)),('trade winning',R,(R.c5>=10)&(R.cur>=0)),('VXN<25',R,(R.c5>=10)&(R.vxn<25)),('VXN 25+',R,(R.c5>=10)&(R.vxn>=25)),('entered <2023',R,(R.c5>=10)&(R.din<'2023')),('entered 2023+',R,(R.c5>=10)&(R.din>='2023')),('no 2020',R,(R.c5>=10)&(R.din.dt.year!=2020)))])
    # full policy: average result per trade window, all rules, choose on <2023, judge on 2023+
    print('\n## POLICY pick on <2023, judge on 2023+ (mean % per trade window from first close after entry; keep = never leave)')
    for w in 'fl':
        k,v=cols[w];D=R.dropna(subset=[v]);b=D[D.k==0].set_index('id');base=b[k];out=[]
        for n,(c,ths) in S.items():
            for x in ths:
                f=first(D,D[c]>=x).set_index('id');u=base.copy()
                # value from close 0: move to trigger close, then wheel
                u[f.index]=((1+f.cur/100)/(1+b.cur[f.index]/100)*(1+f[v]/100)-1)*100;yr=b.din<'2023'
                out.append((f'{n}>={x}',u[yr].mean(),base[yr].mean(),u[~yr].mean(),base[~yr].mean(),len(f)))
        o=pd.DataFrame(out,columns='rule early early_keep late late_keep left_early_n'.split()).sort_values('early',ascending=False);print(w);print(o.round(2).to_string(index=False))
