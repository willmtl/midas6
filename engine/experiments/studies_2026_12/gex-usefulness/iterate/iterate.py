"""Usage: python iterate.py OPT_REPO DIX.csv vix.csv PX_DIR PUTS_TRADES.csv CONDOR_TRADES.csv OUTDIR"""
import sys,json,duckdb,numpy as np,pandas as pd
R,DIX,VIX,PX,PT,CT,OUT=sys.argv[1:8]
def yh(t):
    r=json.load(open(f'{PX}/{t}.json'))['chart']['result'][0];s=pd.Series(r['indicators']['adjclose'][0]['adjclose'],pd.to_datetime(r['timestamp'],unit='s').normalize(),dtype=float).dropna();return s[~s.index.duplicated()]
P=pd.DataFrame({t.lower():yh(t) for t in('SPY','QQQ')}).dropna();ret=P.pct_change().fillna(0)
tb=pd.read_csv(f'{PX}/tb.csv',na_values='.');tb=pd.Series(tb.iloc[:,1].values,pd.to_datetime(tb.iloc[:,0])).ffill().reindex(P.index,method='ffill')/100/252
g=pd.read_csv(DIX,parse_dates=['date']).set_index('date').sort_index();v=pd.read_csv(VIX);v.columns=[c.lower() for c in v.columns];v=pd.Series(v.close.values,pd.to_datetime(v.date))
S=pd.DataFrame({'g':(g.gex/g.price**2).rolling(252,min_periods=120).rank(pct=True).shift(),'v':v.reindex(g.index).shift()}).reindex(P.index)
IDX=P.index[(P.index>='2012-05-01')];OPTEND=pd.Timestamp('2025-12-12')
wk=IDX.to_period('W');ENT=IDX[np.r_[wk[:-1]!=wk[1:],False]]
a=pd.read_csv(PT,parse_dates=['d','e']);a=a[a.d.isin(ENT)];RUNG={7:1,30:5,45:7}
res={}
def cond(n,d):
    s=S.reindex(d);lo=(s.g<1/3).values;hv=(s.v>25).values
    return {'always':np.ones(len(d)),'skip low gamma':1.*~lo,'only low gamma':1.*lo,'half, full if VIX>25':np.where(hv,1,.5),'half, full if low gamma':np.where(lo,1,.5)}[n] if n[0]!='~' else {'~low gamma':1.*lo,'~VIX>25':1.*hv,'~low gamma and VIX>25':1.*(lo&hv),'~high gamma':1.*~lo}[n]
for t in('spy','qqq'):
    m=duckdb.sql(f"""with p as (select distinct d::date d,e::date e,k from a where tk='{t}')
      select p.d,p.e,p.k,c.date::date dt,(c.bid+c.ask)/2 m from '{R}/{t}/options_20[12]*.parquet' c join p on c.expiration::date=p.e and c.strike=p.k and c.type='put' and c.date::date>=p.d and c.date::date<p.e where c.ask>0""").df()
    for c in('d','e','dt'):m[c]=pd.to_datetime(m[c])
    M={k:x.drop_duplicates('dt').set_index('dt').m for k,x in m.groupby(['d','e','k'])}
    for (n,dl),x in a[a.tk==t].groupby(['dte','tgt']):
        put=pd.DataFrame(0.,IDX,range(len(x)))
        for i,o in enumerate(x.itertuples()):
            days=IDX[(IDX>=o.d)&(IDX<=o.e)];mk=M[(o.d,o.e,o.k)].reindex(days).ffill().values.copy();mk[-1]=max(o.k-o.se,0)
            put.loc[days,i]=np.r_[o.bid-.0065-mk[0],-np.diff(mk)]/o.k
        w=1/RUNG[n];held=pd.DataFrame({i:(IDX>o.d)&(IDX<=o.e) for i,o in enumerate(x.itertuples())},index=IDX)
        for s in('always','skip low gamma','only low gamma','half, full if VIX>25','half, full if low gamma'):
            res[('puts only',t,f'{n}d {dl:.2f}',s)]=(put*cond(s,x.d)*w).sum(axis=1)+tb[IDX]
        for s in('~low gamma','~VIX>25','~low gamma and VIX>25','~high gamma'):
            c=cond(s,x.d);sh=1-(held*c*w).sum(axis=1)  # all capital not backing a put is in shares
            res[('puts if, else shares',t,f'{n}d {dl:.2f}',s[1:])]=(put*c*w).sum(axis=1)+sh*ret[t][IDX]+tb[IDX]*(1-sh)-sh.diff().abs().fillna(0)*.0002
        print('entries',t,n,dl,len(x),'of',len(ENT[ENT<=OPTEND]));c=held.sum(axis=1).max()*w
        if c>1.001:print('collateral above 100%',t,n,dl,round(c,2))
    s=S.g.reindex(IDX)
    for cut in(.2,1/3,.5):
        for lowx in(0,.5):
            for inv in(0,1):
                on=(s>=cut) if not inv else (s<cut);e=pd.Series(np.where(on,1,lowx),IDX);pos=e
                # signal known before the open of day t; traded at the prior close would look ahead, so earn day t+1
                pos=e.shift().fillna(0);res[('share timing',t,f'cut {cut:.2f}',('hold if '+('low' if inv else 'high')+f' gamma, else {lowx:g}'))]=pos*ret[t][IDX]+(1-pos)*tb[IDX]-pos.diff().abs().fillna(0)*.0002
for f,l in((CT,'16'),):
    c=pd.read_csv(f,parse_dates=['d']).dropna(subset=['ror','g1'])
    for cut in(0,1/3,.5,2/3):
        r=pd.Series(0.,IDX);x=c[c.g1>=cut];nx=IDX[np.minimum(IDX.searchsorted(x.d)+1,len(IDX)-1)];r+=(x.groupby(nx).ror.sum()*.05).reindex(IDX).fillna(0);res[('condor','spy','1d 0.16',f'gamma pct >= {cut:.2f}')]=r+tb[IDX]
D=pd.DataFrame(res);D.columns=['|'.join(c) for c in D.columns]
def st(r):
    x=r-tb[r.index];e=(1+r).cumprod();y=len(r)/252
    return e.iloc[-1]**(1/y)-1,x.mean()/x.std()*252**.5,(e/e.cummax()-1).min()
W={'tr':('2012-05','2018-12'),'te':('2019-01','2025-12-12'),'26':('2026-01','2026-12')}
def tab(D):
    o={}
    for c in D:
        o[c]={}
        for k,(x,y) in W.items():
            if k=='26' and not('timing' in c or c in('SPY','QQQ')):continue
            q=st(D[c].loc[x:y]);o[c].update({k+'_cagr':q[0]*100,k+'_sh':q[1],k+'_dd':q[2]*100})
    return pd.DataFrame(o).T
D['SPY']=ret.spy[IDX];D['QQQ']=ret.qqq[IDX];T=tab(D).round(2);T.to_csv(OUT+'/all_variants.csv');D.round(7).to_csv(OUT+'/daily_returns.csv')
B=T.loc[['SPY','QQQ']];V=T.drop(['SPY','QQQ']).sort_values('tr_sh',ascending=False);V['fam']=[i.split('|')[0] for i in V.index]
pd.set_option('display.width',250,'display.max_colwidth',90)
print('variants',len(V));print(B.to_string());print('\nTOP 12 by train Sharpe');print(V.head(12).to_string())
print('\nbest with train CAGR > SPY');print(V[V.tr_cagr>B.tr_cagr.SPY].head(6).to_string());print('\nbest per family');print(V.groupby('fam').head(2).to_string())
print('\nshare of variants beating SPY test Sharpe',(V.te_sh>B.te_sh.SPY).mean().round(3),'both',((V.te_sh>B.te_sh.SPY)&(V.te_cagr>B.te_cagr.SPY)).sum(),'rank corr train/test',V.tr_sh.rank().corr(V.te_sh.rank()).round(2))
print('\nputs only: mean by rule');X=V[V.fam=='puts only'];print(X.groupby([i.split('|')[1]+' '+i.split('|')[3] for i in X.index])[['tr_cagr','tr_sh','te_cagr','te_sh','te_dd']].mean().round(2).to_string())
X=V[V.fam=='puts if, else shares'];print(X.groupby([i.split('|')[1]+' '+i.split('|')[3] for i in X.index])[['tr_cagr','tr_sh','te_cagr','te_sh','te_dd']].mean().round(2).to_string())
print(V[V.fam=='share timing'].to_string());print(V[V.fam=='condor'].to_string())
