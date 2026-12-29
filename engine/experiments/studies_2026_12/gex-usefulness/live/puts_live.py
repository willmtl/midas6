"""Usage: python puts_live.py OPT_REPO DIX.csv PX_DIR (reuses calls.py)"""
import os
_s=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"calls.py")).read()
exec(_s[:_s.index("one=pd.Series(.5,ix)")])
one=pd.Series(.5,ix);two=pd.Series(.2,ix);V={'base':two}
for n,l in L.items():
    for side,m in(('low',l),('high',~l)):
        for w,z in((0,'no put'),(.1,'.10 put'),(.3,'.30 put')):V[f'{z} when {side}: {n}']=two.where(~m,w)
print('CAGR/Sharpe/maxDD: 2012-19 | 2020-25 | all, mid fills || same at bid')
for n,p in V.items():
    a,b=wheel(one,0,p)[0],wheel(one,1,p)[0];print(f"{n:42}{st(a[:'2019'])} | {st(a['2019-12-31':])} | {st(a)} || {st(b[:'2019'])} | {st(b['2019-12-31':])}")
