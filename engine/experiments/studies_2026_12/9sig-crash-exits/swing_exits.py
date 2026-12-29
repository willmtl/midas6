import sys; from judge import new,TT,np,pd
R=pd.read_csv(sys.argv[1]+'/engine/reports/swing_borrow_split_rows.csv',parse_dates=['d_in','d_out']); D=R[R.entry=='pullback10'].sort_values('d_in').reset_index(drop=True)
T=TT[id(new)]; rng=np.random.default_rng(0); p=new.p; f2=(p>p.rolling(200).mean()).astype(float)
for n,x in (('ema10',T['ema10']),('ema5',T['ema5']),('sma200',f2.values)):
    s=pd.Series(x,new.ix).shift(1).reindex(D.d_in,method='ffill').values
    # month-clustered bootstrap of OFF-ON
    M=D.d_in.dt.to_period('M'); G=[(D.r[M==m].values,s[M==m]) for m in M.unique()]; d=[]
    for _ in range(4000):
        z=[G[i] for i in rng.integers(0,len(G),len(G))]; r=np.concatenate([a for a,_ in z]); q=np.concatenate([b for _,b in z])
        if (q==0).any() and (q>0).any(): d.append(r[q==0].mean()-r[q>0].mean())
    # rule's 5-slot cap: first come, first served
    act=[];tk=[]
    for i,t in D.iterrows():
        act=[e for e in act if e>t.d_in]
        if len(act)<5: act.append(t.d_out); tk.append(i)
    k=D.index.isin(tk); print(n,'months',len(G),'OFF-ON',round(100*(D.r[s==0].mean()-D.r[s>0].mean()),1),'90%',np.percentile(d,[5,95]).round(3)*100,'| 5-slot taken: ON',(k&(s>0)).sum(),round(100*D.r[k&(s>0)].mean(),1),'OFF',(k&(s==0)).sum(),round(100*D.r[k&(s==0)].mean(),1),'| skipped by the cap: ON',(~k&(s>0)).sum(),'OFF',(~k&(s==0)).sum())
    print('  OFF by year',D[s==0].groupby(D.d_in.dt.year).r.agg(['count','mean']).round(3).T.to_dict())
