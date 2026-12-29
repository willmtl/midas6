"""Which buybacks to trade, in the full rebuilt model. usage: size_full.py <midas6> in.pkl btc.csv"""
src=open('full.py').read(); exec(src[:src.index("if __name__=='__main__':")])
A0=pd.read_csv(MI+"/engine/reports/buyback_authsize_rows.csv",parse_dates=["filed"]); A0=A0[A0.mcap>=1e9].dropna(subset=["oc"]); A0=A0[~A0.ticker.isin(['MVBF','TECH','CCRN'])|(A0.sz>=.05)]
def day(q):
    a=D[np.minimum(D.searchsorted(q.filed)+1,len(D)-1)]; return al((q.oc+(I["spy"]/I["spyo"]-1).reindex(a).values-.001).groupby(a).mean())
for LATE in (0,1):
    print('\n### LATE',LATE); b0=show('live rule: >=5%, >=$1B',run())
    for l,q in (('no buyback trades',A0[:0]),('also under 5% (Nvidia-type), >=$1B',A0),('also under 5% only for >=$50B',A0[(A0.sz>=.05)|(A0.mcap>=5e10)]),('>=5%, drop >=$50B',A0[(A0.sz>=.05)&(A0.mcap<5e10)]),('>=5%, only $1-5B',A0[(A0.sz>=.05)&(A0.mcap<5e9)])):
        s=show(l,run(b=day(q) if len(q) else np.zeros(n)),'n 2020+ %d'%(q.filed>='2020-03').sum()); print('   delta',d(s,b0))
