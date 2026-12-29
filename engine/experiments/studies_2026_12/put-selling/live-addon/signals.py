"""SPY option signals -> signals.pkl. usage: signals.py CHAIN_GLOB UNDERLYING DIX OUT"""
import sys,duckdb,numpy as np,pandas as pd
g,u,dx,out=sys.argv[1:5]
p=duckdb.sql(f"select date::date d,close,dividend_amount dv from '{u}' order by 1").df();p['d']=pd.to_datetime(p.d);p=p.drop_duplicates('d').set_index('d');D=p.index
q=duckdb.sql(f"""select date::date d,expiration::date x,strike k,bid,ask,abs(delta) dl,implied_volatility iv from '{g}' where type='put' and date>='2015-06-01'
 and expiration::date-date::date between 1 and 11 and bid>0 and ask>=bid and abs(delta) between .04 and .3""").df()
q['i']=D.get_indexer(pd.to_datetime(q.d));q['n']=D.searchsorted(pd.to_datetime(q.x),side='right')-1-q.i;q['cal']=(pd.to_datetime(q.x)-pd.to_datetime(q.d)).dt.days;q=q[(q.i>=0)&(q.n>0)]
def best(z,t): z=z.assign(b=(z.dl-t).abs());z=z[z.b<.06];return z.sort_values(['i','a','b']).drop_duplicates('i').set_index('i')
s=q[q.n<=3].assign(a=lambda z:z.n);w=q[q.cal.between(4,11)].assign(a=lambda z:(z.cal-7).abs())
a,b,c=best(s,.16),best(w,.16),best(s,.10);F=pd.DataFrame(index=range(len(D)));F['iv1']=a.iv;F['iv7']=b.iv;F['k10']=c.k
rk=lambda x:x.rolling(252,min_periods=120).rank(pct=True);F.index=D
rv=np.log((p.close+p.dv)/p.close.shift()).rolling(20).std()*252**.5;r=rk((F.iv1/F.iv7).where(F.iv1.notna()))
z=pd.read_csv(dx,parse_dates=['date']).set_index('date');gx=rk(z.gex/z.price**2).reindex(D)
S=pd.DataFrame({'low gamma':gx<1/3,'high gamma':gx>2/3,'put rich':r>2/3,'put cheap':r<1/3,'breach':p.close<F.k10.shift(),'IV over realised':F.iv1>rv});S=S['2016-06':]
pd.DataFrame({'ratio':r,'gex':gx}).to_pickle(out.replace('signals','ranks'));S.to_pickle(out);print(S.groupby(S.index.year).mean().round(2).to_string(),'\nmissing iv1',F.iv1['2016-06':].isna().mean().round(3))
