from study import *
for W in(3,4):
    D=pd.read_pickle(f'data/D{W}_3.pkl');D=D.assign(ep=D.d.map(episodes(D.d.unique())))
    m=D[D.k=='MSFT'];ms=m[m.cap<=.5].drop_duplicates('ep');mo=m[~m.ep.isin(ms.ep)].drop_duplicates('ep')
    for n,g in(('shield',ms),('other',mo)):
        for p,s in(('all',g),('<2018',g[g.d<'2018']),('>=2018',g[g.d>='2018'])):
            s=s.dropna(subset=['f20']);print(W,n,p,len(s),'x20',round(s.x20.mean()*100,2),'f20',round(s.f20.mean()*100,2),'pct down>5%',round((s.f20<-.05).mean()*100),'worst',round(s.f20.min()*100,1))
