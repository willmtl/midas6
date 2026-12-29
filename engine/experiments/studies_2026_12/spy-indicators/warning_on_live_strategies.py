"""Applies the SPY crash warning to the saved live-stack and wheel equity (midas6 main) and to weekly QQQ put trades. Needs exposure_rule_search.py beside it, plus the price files."""
import pathlib;exec((pathlib.Path(__file__).parent/"exposure_rule_search.py").read_text().split("if __name__")[0])
M="/home/user/willmtl/midas6-main/backend/";P="/data/studies/"
q=prep("SPY");qq=prep("QQQ");cash=q["cash"]
sig={"all3 (SPY)":q["cloud"]&q["ma"]&(q["v"]>=23),"all3 (QQQ lines)":qq["cloud"]&qq["ma"]&(qq["v"]>=23),"SPY<200d":q["ma"],"VIX>=23":q["v"]>=23}
sig={k:s.astype(float) for k,s in sig.items()}
def eq(f,c):
    e=pd.read_csv(M+f,index_col=0,parse_dates=True)[c].dropna();e.index=e.index.normalize();return e.pct_change().dropna()
S={"live stack":eq("_stack_equity.csv","A+3D take 4x, wait"),"QQQ wheel":eq("_wheel_equity.csv","wheel")}
def ex(x):c=cash.reindex(x.index).ffill();d=stat(x,c);return "%5.1f %5.2f %6.1f"%(100*d["cagr"],d["sharpe"],100*d["maxdd"])
for n,x in S.items():
    x=x[:"2026-12-18"];c=cash.reindex(x.index).ffill();print("\n##",n,x.index[0].date(),x.index[-1].date(),"| all | to 2023 | 2024+");sh=lambda z:" | ".join(ex(z[a:b]) for a,b in[(None,None),(None,"2023"),("2024",None)])
    print("%-34s"%"unchanged",sh(x))
    for k,s in sig.items():
        for lag in(1,2):
            w=s.shift(lag).reindex(x.index).fillna(0)
            if lag==1:
                on=x[w>0]-c[w>0];of=x[w==0]-c[w==0];print(k,"days on",int(w.sum()),"%.0f%%"%(100*w.mean()),"annual excess on/off %.0f / %.0f"%(on.mean()*25200,of.mean()*25200),"share of 20 worst days on",(w[x.nsmallest(20).index]>0).mean())
            for m in(.5,0):
                e=1-(1-m)*w;z=e*x+(1-e)*c-e.diff().abs().fillna(0)*.0005;print("  %-32s"%f"x{m} lag{lag}",sh(z))
T=pd.read_csv(P+"vix-strategy/real_qqq_weekly_trades.csv",parse_dates=["d","x"])
print("\n## QQQ 28d puts by warning, previous close")
for k,s in sig.items():
    w=s.shift(1).reindex(T.d).values
    for c in["put0.16","put0.30","put0.50"]:
        a,b=T[c][w>0].dropna(),T[c][w==0].dropna();print(k,c,"on n%d mean %.2f win %.2f worst %.1f | off n%d mean %.2f win %.2f worst %.1f"%(len(a),a.mean(),(a>0).mean(),a.min(),len(b),b.mean(),(b>0).mean(),b.min()))
for y in("2011","2018","2020","2022","2025"):
    w=sig["all3 (SPY)"].shift(1).reindex(T.d).values;z=T[(w>0)&(T.d.dt.year==int(y))]["put0.30"];print(y,len(z),round(z.mean(),2))
D=pd.read_csv(P+"gex-usefulness/iterate/daily_returns.csv",index_col=0,parse_dates=True)
print("\n## gex daily",D.columns.tolist()[:12],D.index[0],D.index[-1])
