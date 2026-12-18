"""QQQ / NDX: after N straight days > +1%, odds the next day is also > +1% (yfinance max history).
  deck-stack exec backend -- python -W ignore ../engine/experiments/qqq_up_streak.py"""
import yfinance as yf, pandas as pd
for t in ["QQQ","^NDX"]:
    c=yf.download(t,period="max",auto_adjust=True,progress=False)["Close"].squeeze().dropna()
    r=c.pct_change().dropna()
    up=(r>0.01).astype(int).values
    # streak length ending each day
    s=[];k=0
    for u in up: k=k+1 if u else 0; s.append(k)
    s=pd.Series(s,index=r.index)
    print(f"\n{t} {r.index[0].date()}..{r.index[-1].date()} days {len(r)}, base P(>1%) {up.mean():.1%}")
    for era,m in [("all",s.index>=s.index[0]),("2010+",s.index>="2010"),("2021+",s.index>="2021")]:
        ss=s[m]; nxt=ss.shift(-1).dropna(); ss=ss.loc[nxt.index]
        rr=r.shift(-1).loc[ss.index]
        print(f" {era}: n  P(next >1%)  P(next up)  mean next")
        for n in range(1,7):
            sel=ss==n if n<6 else ss>=n
            if sel.sum()==0: continue
            print(f"  {n}{'+' if n==6 else ' '} {sel.sum():5d}  {(nxt[sel]>0).mean():6.1%}  {(rr[sel]>0).mean():6.1%}  {rr[sel].mean():+.2%}")
