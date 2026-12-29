"""Fixed rules on the first 280 bills, the newly matched votes, and both. Usage: check_rules.py events.csv prices.csv outdir"""
import sys,io,contextlib
from pathlib import Path
__file__=str(Path(__file__).with_name("strategy_search.py"))
exec(open(__file__).read().split('if __name__')[0])
f=lambda s:'%5.1f%%/%5.2f dd%4.0f'%(s['cagr'],s['sharpe'],s['dd'])
def boot(r,a,b):
    x=r[a:b]-cash[a:b];bl=rng.integers(0,len(x)-21,(1000,len(x)//21));bs=np.array([np.concatenate([x[i:i+21] for i in q]) for q in bl]);return np.percentile(bs.mean(1)/bs.std(1)*252**.5,[5,95]).round(2)
C={'A Senate passage, buy the losers 40d':('Senate passage',-1,40,'long only'),'B final agreement follow 20d hedged':('final agreement',1,20,'sector hedged'),'C any vote follow 20d hedged':('any floor vote',1,20,'sector hedged'),'D any vote follow 20d long/short':('any floor vote',1,20,'long and short'),
'E close votes(<=5) follow 20d hedged':('close',1,20,'sector hedged'),'F confirmations follow 20d hedged':('confirmation',1,20,'sector hedged'),'G amendments follow 20d hedged':('amendment vote',1,20,'sector hedged')}
print('SPY',f(stat(spy,s0,SPLIT)),f(stat(spy,SPLIT,T)))
for n,(k,d,h,l) in C.items():
    m=(KIND[k] if k!='close' else KIND['any floor vote']&E0.margin.abs().le(5)).values
    for lab,b in [('first 280',E0.batch.eq(1)),('new',E0.batch.eq(2)),('all',E0.batch>0)]:
        q=E0[m&b.values].sort_values('e')
        if len(q)<20: continue
        r,g,tr=run(q,d,h,l);r3=run(q,d,h,l,'SPY')[0] if l!='long and short' else r
        print(f'{n:40s}{lab:10s} trades {tr:4d} | 13-20',f(stat(r,s0,SPLIT)),'| 21-26',f(stat(r,SPLIT,T)),'| all',f(stat(r,s0,T)),'CI',boot(r,s0,T),'| inv',round(100*g[s0:].mean()),'| idleSPY all',f(stat(r3,s0,T)))
print('SPY all',f(stat(spy,s0,T)))
