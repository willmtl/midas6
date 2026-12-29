from bt import *
T=make(.007);A=band();M=mom();Q=r-.002/252
for d in ('1999-12-31','2000-03-31','2007-10-31','2021-11-19'):
    for n,s in (('split',[A,M]),('band',[A]),('mom',[M])):
        e=leg_run(s,T,d,pd.Timestamp(d)+pd.DateOffset(years=10),spike=False); f=leg_run(s,T,d,spike=False); a=f[f.index>pd.Timestamp(d)+pd.DateOffset(years=1)]; 
        ab=(f>=1); last=f[f<1].index[-1].date() if (f<1).any() else None
        print(d,n,'10y x',round(e.iloc[-1],2),'dd',round(stats(e)['DD'],1),'last below start',last)
    q=hold(Q,d,pd.Timestamp(d)+pd.DateOffset(years=10)); print('  QQQ x',round(q.iloc[-1],2),'dd',round(stats(q)['DD'],1),'last below',(lambda z:z[z<1].index[-1].date())(hold(Q,d)))
