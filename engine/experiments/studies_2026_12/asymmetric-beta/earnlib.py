import json
from study import *
def react():
    E=json.load(open('data/earn.json'));X=pd.DataFrame(False,index=idx,columns=eq)
    for k,v in E.items():
        ts=pd.to_datetime(v,utc=True).tz_convert('America/New_York').tz_localize(None)
        d=ts.normalize()+pd.to_timedelta((ts.hour>=16).astype(int),unit='D')
        p=idx.searchsorted(d);X.iloc[p[(p<len(idx))&(d>=idx[0])],X.columns.get_loc(k)]=True
    return X,sorted(set(E)&set(eq))
