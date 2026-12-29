"""Exact live wheel (RESEARCH_LOG 2026-12-13 FINAL) from the engine's own code, on real 2011-2025 quotes.
ENGINE_DATA=... PYTHONPATH=engine_main python run_exact.py PERIOD"""
import sys, json, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.experiments.wheel import wheel, rules, stats, earnings_block
P={'check':('2020-03-02','2025-12-15'),'early':('2011-04-01','2019-12-31'),'full':('2011-04-01','2025-12-15')}
nm=sys.argv[1]; bt=Backtest(start=P[nm][0],end=P[nm][1],universe=('QQQ',)); R=rules(bt,'QQQ'); sig=R['down+intra']; blk=earnings_block(bt.sessions)
px=pd.read_parquet('/home/user/data/opt/qqq/underlying_prices.parquet'); px.index=pd.to_datetime(px.date); tr=px.adjusted_close.astype(float).sort_index().reindex(bt.sessions)
def st(e):
    r=e.pct_change().dropna(); return ((e.iloc[-1]/e.iloc[0])**(252/len(r))-1)*100, r.mean()/r.std()*252**.5, (e/e.cummax()-1).min()*100
def show(n,e,log=None,y=False):
    c=lambda k:sum(1 for l in log if l[1]==k) if log else ''
    print(f'{n:44s} {st(e)[0]:6.2f} {st(e)[1]:5.2f} {st(e)[2]:7.2f}  assigned {c("assigned")} rolled {c("rolled")} puts {c("sold P")} calls {c("sold C")}',flush=True)
    if y: v=e.groupby(e.index.year).last(); print('      by year',(v/v.shift().fillna(e.iloc[0])-1).mul(100).round(1).to_dict(),flush=True)
F=dict(pd_=.20,dte=7,exp_same=True,cd=.5); skip=~blk; never=pd.Series(False,sig.index); T=pd.Series(True,sig.index)
print('==',nm,P[nm],'sessions',len(bt.sessions),'signal days',round(sig.reindex(bt.sessions).mean()*100,1),'% blocked',round(blk.mean()*100,1),'%'); show('QQQ total return',tr,y=True)
def go(n,calls,roll=True,y=False,**k): e,l=wheel(bt,'QQQ',calls,roll,**{**F,**k}); show(n,e,l,y); return e,l
live,L=go('LIVE $1M (down+intra +roll, earnings skip)',sig,puts=skip,y=True)
go('LIVE without earnings skip',sig,y=True); go('LIVE from $200,000',sig,puts=skip,cap=200000)
go('LIVE, shorts marked at quoted ask',sig,puts=skip,marks=True); go('LIVE, mid fills',sig,puts=skip,fill=.5)
go('never sell calls',never,puts=skip); go('calls only at/above cost',sig,puts=skip,cfloor=T); go('sell shares after assignment',never,puts=skip,exit=T); go('no roll',sig,roll=False,puts=skip)
if nm=='early':
    for a in ('2011-10-03','2012-04-02','2013-01-02','2014-01-02','2015-01-02','2016-01-04'):
        b2=Backtest.__new__(Backtest); b2.__dict__=dict(bt.__dict__,sessions=[d for d in bt.sessions if d>=pd.Timestamp(a)]); e,l=wheel(b2,'QQQ',sig,True,puts=skip,**F); show(f'LIVE started {a}',e,l); show('   QQQ',tr[a:])
if nm=='check':
    for a,b in (('2020','2022'),('2023',None)): print('CAGR',a,b,round(st(live[a:b])[0],1))
x,y=live.pct_change().dropna(),tr.pct_change().dropna(); rf=bt.rate.reindex(x.index)/252; X,Y=x-rf,y-rf; be=X.cov(Y)/Y.var(); al=X-be*Y; print('beta',round(be,2),'alpha %/yr',round(al.mean()*25200,1),'t',round(al.mean()/al.std()*len(al)**.5,2))
d=(x-y).values; n=len(d); g=np.random.default_rng(0); z=[d[((g.integers(0,n,n//63+1)[:,None]+np.arange(63)).ravel()[:n])%n].mean()*25200 for _ in range(3000)]; print('LIVE minus QQQ %/yr',round(d.mean()*25200,1),'90%',np.percentile(z,[5,95]).round(1))
print('first trades',[tuple(str(v)[:10] for v in l) for l in L[:6]])
