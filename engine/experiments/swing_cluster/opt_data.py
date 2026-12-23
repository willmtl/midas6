"""Precompute per-stock arrays on a common calendar for fast portfolio sims."""
import pandas as pd, numpy as np, yfinance as yf
px1 = pd.read_pickle("clus_px.pkl"); px2 = pd.read_pickle("cap_px.pkl")
L1 = set(px1.columns.get_level_values(0))
days = px1["SPY"].Close.dropna().index; days = days[days >= "2007-06-01"]
A = pd.read_pickle("clus3.pkl"); A = A[(A.rule=="crash") & (A.vr >= 1.3)][["tk","d","clus","u"]]
C = pd.read_pickle("clus_cap.pkl"); C = C[C.vr >= 1.3][["tk","d","clus","cap"]].rename(columns={"cap":"u"})
S = pd.concat([A, C]).reset_index(drop=True)
def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1/n).mean(); v = (-d.clip(upper=0)).ewm(alpha=1/n).mean(); return 100 - 100/(1+u/v)
F = {}
for tk in S.tk.unique():
    b = (px1[tk] if tk in L1 else px2[tk]).dropna().reindex(days)
    F[tk] = dict(o=b.Open.values, h=b.High.values, l=b.Low.values, c=b.Close.values, rsi=rsi(b.Close.ffill()).values)
irx = yf.download("^IRX", start="2007-01-01", progress=False)["Close"].squeeze().reindex(days).ffill().bfill()
tb = (irx / 100 / 252).values
spy = px1["SPY"].reindex(days); vix = px1["^VIX"].Close.reindex(days).ffill()
allsig = pd.read_pickle("clus2.pkl").d.values
nsig = np.array([((allsig <= d) & (allsig > d - np.timedelta64(7, "D"))).sum() for d in days.values])
pd.to_pickle(dict(days=days, S=S, F=F, tb=tb, spy_c=spy.Close.values, spy_h=spy.High.values, spy_o=spy.Open.values, vix=vix.values, nsig=nsig), "opt.pkl")
print(len(S), len(F), "tbill avg %/yr", round(np.mean(tb)*252*100, 2))
