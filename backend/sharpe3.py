"""Sharpe 3 search: the live stack / bare wheel alone top out ~2.4 / ~1.8, so Sharpe 3 needs a second stream with low correlation.
Candidate: short-term mean reversion (3 down closes in, close > SMA5 out, MOC, 0.02%/side) on a diversified ETF basket, both QQQ regimes.
Slot sizing: each active name gets min(1/active, 1/K) of the sleeve. IS 2000-2012, OOS 2013+. Then blends with the wheel / stack (2020-03+),
blend weights picked on 2020-2022 only, judged on 2023+. Sharpe = mean/std * sqrt(252), rf 0."""
import os, numpy as np, pandas as pd, yfinance as yf

U = "SPY QQQ IWM DIA MDY XLK XLF XLE XLV XLY XLP XLI XLU XLB EFA EWJ EEM TLT IEF GLD".split()
d = yf.download(U, start="1999-01-01", progress=False, auto_adjust=True)
C = d["Close"][U]
R = C.pct_change()


def pos(e, x):
    p, out = 0, []
    for en, ex in zip(e, x):
        p = 0 if (p and ex) else 1 if en else p
        out.append(p)
    return np.array(out)


def sleeve(C, K=5, gate=None, cost=.0002):
    downs = (C < C.shift()).astype(int)
    run = downs.copy()
    for k in C:  # consecutive down closes
        s = downs[k]
        run[k] = s.groupby((s == 0).cumsum()).cumsum()
    en, ex = run >= 3, C > C.rolling(5).mean()
    if gate is not None:
        en &= gate
    P = pd.DataFrame({k: pos(en[k].values, ex[k].values) for k in C}, index=C.index).where(C.notna(), 0)
    n = P.sum(1)
    W = P.mul(np.minimum(1 / n.replace(0, np.nan), 1 / K), axis=0).fillna(0)
    ret = (W.shift() * R).sum(1) - W.diff().abs().sum(1) * cost
    return ret, W.sum(1)


def st(x):
    x = x.dropna()
    if len(x) < 60:
        return np.nan, np.nan, np.nan
    eq = (1 + x).cumprod()
    yrs = len(x) / 252
    return eq.iloc[-1] ** (1 / yrs) - 1, (eq / eq.cummax() - 1).min(), x.mean() / x.std() * 252 ** .5


def line(k, x):
    out = [k.ljust(34)]
    for a, b in (("2000", "2012"), ("2013", None), ("2020-03-03", None), ("2020-03-03", "2022"), ("2023", None)):
        c_, dd, sh = st(x[a:b])
        out.append(f"{a[:4]}-{(b or 'now')[:4]} {c_:6.1%} {dd:5.0%} S{sh:4.2f}")
    print(" | ".join(out))


up200 = C > C.rolling(200).mean()
S = {}
for K in (3, 5, 10):
    for g in ("all", "above200"):
        S[f"MR K{K} {g}"], ex = sleeve(C, K, None if g == "all" else up200)
        line(f"MR K{K} {g} (exp {ex['2013':].mean():.2f})", S[f"MR K{K} {g}"])

# crisis-payer candidates (the wheel is short vol / long beta): cross-asset time-series momentum and a 200d defensive switch
T = "SPY EFA EEM TLT IEF GLD DBC UUP".split()
D = yf.download(T, start="2000-01-01", progress=False, auto_adjust=True)["Close"][T]
DR = D.pct_change()
sig = np.sign(D.shift(21) / D.shift(252) - 1)
vol = DR.rolling(60).std() * 252 ** .5
W = (sig * .1 / vol / len(T) * 3).resample("ME").last().reindex(D.index, method="ffill").shift().fillna(0)  # ~10% vol book
S["TSMOM 8 ETF"] = (W * DR).sum(1) - W.diff().abs().sum(1) * .0005
spy = D["SPY"]
dfn = (spy < spy.rolling(200).mean()).shift(fill_value=False)
S["TLT+GLD when SPY<200d"] = DR[["TLT", "GLD"]].mean(1).where(dfn, 0)
for k in ("TSMOM 8 ETF", "TLT+GLD when SPY<200d"):
    line(k, S[k])

books = {"wheel": "_wheel_equity.csv"}
if os.path.exists("../engine/reports/stack_equity_eod.csv"):
    books["stack"] = "../engine/reports/stack_equity_eod.csv"
for b, f in books.items():
    w = pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0].pct_change().dropna()
    w = w[w.index.dayofweek < 5]
    print(f"\n== {b} + MR sleeve, 2020-03+ (weights picked on 2020-22, judged 2023+) ==")
    line(b, w)
    for k in ("MR K5 above200", "TSMOM 8 ETF", "TLT+GLD when SPY<200d"):
        m = S[k].reindex(w.index).fillna(0)
        print(f"  corr {b}/{k}: 2020-22 {w[:'2022'].corr(m[:'2022']):.2f}  2023+ {w['2023':].corr(m['2023':]):.2f}")
        best = max((st(((1 - a) * w + a * m)[:"2022"])[2], a) for a in np.arange(0, 1.01, .05))
        for a in sorted({.2, .3, .5, round(best[1], 2)}):
            line(f"  {1-a:.2f} {b} + {a:.2f} {k}" + (" *IS pick" if a == round(best[1], 2) else ""), (1 - a) * w + a * m)
