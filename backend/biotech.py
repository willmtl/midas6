"""Biotech: do the crash-bounce playbook and top-2 momentum work on biotech names like DNA? 2016+, vs XBI.
Survivors only (yfinance lacks delisted names), so results lean optimistic."""
import numpy as np, pandas as pd, yfinance as yf
from exits import bracket, days
from swing_portfolio import sim
from swing_scanner import scan

BIO = ("DNA MRNA BNTX NVAX CRSP EDIT NTLA BEAM VRTX REGN AMGN GILD BIIB ALNY INCY EXEL SRPT IONS BMRN NBIX UTHR EXAS ILMN TWST PACB RXRX "
       "SANA VKTX MDGL CRNX INSM ARWR IOVA FATE CYTK HALO ACAD ARGX LEGN ABCL SDGR ALLO VIR OCGN SAVA AXSM KRYS RVMD BBIO PCVX").split()
px = yf.download(BIO + ["XBI"], start="2014-01-01", progress=False, auto_adjust=True, group_by="ticker")
x = px["XBI"].Close.dropna()
tp = (1 + x.pct_change().fillna(0) * (x > x.rolling(200).mean()).shift().fillna(False)).cumprod().loc["2016":]
xb = x.loc["2016":]

tr, rows = [], []
for t in BIO:
    b = px[t].dropna()
    if len(b) < 300:
        continue
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    for d, _, k, dd, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 2016 and i + 22 <= len(b) and "WATCH" not in k:
            n, r = days(o, h, l, i, 21, .2, -9), bracket(o, h, l, c, i, 21, .2, -9)
            rows.append((k, t, r))
            tr.append((b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, r, pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1])))
tr.sort(key=lambda q: q[0])
R = pd.DataFrame(rows, columns=["rule", "t", "r"])
print("crash-bounce trades 2016+ (+20 / 21d / no stop)")
print(R.groupby("rule").r.agg(n="size", mean=lambda s: f"{100 * s.mean():.1f}%", win=lambda s: f"{100 * (s > 0).mean():.0f}%", worst=lambda s: f"{100 * s.min():.0f}%").to_string())
print("DNA trades:", R[R.t == "DNA"].round(3).values.tolist())
for N in (7, 10):
    for lab, w in (("all rules", None), ("no RSI<25", {(q[3], q[0]): 0 for q in tr if q[2] == -2})):
        r = sim(tr, N, .002, xb, tp, True, w)
        print(f"portfolio N={N:<2} {lab:10} idle in XBI above its 200d  {r[1]:5.1f}% {r[2]:4.0f}%")


def stats(r):
    e = (1 + r).cumprod()
    return f"{100 * (e.iloc[-1] ** (252 / len(r)) - 1):5.1f}% {100 * (e / e.cummax().clip(lower=1) - 1).min():4.0f}% sh {r.mean() / r.std() * 252 ** .5:4.2f}"


P = pd.DataFrame({t: px[t].Close for t in BIO}).loc["2014":]
RX = P.pct_change(fill_method=None)
sw = x > x.rolling(200).mean()
reb = P.index.to_series().dt.month.diff().ne(0)
print("\nmomentum, monthly, 2016+: CAGR / DD / Sharpe")
live = P.notna()
S = {"XBI": None, "equal weight": live.div(live.sum(axis=1), axis=0)}
for K in (2, 5):
    for L in (126, 252):
        top = P.pct_change(L, fill_method=None).rank(1, ascending=False) <= K
        W = top.div(top.sum(axis=1), axis=0).where(reb).ffill()
        S[f"top {K} by {L}d"], S[f"top {K} by {L}d + XBI switch"] = W, W.mul(sw, axis=0)
for k, W in S.items():
    r = x.pct_change().loc["2016":] if W is None else ((W.fillna(0).shift() * RX).sum(axis=1) - W.fillna(0).diff().abs().sum(axis=1) * .002).loc["2016":]
    print(f"{k:28} {stats(r)}")
print("\nnow: XBI vs 200d", f"{x.iloc[-1] / x.rolling(200).mean().iloc[-1] - 1:+.1%};", "top 5 by 126d:", P.pct_change(126, fill_method=None).iloc[-1].nlargest(5).round(2).to_dict())
print("DNA:", f"close {P.DNA.iloc[-1]:.2f}, from 1-year high {P.DNA.iloc[-1] / P.DNA.iloc[-252:].max() - 1:+.0%}")
