# does each logged pullback10 trade follow the live rule? re-derive signal, pullback, entry and exit from Yahoo prices
import sys;sys.path.insert(0,'m6/backend')
import pandas as pd,numpy as np
from swing_scanner import scan
T=pd.read_csv('m6/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out']);T=T[T.entry=='pullback10']
o=[];miss=[]
for z in T.itertuples():
    try: s=pd.read_pickle(f'st/{z.t}.pkl')
    except FileNotFoundError: miss.append((z.t,str(z.d_in.date()),round(z.r*100,1)));continue
    c=s.c;m=s.a/s.c
    if z.d_in not in s.index: miss.append((z.t,str(z.d_in.date()),round(z.r*100,1)));continue
    i=s.index.get_loc(z.d_in);b=s.iloc[:i+1]
    sg=[b.index.get_loc(pd.Timestamp(x[0])) for x in scan(z.t,b.c,14) if '4% day' in x[2]]
    ok=[k for k in sg if k<i-0 and next((j for j in range(k+1,k+11) if j<len(c) and c.iloc[j]<=.97*c.iloc[k]),None)==i-1]
    e=s.o.iloc[i];w=s.iloc[i:i+21];hit=np.flatnonzero(w.h.values>=1.2*e)
    j=hit[0] if len(hit) else len(w)-1;r=.2 if len(hit) else w.c.iloc[-1]/e-1
    o.append((z.t,z.d_in.date(),bool(sg),bool(ok),z.r*100,r*100,z.d_out.date(),w.index[j].date()))
o=pd.DataFrame(o,columns='t din sig exact r_log r_mine out_log out_mine'.split())
print('trades',len(T),'priced',len(o),'signal found',o.sig.sum(),'exact pullback day',o.exact.sum(),'return within 1pt',(abs(o.r_log-o.r_mine)<1).sum(),'same exit day',(o.out_log==o.out_mine).sum())
print('mismatches\n',o[(abs(o.r_log-o.r_mine)>=1)|~o.exact].round(1).to_string());print('no Yahoo price:',miss)
print('mean r log',o.r_log.mean(),'mine',o.r_mine.mean(),'unique tickers',T.t.nunique())
