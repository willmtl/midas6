import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    from w1 import *
rk={y+1:dv.loc[y].dropna().rank(ascending=False) for y in dv.index}; R=np.array([rk[y].get(t,np.nan) if y in rk else np.nan for t,y in zip(X.t,X.d.dt.year)]); mem=X.mem.values
b=wh.reindex(CAL).dropna(); i=np.array([POS[d] for d in b.index]); r=b.pct_change().fillna(0).values
for g,m in(("top100",mem&(R<=100)),("101-500",mem&(R>100)),("outside",~mem)):
    E=mk(pd.Series(r4.values&m,index=X.index),1)
    for sz,mx in((.06,5),(.03,10),(.015,20),(.006,50)):
        x,inv=side(E,.2,21,sz,mx); print(f"{g:8} {mx} slots of {100*sz:.1f}%  excess Sharpe {sh(x[(CAL>='2006-06')&(CAL<'2021')]):+.2f} {sh(x[CAL>='2021']):+.2f}  wheel+ {st(r+x[i])}")
