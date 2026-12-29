"""Buyback ideas in the rebuilt main model. usage: full.py <midas6> in.pkl btc.csv [flagsB.csv flagsA.csv]"""
import sys, contextlib, io
src=open('model.py').read(); exec(src[:src.index('if __name__')])
def bbday(keep):
    x=(B.oc+(I["spy"]/I["spyo"]-1).reindex(al_).values-.001)
    return al(x[keep].groupby(al_[keep]).mean())
def run(on=ALL,z=None,b=None):
    global bb
    old=bb; bb=old if b is None else b
    try: return model(on,on,z)[0]
    finally: bb=old
def d(a,b): return ' | '.join('%s %+.1f/%+.2f'%(l,a[i]-b[i],a[i+1]-b[i+1]) for l,i in(('all',0),('IS',3),('OOS',6),('ex-top10',9)))
KEY=P.t.replace({'FB_old':'META','GOOG':'GOOGL','FISV_old':'FI','FISV':'FI'})+'|'+P.d_in.astype(str)
if __name__=='__main__':
  assert np.allclose(bbday(np.ones(len(B),bool)),bb)
  for LATE in (0,1):
    print('\n### LATE',LATE); base=show('main',run())
    dup=KEY.duplicated().values
    k0=slots(ALL,20); print('duplicate rows',dup.sum(),P.t[dup].tolist(),'of which taken in shares leg',(k0&dup).sum())
    s=show('without duplicate rows',run(~dup)); print('   delta',d(s,base))
