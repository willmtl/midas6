import pandas as pd, numpy as np, yfinance as yf
U = "QQQ SCHD VTV XLU XLP ED KR KMB AVUV VNQ DBMF KMLM GLD".split()
px = yf.download(U, start="2020-03-02", auto_adjust=True, progress=False)["Close"][U]
r = px.pct_change()
def st(s):
    s = s.dropna(); y = len(s) / 252
    return pd.Series(dict(cagr=100*((s[-1]/s[0])**(1/y)-1), sharpe=s.pct_change().mean()/s.pct_change().std()*252**.5,
                          maxdd=100*(s/s.cummax()-1).min()))
T = pd.DataFrame({k: st(px[k]) for k in U}).T
T["y2022"] = 100*(px.loc["2022-12-30"]/px.loc["2021-12-31"]-1)
T["corr_qqq"] = r.corr()["QQQ"]
dn = r.QQQ < -0.02; T["on_qqq_-2%_days"] = 100*r[dn].mean()
T["qqq_bear_21-22"] = 100*(px.loc["2022-12-28"]/px.loc["2021-11-19"]-1)
pd.set_option("display.precision", 2); pd.set_option("display.width", 200); print(T.round(2))
