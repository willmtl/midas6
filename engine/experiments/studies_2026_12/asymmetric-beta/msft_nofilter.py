from study import *
a=[]
for W in(3,4):
    b,c,rs=beta(W);b=b.MSFT;s=A.MSFT/A.MSFT.shift(W)-1;Q=q/q.shift(W)-1
    d=pd.DataFrame({'window_days':W,'qqq_move':Q,'msft_move':s,'usual_beta':b,'capture':s/(b*Q)})
    for h in(5,20):
        d[f'msft_next{h}']=A.MSFT.shift(-h)/A.MSFT-1;d[f'excess_next{h}']=d[f'msft_next{h}']-b*(q.shift(-h)/q-1)
    e=d[(Q<=-.03)].dropna(subset=['usual_beta']);e['ep']=pd.Series(e.index.map(episodes(list(e.index))),e.index)
    ms=e[e.capture<=.5].drop_duplicates('ep');mo=e[~e.ep.isin(ms.ep)].drop_duplicates('ep')
    for n,g in(('held up',ms),('usual',mo)):
        x=g.dropna(subset=['excess_next20']);print(W,n,len(x),(x[['excess_next5','excess_next20','msft_next20']].mean()*100).round(2).to_dict(),'down>5%',(x.msft_next20<-.05).sum(),'t',round(t(x.excess_next20),1))
    x1=ms.excess_next20.dropna();x2=mo.excess_next20.dropna();print(W,'diff t',(x1.mean()-x2.mean())/np.sqrt(x1.var()/len(x1)+x2.var()/len(x2)))
    ms=ms.assign(group='held up');mo=mo.assign(group='usual');a+=[ms,mo]
    print('now beta',b.iloc[-1],c.MSFT.iloc[-1]);print(ms.tail(5).round(3).to_string())
o=pd.concat(a).drop(columns='ep').rename_axis('date').sort_values(['window_days','date']);o.round(4).to_csv('msft_events.csv')
