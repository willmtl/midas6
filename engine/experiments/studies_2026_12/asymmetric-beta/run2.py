from study import *
# forward realised beta, 20d after event, and downside
qv=rq.rolling(20).var(ddof=0);fb=((R.mul(rq,axis=0).rolling(20).mean()-R.rolling(20).mean().mul(rq.rolling(20).mean(),axis=0)).div(qv,axis=0)).shift(-20)
mn=(A[::-1].rolling(20,min_periods=20).min()[::-1].shift(-1)/A-1)
MEGA=['AAPL','MSFT','NVDA','AMZN','GOOGL','META','TSLA','AVGO','NFLX','COST','AMD','ADBE','CSCO','ORCL','CRM','QCOM','TXN','INTC']
def sp(F,m,c,col):
    s=(F[m].groupby('d')[col].mean()-F[c].groupby('d')[col].mean()).dropna();return f'{s.mean():+.4f} t={t(s):+.1f} n={len(s)}'
for W in(3,4):
    D=pd.read_pickle(f'data/D{W}_3.pkl')
    s=D.set_index(['d','k']).index
    D['fb']=fb.stack().reindex(s).values;D['mn']=mn.stack().reindex(s).values
    D['fbr']=D.fb/D.b;D['p5']=(D.f20<-.05).astype(float).where(D.f20.notna());D['p10']=(D.f20<-.1).astype(float).where(D.f20.notna())
    F=first(D);S=F.cap<=.5;N=F.cap.between(.5,1.5)
    print(f'\n=== W{W}')
    print('prior beta sh/norm',F[S].b.mean(),F[N].b.mean(),'next20 beta/prior: sh',F[S].groupby('d').fbr.mean().mean(),'norm',F[N].groupby('d').fbr.mean().mean(),sp(F,S,N,'fbr'))
    print('vol resid sh/norm',F[S].rs.mean(),F[N].rs.mean())
    for c in('f5','f20','mn','p5','p10'):print(c,'sh',round(F[S].groupby('d')[c].mean().mean(),4),'norm',round(F[N].groupby('d')[c].mean().mean(),4),sp(F,S,N,c))
    # leg two: QQQ falls again / rebounds over next 5d
    q5=q.shift(-5)/q-1;F['q5']=F.d.map(q5)
    for n,m in(('QQQ next5 <-2%',F.q5<-.02),('flat',F.q5.between(-.02,.02)),('>+2%',F.q5>.02)):print(n,F[m].d.nunique(),'raw f5',sp(F[m],S[m],N[m],'f5'),'| excess',sp(F[m],S[m],N[m],'x5'))
    # slices
    dom=F.mx/( (F.sr-F.b*F.qr).abs()+1e-9)
    print('one-day jump',spread(F,S&(F.mx>3*F.rs),N));print('spread out',spread(F,S&(F.mx<=2*F.rs),N))
    print('first half',spread(F[F.d<'2018'],S[F.d<'2018'],N[F.d<'2018']));print('second half',spread(F[F.d>='2018'],S[F.d>='2018'],N[F.d>='2018']))
    M=F[F.k.isin(MEGA)];print('mega signal vs mega normal',len(M[M.cap<=.5]),spread(M,M.cap<=.5,M.cap.between(.5,1.5)))
    print('all days, ep-clustered 20d x: ',end='')
    e=D.assign(ep=D.d.map(episodes(D.d.unique())));a=(e[e.cap<=.5].groupby(['ep','d']).x20.mean()-e[e.cap.between(.5,1.5)].groupby(['ep','d']).x20.mean()).groupby('ep').mean();print(f'{a.mean()*100:+.2f}% t={t(a):+.1f}')
    m=D[(D.k=='MSFT')];m=m.assign(ep=m.d.map(episodes(D.d.unique())))
    ms=m[m.cap<=.5].drop_duplicates('ep');mo=m[~m.ep.isin(ms.ep)].drop_duplicates('ep')
    print('MSFT shielded',len(ms),(ms[['x5','x10','x20','f20']].mean()*100).round(2).to_dict(),'win20',(ms.x20>0).mean(),'| other',len(mo),(mo[['x5','x10','x20','f20']].mean()*100).round(2).to_dict(),'win20',(mo.x20>0).mean())
    print(ms[['d','qr','sr','b','cap','x5','x20','f20']].tail(12).round(3).to_string())
D=pd.read_pickle('data/D3_3.pkl')
