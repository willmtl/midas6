import pandas as pd,numpy as np,duckdb
from core import wheel,CD,pos,cal,X,Q
from audit import stat,first,show,cols
R=pd.read_pickle('A_pullback10.pkl');K=pd.read_pickle('A_k0.pkl')
for w in 'fl':
    k,v=cols[w];D=R.dropna(subset=[v]);b=D[D.k==0].set_index('id');base=b[k]
    for th in(25,30,35):
        f=first(D,D.vxn>=th).set_index('id');u=base.copy();u[f.index]=((1+f.cur/100)/(1+b.cur[f.index]/100)*(1+f[v]/100)-1)*100
        print(w,'leave at VXN>=',th,'rule',round(u.mean(),1),'keep',round(base.mean(),1),'left',len(f))
# same-day signal: use VXN at the close acted on
def cl(D):
    D=D.copy();p=D.d.map(pos).values;i0=D.din.map(pos).values;x=X.values
    for n in(1,3,5,10): D[f'c{n}']=(x[p]/x[p-n]-1)*100
    D['ent']=(x[p]/x[i0-1]-1)*100;return D
for nm,D in(('pullback10',cl(R)),('next-open',cl(K))):
    show('same-close signal '+nm,[(f'{c}>={t} {w}',stat(first(D,D[c]>=t),w)) for c,t in(('c1',10),('c1',15),('c3',20),('c5',20),('ent',20),('ent',30)) for w in 'fl'])
# trades with no Yahoo prices: whole trade vs wheel from entry
T=pd.read_csv('m6/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out']);T=T[T.entry=='pullback10']
M=T[T.t.isin(['RAD','AGN','CHK','FB_old','FI','FISV_old'])]
kp=[];wh=[]
for z in M.itertuples():
    i,j=pos[z.d_in],pos[z.d_out];H=i+20;H=max(H,j);kp.append(((1+z.r)*wheel(j,H)-1)*100);wh.append((wheel(i,H)-1)*100)
print('\n10 missing trades: keep',np.mean(kp).round(1),'wheel',np.mean(wh).round(1),'n',len(M))
# hand check: raw quote rows against the puts used, and wheel arithmetic for windows that expire
for d in('2022-06-13','2023-10-20','2025-04-21','2018-10-15'):
    x,k,bid=CD[pd.Timestamp(d)];r=duckdb.sql(f"select strike,bid,ask,delta,expiration from 'opt/qqq/options_{d[:4]}.parquet' where date::date='{d}' and expiration::date='{x.date()}' and strike::double={k} and type ilike 'p%'").fetchall()
    e=pd.Timestamp(x);S0,S1=Q.c[d],Q.c.asof(e);i,j=pos[pd.Timestamp(d)],pos[e]
    print(d,'QQQ',round(S0,2),'sold',k,'bid',bid,'raw',r,'expiry QQQ',round(S1,2),'by hand %',round(((bid-.0065-max(k-S1,0))/k)*100,3),'code % (incl. interest)',round((wheel(i,j)-1)*100,3))
for id in('NKE 2022-03-14','SBUX 2022-05-17','GS 2025-04-11','C 2022-10-07'):
    t,d=id.split();s=pd.read_pickle(f'st/{t}.pkl');z=T[(T.t==t)&(T.d_in==d)].iloc[0];print(id,'open',round(s.o[d],2),'exit',z.d_out.date(),'high',round(s.h[z.d_out],2),'close',round(s.c[z.d_out],2),'log r%',round(z.r*100,1))
print('VXN last',X.tail(6).round(2).to_dict(),'5d',(X.iloc[-1]/X.iloc[-6]-1)*100)
