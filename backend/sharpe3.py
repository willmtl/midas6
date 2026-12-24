"""Sharpe 3 search: the live stack / bare wheel alone top out ~2.4 / ~1.8, so Sharpe 3 needs a second stream with low correlation.
Candidate: short-term mean reversion (3 down closes in, close > SMA5 out, MOC, 0.02%/side) on a diversified ETF basket, both QQQ regimes.
Slot sizing: each active name gets min(1/active, 1/K) of the sleeve. IS 2000-2012, OOS 2013+. Then blends with the wheel / stack (2020-03+),
blend weights picked on 2020-2022 only, judged on 2023+. Sharpe = mean/std * sqrt(252), rf 0."""
import itertools, os, numpy as np, pandas as pd, yfinance as yf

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
    return eq.iloc[-1] ** (1 / yrs) - 1, (eq / eq.cummax().clip(lower=1) - 1).min(), x.mean() / x.std() * 252 ** .5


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
if os.path.exists("_stack_equity.csv"):  # live stack 15:50 equity, copied from rotation-ckl-366d
    books["stack"] = "_stack_equity.csv"
for b, f in books.items():
    w = pd.read_csv(f, index_col=0, parse_dates=True).filter(regex="take 4x, wait" if b == "stack" else ".").iloc[:, 0].pct_change().dropna()
    w = w[w.index.dayofweek < 5]
    print(f"\n== {b} + MR sleeve, 2020-03+ (weights picked on 2020-22, judged 2023+) ==")
    line(b, w)
    for k in ("MR K5 above200", "TSMOM 8 ETF", "TLT+GLD when SPY<200d"):
        m = S[k].reindex(w.index).fillna(0)
        print(f"  corr {b}/{k}: 2020-22 {w[:'2022'].corr(m[:'2022']):.2f}  2023+ {w['2023':].corr(m['2023':]):.2f}")
        best = max((st(((1 - a) * w + a * m)[:"2022"])[2], a) for a in np.arange(0, 1.01, .05))
        for a in sorted({.2, .3, .5, round(best[1], 2)}):
            line(f"  {1-a:.2f} {b} + {a:.2f} {k}" + (" *IS pick" if a == round(best[1], 2) else ""), (1 - a) * w + a * m)

# all low-corr sleeves together on the stack: MR K5 above200 + BTC 20d trend (crypto_momentum.py's most robust sleeve) + TSMOM; weights grid-picked on 2020-22
btc = yf.download("BTC-USD", start="2017-01-01", progress=False, auto_adjust=True)["Close"].squeeze()
w = pd.read_csv("_stack_equity.csv", index_col=0, parse_dates=True).filter(regex="take 4x, wait").iloc[:, 0].pct_change().dropna()
td = lambda r: (1 + r.fillna(0)).cumprod().reindex(w.index, method="ffill").pct_change().fillna(0)   # calendar-day crypto -> stack days, weekends compounded in
S["BTC 20d trend"] = td(btc.pct_change().where((btc > btc.shift(20)).shift(fill_value=False), 0))
X = pd.DataFrame({k: S[k].reindex(w.index).fillna(0) for k in ("MR K5 above200", "BTC 20d trend", "TSMOM 8 ETF")})
print("\n== stack + sleeves overlay (stack weight 1, sleeves added on margin) ==")
line("BTC 20d trend", S["BTC 20d trend"])
print("corr with stack 2020-22 / 2023+:", X[:"2022"].corrwith(w[:"2022"]).round(2).to_dict(), X["2023":].corrwith(w["2023":]).round(2).to_dict())
G = np.arange(0, .61, .1)
best = max((st((w + X @ np.array(a))[:"2022"])[2], a) for a in itertools.product(G, (0, .05, .1, .15, .2), G))
line(f"IS pick MR {best[1][0]:.1f} BTC {best[1][1]:.2f} TS {best[1][2]:.1f}", w + X @ np.array(best[1]))
for a in ((.4, .1, 0), (.3, .1, .2), (.5, .1, .3)):
    line(f"MR {a[0]} BTC {a[1]} TS {a[2]}", w + X @ np.array(a))

# tails (no-average rule): Sharpe by year, and with the 10 best days removed, stack vs the IS pick
pk = w + X @ np.array(best[1])
for k, x in (("stack", w), ("IS pick", pk)):
    yr = x.groupby(x.index.year).apply(lambda y: y.mean() / y.std() * 252 ** .5).round(2).to_dict()
    cut = x.drop(x.nlargest(10).index)
    print(k, "Sharpe by year", yr, "| without 10 best days", round(cut.mean() / cut.std() * 252 ** .5, 2))

# round 2 (untested in the log): (a) MR sleeves beta-hedged with SPY, (b) sector/country ETF residual reversion vs SPY (market-neutral),
# (c) vol-timing the stack itself (shortcut: scales daily stack returns; real option positions resize only at roll, so this is an upper bound)
spyr = R["SPY"]
for K in (3, 5):
    for g in ("all", "above200"):
        ret, ex = sleeve(C, K, None if g == "all" else up200)
        S[f"MR K{K} {g} hedged"] = ret - ex.shift() * spyr - ex.diff().abs() * .0002
        line(f"MR K{K} {g} hedged", S[f"MR K{K} {g} hedged"])
E = [k for k in U if k not in ("SPY", "TLT", "IEF", "GLD")]
beta = R[E].rolling(120).cov(spyr).div(spyr.rolling(120).var(), axis=0)
res = R[E] - beta.shift().mul(spyr, axis=0)  # residual return vs SPY
for L, zin in ((5, 1.5), (5, 2), (10, 1.5), (3, 1.5)):
    z = res.rolling(L).sum() / (res.rolling(60).std() * L ** .5)
    Pn = pd.DataFrame({k: pos((z[k] < -zin).values, (z[k] > 0).values) for k in E}, index=C.index)
    Ps = pd.DataFrame({k: pos((z[k] > zin).values, (z[k] < 0).values) for k in E}, index=C.index)
    W = (Pn - Ps).div(5)  # 0.2 per name, net hedged with SPY beta
    S[f"resid rev L{L} z{zin}"] = (W.shift() * res).sum(1) - (W.diff().abs().sum(1) * 2) * .0002
    line(f"resid rev L{L} z{zin} (gross {W.abs().sum(1)['2013':].mean():.2f})", S[f"resid rev L{L} z{zin}"])
print("\n== round 2 vs stack (corr 2020-22/2023+; IS-picked overlay weight) ==")
for k in [k for k in S if "hedged" in k or "resid" in k]:
    m = S[k].reindex(w.index).fillna(0)
    a = max((st((w + b * m)[:"2022"])[2], b) for b in np.arange(0, 2.01, .1))[1]
    line(f"stack + {a:.1f} {k} c{w[:'2022'].corr(m[:'2022']):.2f}/{w['2023':].corr(m['2023':]):.2f}", w + a * m)
for win in (10, 20, 60):
    for tv in (.15, .25):
        sc = (tv / (w.rolling(win).std() * 252 ** .5)).shift().clip(upper=2).fillna(1)
        line(f"stack vol-timed {win}d tgt {tv:.0%} (avg {sc.mean():.2f})", w * sc)

# measurement: daily option marks at mid carry noise that reverts; Sharpe on weekly / monthly returns, and lag-1 autocorrelation
for k, x in (("stack", w), ("overlay IS pick", pk)):
    eq = (1 + x).cumprod()
    out = [k, f"ac1 daily {x.autocorr():.2f}"]
    for f, n in (("W-FRI", 52), ("ME", 12), ("QE", 4)):
        r_ = eq.resample(f).last().pct_change().dropna()
        out.append(f"{f} S{r_.mean() / r_.std() * n ** .5:.2f} (IS {r_[:'2022'].mean() / r_[:'2022'].std() * n ** .5:.2f} OOS {r_['2023':].mean() / r_['2023':].std() * n ** .5:.2f}, neg {(r_ < 0).mean():.0%})")
    print(" | ".join(out))

# round 3: plain wheels on GLD / TLT / XLE / IWM (engine/experiments/wheel_diversify.py -> _wheel_div.csv) next to the stack
V = pd.read_csv("_wheel_div.csv", index_col=0, parse_dates=True).pct_change().reindex(w.index).fillna(0)
print("\n== round 3: non-QQQ wheels vs stack ==")
for k in V:
    line(f"{k} c{w[:'2022'].corr(V[k][:'2022']):.2f}/{w['2023':].corr(V[k]['2023':]):.2f}", V[k])
Vd = V[[k for k in V if k.endswith(" down")]]
print("corr among the down wheels 2020+:", Vd.corr().round(2).values.tolist())
G = (0, .25, .5, .75, 1)
b3 = max((st((w + Vd @ np.array(a))[:"2022"])[2], a) for a in itertools.product(G, repeat=4))[1]
line(f"stack + {b3} GLD/TLT/XLE/IWM", w + Vd @ np.array(b3))
for a in ((.25,) * 4, (.5,) * 4):
    line(f"stack + {a[0]} each", w + Vd @ np.array(a))
line("stack + MR .6 + BTC .15 + wheels IS pick", pk + Vd @ np.array(b3))

# round 4: equal-weight basket of plain 'down' wheels on non-tech large caps (sector choice, not performance) + XLE/GLD, next to the stack
N = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in ("_wheel_div2.csv", "_wheel_div3.csv")], axis=1).pct_change().reindex(w.index).fillna(0)
print("\n== round 4: non-tech wheel basket ==")
for k in N:
    c_, dd, sh = st(N[k]); print(f"  {k:14} S{sh:5.2f} cagr {c_:6.1%} dd {dd:5.0%} corr stack {w.corr(N[k]):.2f}")
ac = N.corr().values
print("avg pairwise corr", round((ac.sum() - len(ac)) / (len(ac) ** 2 - len(ac)), 2))
for nm, cols in (("all", list(N)), ("ex LLY", [k for k in N if not k.startswith("LLY")])):
    bk = N[cols].mean(1)
    line(f"basket {nm} ({len(cols)}) c{w[:'2022'].corr(bk[:'2022']):.2f}/{w['2023':].corr(bk['2023':]):.2f}", bk)
    a = max((st((w + b * bk)[:"2022"])[2], b) for b in np.arange(0, 2.01, .1))[1]
    line(f"stack + {a:.1f} basket {nm}", w + a * bk)
    X4 = pd.concat([X[["MR K5 above200", "BTC 20d trend"]], V["XLE down"], bk.rename("basket")], axis=1)
    b4 = max((st((w + X4 @ np.array(q))[:"2022"])[2], q) for q in itertools.product((0, .2, .4, .6), (0, .05, .1, .15), (0, .25, .5), np.arange(0, 1.51, .25)))[1]
    p4 = w + X4 @ np.array(b4)
    line(f"stack + MR/BTC/XLE/basket {b4}", p4)
    eq = (1 + p4).cumprod(); mo = eq.resample("ME").last().pct_change().dropna()
    yr = p4.groupby(p4.index.year).apply(lambda y: y.mean() / y.std() * 252 ** .5).round(2).to_dict()
    cut = p4.drop(p4.nlargest(10).index)
    print(f"    monthly S{mo.mean() / mo.std() * 12 ** .5:.2f} (OOS {mo['2023':].mean() / mo['2023':].std() * 12 ** .5:.2f}) | by year {yr} | ex 10 best days {cut.mean() / cut.std() * 252 ** .5:.2f} | gross extra {sum(b4):.2f}")

# round 5: hedge the book's equity beta with short QQQ / SPY (rolling 60/120d beta, lagged; hedge ratio h x beta; 1 bp a side on hedge changes)
for nm, base in (("stack", w), ("round-4 pick", p4)):
    for hk in ("QQQ", "SPY"):
        hr = R[hk].reindex(base.index).fillna(0)
        print(f"  {nm} corr {hk}: 2020-22 {base[:'2022'].corr(hr[:'2022']):.2f} 2023+ {base['2023':].corr(hr['2023':]):.2f}")
        for win in (60, 120):
            b = (base.rolling(win).cov(hr) / hr.rolling(win).var()).shift().fillna(0)
            hs = max((st((base - h * b * hr - (h * b).diff().abs().fillna(0) * .0001)[:"2022"])[2], h) for h in np.arange(0, 1.51, .25))[1]
            line(f"  {nm} - {hs:.2f} x beta{win} {hk} (IS pick)", base - hs * b * hr - (hs * b).diff().abs().fillna(0) * .0001)
            line(f"  {nm} - 1.00 x beta{win} {hk}", base - b * hr - b.diff().abs().fillna(0) * .0001)

# round 6: wider baskets: non-tech 33 (round 4 + AXP BAC GE PM TMO WFC XLF XLI XLP XLV), tech 16, all 49 (+XLE)
N2 = pd.concat([N] + [pd.read_csv(f, index_col=0, parse_dates=True).pct_change().reindex(w.index).fillna(0) for f in ("_wheel_div4.csv", "_wheel_div5.csv")], axis=1)
tech = "AAPL MSFT GOOGL AMZN META NVDA AVGO ORCL ADBE CRM TXN QCOM AMAT NFLX TSLA AMD".split()
print("\n== round 6: wider wheel baskets ==")
for k in N2.columns[len(N.columns):]:
    c_, dd, sh = st(N2[k]); print(f"  {k:14} S{sh:5.2f} cagr {c_:6.1%} dd {dd:5.0%} corr stack {w.corr(N2[k]):.2f}")
BK = {"non-tech 33": N2[[k for k in N2 if k.split()[0] not in tech]].mean(1), "tech 16": N2[[k + " down" for k in tech]].mean(1)}
BK["all 50"] = pd.concat([N2, V["XLE down"]], axis=1).mean(1)
for nm, bk in BK.items():
    line(f"basket {nm} c{w[:'2022'].corr(bk[:'2022']):.2f}/{w['2023':].corr(bk['2023':]):.2f}", bk)
    a = max((st((w + b * bk)[:"2022"])[2], b) for b in np.arange(0, 3.01, .1))[1]
    line(f"stack + {a:.1f} basket {nm}", w + a * bk)
X6 = pd.concat([X[["MR K5 above200", "BTC 20d trend"]], V["XLE down"], BK["non-tech 33"].rename("nt33")], axis=1)
b6 = max((st((w + X6 @ np.array(q))[:"2022"])[2], q) for q in itertools.product((0, .2, .4, .6), (0, .05, .1, .15), (0, .25, .5), np.arange(0, 2.01, .25)))[1]
p6 = w + X6 @ np.array(b6)
line(f"stack + MR/BTC/XLE/nt33 {b6}", p6)
eq = (1 + p6).cumprod(); mo = eq.resample("ME").last().pct_change().dropna()
yr = p6.groupby(p6.index.year).apply(lambda y: y.mean() / y.std() * 252 ** .5).round(2).to_dict()
cut = p6.drop(p6.nlargest(10).index)
print(f"    monthly S{mo.mean() / mo.std() * 12 ** .5:.2f} (IS {mo[:'2022'].mean() / mo[:'2022'].std() * 12 ** .5:.2f} OOS {mo['2023':].mean() / mo['2023':].std() * 12 ** .5:.2f}) | by year {yr} | ex 10 best days {cut.mean() / cut.std() * 252 ** .5:.2f} | gross extra {sum(b6):.2f}")
# inverse-vol (IS vol) equal-risk sleeves, no return fitting: each sleeve scaled to the stack's IS vol x k
iv = {c: w[:"2022"].std() / X6[c][:"2022"].std() for c in X6}
for k in (.25, .5):
    pr = w + sum(X6[c] * iv[c] * k for c in X6)
    line(f"stack + equal-risk sleeves k{k}", pr)

# round 7: upper bound. Long-only max-Sharpe mix of every stream (stack + all sleeves + 50 wheels), fitted IS (2020-22) and on the full sample (hindsight)
A = pd.concat([w.rename("stack"), X6[["MR K5 above200", "BTC 20d trend"]], S["TSMOM 8 ETF"].reindex(w.index).fillna(0).rename("TSMOM"),
               S["TLT+GLD when SPY<200d"].reindex(w.index).fillna(0).rename("TLTGLD"), V, N2], axis=1).loc[:, lambda d: ~d.columns.duplicated()].fillna(0).loc[:, lambda d: d.std() > 0]


def tangency(Z):
    # shortcut: no scipy in the image; drop negative weights from inv(cov)@mu until all >= 0 (active-set heuristic, not an exact QP)
    keep = list(Z.columns)
    while True:
        x = np.linalg.pinv(Z[keep].cov().values) @ Z[keep].mean().values
        if (x >= 0).all():
            return pd.Series(x / x.sum(), keep).reindex(Z.columns).fillna(0)
        keep = [k for k, v in zip(keep, x) if v > 0]


print(f"\n== round 7: long-only tangency over {A.shape[1]} streams ==")
for nm, fit in (("IS-fit", A[:"2022"]), ("full-sample (hindsight)", A)):
    x = tangency(fit)
    port = A @ x
    line(f"tangency {nm}", port)
    eq = (1 + port).cumprod(); mo = eq.resample("ME").last().pct_change().dropna()
    print(f"    monthly S{mo.mean() / mo.std() * 12 ** .5:.2f} OOS {mo['2023':].mean() / mo['2023':].std() * 12 ** .5:.2f} | top weights {x[x > .02].sort_values(ascending=False).round(2).to_dict()}")

# round 8: honest version of round 7. Walk-forward: refit each year on all prior data (expanding), apply to the next year; weight cap c limits concentration
print("\n== round 8: walk-forward tangency (refit yearly, expanding window) ==")
for c in (1, .3, .2, .1):
    parts = []
    for y in range(2021, 2027):
        x = tangency(A[:str(y - 1)]).clip(upper=c); x /= x.sum()
        parts.append(A.loc[str(y)] @ x)
    port = pd.concat(parts)
    yr = port.groupby(port.index.year).apply(lambda r: r.mean() / r.std() * 252 ** .5).round(2).to_dict()
    eq = (1 + port).cumprod(); mo = eq.resample("ME").last().pct_change().dropna()
    print(f"cap {c}: 2021+ S{port.mean() / port.std() * 252 ** .5:.2f} 2023+ S{port['2023':].mean() / port['2023':].std() * 252 ** .5:.2f} monthly 2023+ {mo['2023':].mean() / mo['2023':].std() * 12 ** .5:.2f} DD {(eq / eq.cummax().clip(lower=1) - 1).min():.0%} | {yr}")
s21 = w["2021":]; print(f"stack alone 2021+ S{s21.mean() / s21.std() * 252 ** .5:.2f}")

# round 9: long-vol tail hedge. A hedge h raises Sharpe only if its Sharpe > corr * stack Sharpe
print("\n== round 9: long-vol hedge (VIXY, TAIL) ==")
for t in ("VIXY", "TAIL"):
    h = yf.download(t, start="2020-03-01", progress=False, auto_adjust=True)["Close"].squeeze().pct_change().reindex(w.index).fillna(0)
    m = h.index >= h.ne(0).idxmax()
    print(f"{t}: S{st(h[m])[2]:.2f} corr {w[m].corr(h[m]):.2f} (IS {w[m][:'2022'].corr(h[m][:'2022']):.2f} / OOS {w['2023':].corr(h['2023':]):.2f}) needs S > {w[m].corr(h[m]) * st(w[m])[2]:.2f}")
    for k in (.05, .1, .2):
        line(f"  stack + {k} {t}", w + k * h)

# round 10: other asset classes / strategy ETFs on top of the round-4 pick p4; weight k picked on IS only
print("\n== round 10: alt-strategy ETFs on top of round-4 pick ==")
ALT = "DBMF KMLM CTA BTAL MNA SVXY DBV FXY UUP DBC USO UNG CPER SLV GDX TIP SHY BIL EMB HYG BKLN PFIX CAOS QAI ARB".split()
P = yf.download(ALT, start="2020-03-01", progress=False, auto_adjust=True)["Close"]
H = P.pct_change().reindex(w.index).fillna(0)
rows = []
for t in ALT:
    h = H[t]
    if h.ne(0).sum() < 500: continue
    k = max((st((p4 + a * h)[:"2022"])[2], a) for a in np.arange(0, 1.01, .1))[1]
    o = p4 + k * h
    rows.append((t, round(st(h[h.ne(0).idxmax():])[2], 2), round(p4.corr(h), 2), round(k, 1), round(st(o)[2], 2), round(st(o[:"2022"])[2], 2), round(st(o["2023":])[2], 2)))
R10 = pd.DataFrame(rows, columns="etf S corr_p4 k_IS all IS OOS".split()).sort_values("OOS", ascending=False)
print(R10.to_string(index=False)); line("round-4 pick p4", p4)
good = R10[(R10.k_IS > 0)].etf.tolist()
iv10 = H[good].div(H[good][:"2022"].std()).mean(1) * p4[:"2022"].std()
for k in (.1, .25, .5):
    line(f"p4 + {k} eq-risk basket of IS-picked {good}", p4 + k * iv10)

# round 10b: BIL = cash (Sharpe artefact, excluded); CAOS starts 2023-03 so its IS "k=1" is a tie artefact -> fixed weights only
print("\n== round 10b: joint IS pick UUP/BTAL/KMLM/PFIX on p4, CAOS fixed ==")
Z = H[["UUP", "BTAL", "KMLM", "PFIX"]]
b10 = max((st((p4 + Z @ np.array(q))[:"2022"])[2], q) for q in itertools.product(np.arange(0, 1.01, .2), (0, .1, .2, .3), (0, .2, .4), (0, .1, .2)))[1]
print("IS pick", b10)
p10 = p4 + Z @ np.array(b10)
for c in (0, .25, .5, 1):
    o = p10 + c * H["CAOS"]
    line(f"p4 + {b10} + {c} CAOS", o)
    yr = o.groupby(o.index.year).apply(lambda r: r.mean() / r.std() * 252 ** .5).round(2).to_dict()
    eq = (1 + o).cumprod(); mo = eq.resample("ME").last().pct_change().dropna()
    print(f"    monthly {mo.mean() / mo.std() * 12 ** .5:.2f} OOS {mo['2023':].mean() / mo['2023':].std() * 12 ** .5:.2f} | no top10 days {st(o.drop(o.nlargest(10).index))[2]:.2f} | {yr}")

# round 10c: financing. ETF overlays are bought on margin; their returns include T-bill yield, so charge weight x BIL (cash) on every ETF overlay
print("\n== round 10c: net of financing (weight x BIL) ==")
fin = H["BIL"]
for c in (0, .5, 1):
    q = np.array(b10)
    o = p10 + c * H["CAOS"] - (q.sum() + c) * fin
    line(f"p4 + {b10} + {c} CAOS, net", o)
    eq = (1 + o).cumprod(); mo = eq.resample("ME").last().pct_change().dropna()
    print(f"    monthly {mo.mean() / mo.std() * 12 ** .5:.2f} OOS {mo['2023':].mean() / mo['2023':].std() * 12 ** .5:.2f}")
line("p4 net of its own sleeves' financing ignored (reference)", p4)

# round 11: SPY option sleeves from the cached EOD chain (copied to _chain_SPY; EOD quotes, no 15:50 SPY cache).
# Weekly: first session of the week, ATM strike, front = nearest expiry 4-10 DTE, back = expiry 25-40 DTE nearest 30, same strike.
# Sell at bid / buy at ask; front settles at intrinsic on expiry, the calendar's back leg is sold at bid that day. P&L / spot, booked on expiry.
import glob
O = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob("engine/.cache/backend/chain_SPY/*.parquet")))
O = O[(O.expiration - O.date).dt.days.between(0, 45)]
k_ = ["date", "expiration", "strike"]
Q = O[O.right == "C"].set_index(k_)[["bid", "ask"]].join(O[O.right == "P"].set_index(k_)[["bid", "ask"]], lsuffix="c", rsuffix="p", how="inner")
Q = Q.assign(sb=Q.bidc + Q.bidp, sa=Q.askc + Q.askp).reset_index()
Q = Q[Q.sb > 0]
spot = yf.download("SPY", start="2020-01-01", progress=False, auto_adjust=False)["Close"].squeeze()
days = spot.index
first = days[pd.Series(days.isocalendar().week.values, days).ne(pd.Series(days.isocalendar().week.values, days).shift()).values]
QI = Q.set_index(k_).sort_index(); QI = QI[~QI.index.duplicated()]
tr = []
for d in first:
    q = Q[Q.date == d]
    if q.empty: continue
    dte = (q.expiration - d).dt.days
    fr, bk = q[dte.between(4, 10)], q[dte.between(25, 40)]
    if fr.empty or bk.empty: continue
    S = spot[d]; fe = fr.expiration.min(); be = bk.expiration.iloc[(bk.expiration - d - pd.Timedelta(days=30)).abs().argmin()]
    f = fr[fr.expiration == fe]; K = f.strike.iloc[(f.strike - S).abs().argmin()]
    if (d, be, K) not in QI.index or fe not in spot.index: continue
    F, B = QI.loc[(d, fe, K)], QI.loc[(d, be, K)]
    intr = abs(spot[fe] - K)
    bx = QI.loc[(fe, be, K)].sb if (fe, be, K) in QI.index else np.nan
    tr.append((fe, (F.sb - intr) / S, (intr - F.sa) / S, (F.sb - intr - B.sa + bx) / S))
T = pd.DataFrame(tr, columns=["date", "short straddle", "long straddle", "calendar"]).set_index("date")   # no row dropna: a missing calendar leg must not drop the straddles
wk = lambda r: (1 + r).resample("W-FRI").prod() - 1
SW = T.groupby(T.index).sum().resample("W-FRI").sum().reindex(wk(w).index).fillna(0)
sw_ = lambda r: r.mean() / r.std() * 52 ** .5
print(f"\n== round 11: SPY weekly option sleeves ({len(T)} trades) ==")
for nm, base in (("stack", w), ("round-4 pick", p4)):
    bw = wk(base)
    print(f"{nm} weekly S{sw_(bw):.2f} IS {sw_(bw[:'2022']):.2f} OOS {sw_(bw['2023':]):.2f}")
    for c in SW:
        h = SW[c]
        k = max((sw_((bw + a * h)[:"2022"]), a) for a in np.arange(0, 3.01, .25))[1]
        o = bw + k * h
        print(f"  {c}: S{sw_(h):.2f} (IS {sw_(h[:'2022']):.2f} OOS {sw_(h['2023':]):.2f}) corr {bw.corr(h):.2f} | IS k {k} -> all {sw_(o):.2f} IS {sw_(o[:'2022']):.2f} OOS {sw_(o['2023':]):.2f}")

# round 11b: delta-hedged short straddle. Daily: straddle delta 2N(d1)-1, sigma from the straddle mid (~0.8 S sigma sqrt(T)); hedge P&L = -delta x dS (1 bp per rebalance)
from math import erf, log, sqrt
Ncdf = lambda x: .5 * (1 + erf(x / sqrt(2)))
dh = []
for d in first:
    q = Q[(Q.date == d)]
    if q.empty: continue
    dte = (q.expiration - d).dt.days; fr = q[dte.between(4, 10)]
    if fr.empty: continue
    fe = fr.expiration.min(); f = fr[fr.expiration == fe]; S0 = spot[d]; K = f.strike.iloc[(f.strike - S0).abs().argmin()]
    if fe not in spot.index: continue
    path = spot[d:fe]; F = QI.loc[(d, fe, K)]; pnl, prev = F.sb - abs(path.iloc[-1] - K), 0.0
    for t0, t1 in zip(path.index[:-1], path.index[1:]):
        T_ = max((fe - t0).days, .5) / 365; S = path[t0]
        mid = QI.loc[(t0, fe, K)][["sb", "sa"]].mean() if (t0, fe, K) in QI.index else F[["sb", "sa"]].mean()
        sig = max(mid / (.8 * S * sqrt(T_)), .05)
        dl = -(2 * Ncdf((log(S / K) + sig ** 2 / 2 * T_) / (sig * sqrt(T_))) - 1)  # short straddle delta
        pnl += -dl * (path[t1] - S) - abs(-dl - prev) * S * 1e-4; prev = -dl
    dh.append((fe, pnl / S0))
DH = pd.Series(dict(dh)).sort_index(); DH = DH.groupby(DH.index).sum().resample("W-FRI").sum().reindex(SW.index).fillna(0)
print(f"\n== round 11b: delta-hedged short straddle ({len(dh)} trades) ==")
for nm, base in (("stack", w), ("round-4 pick", p4)):
    bw = wk(base); k = max((sw_((bw + a * DH)[:"2022"]), a) for a in np.arange(0, 3.01, .25))[1]; o = bw + k * DH
    print(f"{nm}: sleeve S{sw_(DH):.2f} (IS {sw_(DH[:'2022']):.2f} OOS {sw_(DH['2023':]):.2f}) corr {bw.corr(DH):.2f} | IS k {k} -> all {sw_(o):.2f} IS {sw_(o[:'2022']):.2f} OOS {sw_(o['2023':]):.2f}")

# round 12: no return fitting. (a) rolling 60d inverse-vol (risk parity) weights over the round-4 sleeves, scaled to the stack's vol; (b) vol targeting of p4 (lagged 20/60d vol)
print("\n== round 12: rolling risk parity + vol targeting ==")
RS = pd.concat([w.rename("stack"), X6, V.filter(like="XLE"), BK["non-tech 33"].rename("basket")], axis=1).fillna(0).loc[:, lambda d: d.std() > 0]
for L in (60, 120):
    iw = (1 / RS.rolling(L).std()).shift(); iw = iw.div(iw.sum(1), axis=0)
    rp = (RS * iw).sum(1)[L + 1:]
    rp = rp * w.std() / rp[:"2022"].std()
    line(f"risk parity {L}d over {list(RS.columns)}", rp)
for L in (20, 60):
    v = p4.rolling(L).std().shift()
    vt = p4 * (p4[:"2022"].std() / v).clip(upper=2)
    line(f"p4 vol-target {L}d (cap 2x)", vt.dropna())

# round 13: pairs trading (market neutral). Linked pairs, log-spread z-score over 20d (hedge ratio = 60d OLS beta, lagged); short spread at z>2, long at z<-2, exit at |z|<0.5; 2 bp per leg per trade
print("\n== round 13: pairs basket ==")
PRS = [("XLE", "XOP"), ("XLE", "OIH"), ("XOM", "CVX"), ("KO", "PEP"), ("GLD", "GDX"), ("GLD", "SLV"), ("GDX", "GDXJ"), ("V", "MA"), ("HD", "LOW"), ("UPS", "FDX"),
       ("JPM", "BAC"), ("GS", "MS"), ("WMT", "COST"), ("MCD", "YUM"), ("PG", "CL"), ("XLU", "IDU"), ("SPY", "RSP"), ("QQQ", "XLK"), ("EWA", "EWC"), ("TLT", "IEF"),
       ("XLP", "VDC"), ("SMH", "SOXX"), ("KRE", "KBE"), ("IWM", "IJR"), ("EFA", "VEA"), ("XLB", "VAW"), ("DUK", "SO"), ("T", "VZ"), ("LMT", "NOC"), ("UNP", "CSX")]
PX = yf.download(sorted({t for p in PRS for t in p}), start="2019-06-01", progress=False, auto_adjust=True)["Close"]
LR = np.log(PX).diff()
PR = {}
for a, b in PRS:
    beta = (LR[a].rolling(60).cov(LR[b]) / LR[b].rolling(60).var()).shift()
    sp = np.log(PX[a]) - beta * np.log(PX[b])
    z = (sp - sp.rolling(20).mean()) / sp.rolling(20).std()
    pos_, cur = [], 0
    for v in z.values:
        cur = -1 if v > 2 else 1 if v < -2 else 0 if abs(v) < .5 or np.isnan(v) else cur
        pos_.append(cur)
    p_ = pd.Series(pos_, z.index).shift()
    r = p_ * (LR[a] - beta * LR[b]) / (1 + beta.abs()) - p_.diff().abs() * 4e-4
    PR[f"{a}/{b}"] = r.reindex(w.index).fillna(0)
PR = pd.DataFrame(PR)
pb = PR.mean(1)
print("per pair S:", PR.apply(lambda r: round(r.mean() / r.std() * 252 ** .5, 2) if r.std() else 0).to_dict())
print(f"basket corr stack {w.corr(pb):.2f} p4 {p4.corr(pb):.2f}"); line("pairs basket", pb)
for base, nm in ((w, "stack"), (p4, "round-4 pick")):
    k = max((st((base + a * pb)[:"2022"])[2], a) for a in np.arange(0, 20.1, 1))[1]
    line(f"{nm} + IS k {k} pairs", base + k * pb)

# round 14: crypto 20d trend across a basket (same rule as BTC sleeve), equal weight over coins with data; 10 bp per switch
print("\n== round 14: crypto trend basket ==")
CO = "BTC ETH SOL XRP BNB ADA DOGE LTC LINK AVAX DOT BCH".split()
CP = yf.download([c + "-USD" for c in CO], start="2019-06-01", progress=False, auto_adjust=True)["Close"]
on = (CP > CP.shift(20)).shift(fill_value=False)
CR = (CP.pct_change().where(on, 0) - on.astype(int).diff().abs() * 1e-3)
cb = td(CR.where(CP.notna().shift(21, fill_value=False)).mean(1))
cbtc = X6["BTC 20d trend"].reindex(w.index).fillna(0)
print(f"basket corr stack {w.corr(cb):.2f} p4 {p4.corr(cb):.2f} BTC-trend {cbtc.corr(cb):.2f}"); line("crypto trend basket", cb)
p4x = p4 - .15 * cbtc  # round-4 pick without its BTC sleeve
for k in (.1, .15, .2, .3):
    line(f"p4 with crypto basket {k} instead of BTC .15", p4x + k * cb)

# round 16 (proxy, no option data): do the ETF-wheel candidates' underlyings co-move with the stack? XLE's underlying corr vs its wheel corr calibrates the proxy
print("\n== round 16: underlying corr with the stack (wheel-basket proxy) ==")
E16 = "SLV USO EEM FXI EWZ GDX EFA HYG XOP KRE SMH UNG EWJ FXE XLE".split()
U16 = yf.download(E16, start="2020-03-01", progress=False, auto_adjust=True)["Close"].pct_change().reindex(w.index).fillna(0)
print("corr all / OOS:", {t: (round(w.corr(U16[t]), 2), round(w["2023":].corr(U16[t]["2023":]), 2)) for t in E16})
print(f"XLE wheel corr with stack {w.corr(V['XLE down']):.2f} vs XLE underlying {w.corr(U16['XLE']):.2f}")
eb = U16[E16[:-1]].div(U16[E16[:-1]].std()).mean(1)
print(f"eq-risk basket of the 14 underlyings: corr stack {w.corr(eb):.2f} (OOS {w['2023':].corr(eb['2023':]):.2f})")

# round 17: real ETF wheel basket (14 non-correlated ETFs, "down" rule, ThetaData chains). weight picked on 2020-03..2022 only
print("\n== round 17: ETF wheel basket on the round-4 pick ==")
E6 = pd.read_csv("_wheel_div6.csv", index_col=0, parse_dates=True).pct_change().reindex(w.index).fillna(0)
for k in E6:
    c_, dd, sh = st(E6[k]); print(f"  {k:10} S{sh:5.2f} cagr {c_:6.1%} dd {dd:5.0%} corr stack {w.corr(E6[k]):.2f} p4 {p4.corr(E6[k]):.2f}")
b6 = E6.mean(1)
print(f"basket corr stack {w.corr(b6):.2f} p4 {p4.corr(b6):.2f} (OOS {p4['2023':].corr(b6['2023':]):.2f})"); line("ETF wheel basket", b6)
ks = (0, .1, .25, .5, .75, 1, 1.5)
for k in ks:
    line(f"p4 + ETF basket {k}", p4 + k * b6)
sr = lambda x: x.mean() / x.std() * 252 ** .5
kb = max(ks, key=lambda k: sr((p4 + k * b6)["2020-03-03":"2022"]))
pk = p4 + kb * b6
print(f"IS-picked k {kb}: OOS S {sr(pk['2023':]):.2f} vs p4 {sr(p4['2023':]):.2f}; weekly OOS {sr(pk['2023':].resample('W').sum()) / 252 ** .5 * 52 ** .5:.2f}")
print("by year:", {y: round(sr(g), 2) for y, g in pk.groupby(pk.index.year)})
for n in (5, 10):  # tails: drop the n best days of the blend, OOS
    o = pk["2023":]; print(f"OOS minus {n} best days S {sr(o.drop(o.nlargest(n).index)):.2f} (p4 {sr(p4['2023':].drop(p4['2023':].nlargest(n).index)):.2f})")

# round 18: own managed-futures trend (yfinance continuous front months, unadjusted rolls): sign of 60d and 250d return, 10% vol target per market, 2 bp per unit turnover
print("\n== round 18: futures trend (CTA) ==")
FU = "ES NQ YM RTY ZN ZB ZF GC SI HG PL CL NG HO RB ZC ZS ZW KC SB CC CT LE HE 6E 6J 6B 6A 6C 6S".split()
FP = yf.download([f + "=F" for f in FU], start="2015-01-01", progress=False, auto_adjust=True)["Close"].ffill()
FR = FP.pct_change().clip(-.2, .2)  # clip roll jumps
vol = FR.ewm(span=60).std() * 252 ** .5
for L in ((60,), (250,), (60, 250)):
    sig = sum(np.sign(FP / FP.shift(l) - 1) for l in L) / len(L)
    pos_ = (sig * .1 / vol).clip(-3, 3).shift()
    ct = (pos_ * FR - pos_.diff().abs() * 2e-4).mean(1).reindex(w.index).fillna(0)
    ct = ct * .1 / (ct[:"2022"].std() * 252 ** .5)  # scale to 10% vol (IS vol: the k pick below must not see 2023+)
    print(f"trend {L}: corr stack {w.corr(ct):.2f} p4 {p4.corr(ct):.2f} (OOS {p4['2023':].corr(ct['2023':]):.2f})"); line(f"CTA {L}", ct)
    ks18 = (0, .25, .5, 1, 1.5, 2)
    for k in ks18[1:]:
        line(f"p4 + CTA{L} {k}", p4 + k * ct)
    kb = max(ks18, key=lambda k: sr((p4 + k * ct)["2020-03-03":"2022"]))
    pk = p4 + kb * ct; o = pk["2023":]
    print(f"IS-picked k {kb}: OOS {sr(o):.2f} weekly {sr(o.resample('W').sum()) / 252 ** .5 * 52 ** .5:.2f} minus 10 best days {sr(o.drop(o.nlargest(10).index)):.2f}")

# round 19: calendar / overnight anomalies (SPY QQQ IWM, yfinance OHLC). turn-of-month = last day + first 3 days; overnight = buy close sell open, 1 bp per side
print("\n== round 19: calendar and overnight ==")
O3 = yf.download("SPY QQQ IWM".split(), start="2015-01-01", progress=False, auto_adjust=True)
R19 = {}
for t in "SPY QQQ IWM".split():
    c, o = O3["Close"][t], O3["Open"][t]
    r = c.pct_change()
    m = pd.Series(c.index.to_period("M"), index=c.index)
    dn = m.groupby(m).cumcount(); last = m != m.shift(-1)
    R19[f"{t} turn-of-month"] = r.where(last.shift(fill_value=False) | (dn < 3) & (dn > 0) | last, 0) - .0001 * (last | (dn == 2)).astype(int)
    R19[f"{t} overnight"] = o / c.shift() - 1 - .0002
R19 = pd.DataFrame(R19).reindex(w.index).fillna(0)
for k in R19:
    z = R19[k] * .1 / (R19[k][:"2022"].std() * 252 ** .5)  # IS vol scale
    kb = max((0, .25, .5, 1), key=lambda q: sr((p4 + q * z)["2020-03-03":"2022"]))
    print(f"{k:22} S all {sr(z):.2f} IS {sr(z['2020-03-03':'2022']):.2f} OOS {sr(z['2023':]):.2f} corr p4 {p4.corr(z):.2f} | IS-picked k {kb}: p4 OOS {sr((p4 + kb * z)['2023':]):.2f} | k .5 OOS {sr((p4 + .5 * z)['2023':]):.2f}")

# round 20: point-in-time equity factors long/short (EDGAR avail_date, DB candles incl. delisted) from sharpe3_factors.py -> _eq_factor.csv
print("\n== round 20: PIT equity factors ==")
R20 = pd.read_csv("_eq_factor.csv", index_col=0, parse_dates=True).reindex(w.index).fillna(0)
for k in R20:
    z = R20[k] * .1 / (R20[k][:"2022"].std() * 252 ** .5)  # IS vol scale
    kb = max((0, .25, .5, 1), key=lambda q: sr((p4 + q * z)["2020-03-03":"2022"]))
    print(f"{k:22} S all {sr(z):.2f} IS {sr(z['2020-03-03':'2022']):.2f} OOS {sr(z['2023':]):.2f} corr p4 {p4.corr(z):.2f} | IS-picked k {kb}: p4 OOS {sr((p4 + kb * z)['2023':]):.2f} | k .5 OOS {sr((p4 + .5 * z)['2023':]):.2f}")
z = R20["earnings yield"] * .1 / (R20["earnings yield"][:"2022"].std() * 252 ** .5)
for lab, x in (("p4", p4), ("p4 + .5 EY", p4 + .5 * z)):
    o = x["2023":]
    print(f"{lab:12} OOS {sr(o):.2f} minus 10 best days {sr(o.drop(o.nlargest(10).index)):.2f} weekly {sr(o.resample('W').sum()) / 252 ** .5 * 52 ** .5:.2f} IS {sr(x['2020-03-03':'2022']):.2f}")

# round 21: short-term reversal (5d, weekly) and earnings drift (SUE on net income) from sharpe3_factors2.py -> _eq_factor2.csv
print("\n== round 21: reversal and earnings drift ==")
R21 = pd.read_csv("_eq_factor2.csv", index_col=0, parse_dates=True).reindex(w.index).fillna(0)
for k in R21:
    z = R21[k] * .1 / (R21[k][:"2022"].std() * 252 ** .5)  # IS vol scale
    kb = max((0, .25, .5, 1), key=lambda q: sr((p4 + q * z)["2020-03-03":"2022"]))
    print(f"{k:22} S all {sr(z):.2f} IS {sr(z['2020-03-03':'2022']):.2f} OOS {sr(z['2023':]):.2f} corr p4 {p4.corr(z):.2f} | IS-picked k {kb}: p4 OOS {sr((p4 + kb * z)['2023':]):.2f} | k .5 OOS {sr((p4 + .5 * z)['2023':]):.2f}")
z = R20["earnings yield"] * .1 / (R20["earnings yield"][:"2022"].std() * 252 ** .5)
z2 = R21["reversal 5d weekly"] * .1 / (R21["reversal 5d weekly"][:"2022"].std() * 252 ** .5)
for lab, x in (("p4 + .5 EY", p4 + .5 * z), ("p4 + .5 EY + .5 REV", p4 + .5 * z + .5 * z2), ("p4 + .5 EY + 1 REV", p4 + .5 * z + z2)):
    o = x["2023":]
    print(f"{lab:20} OOS {sr(o):.2f} minus 10 best days {sr(o.drop(o.nlargest(10).index)):.2f} weekly {sr(o.resample('W').sum()) / 252 ** .5 * 52 ** .5:.2f} IS {sr(x['2020-03-03':'2022']):.2f}")

# round 24: insider buys, news sentiment, analyst-surprise drift, pre-FOMC drift (EODHD) from sharpe3_alt.py -> _eq_alt.csv
print("\n== round 24: insider, sentiment, analyst surprise, pre-FOMC ==")
R24 = pd.read_csv("_eq_alt.csv", index_col=0, parse_dates=True).reindex(w.index).fillna(0)
for k in R24:
    z = R24[k] * .1 / (R24[k].std() * 252 ** .5)
    kb = max((0, .25, .5, 1), key=lambda q: sr((p4 + q * z)["2020-03-03":"2022"]))
    o = (p4 + kb * z)["2023":]
    print(f"{k:24} S IS {sr(z['2020-03-03':'2022']):.2f} OOS {sr(z['2023':]):.2f} corr p4 {p4.corr(z):.2f} | IS-picked k {kb}: p4 OOS {sr(o):.2f} minus 10 best {sr(o.drop(o.nlargest(10).index)):.2f} | k .5 OOS {sr((p4 + .5 * z)['2023':]):.2f}")

# rounds 25-27: pre-earnings straddle, dispersion (sharpe3_straddle.py -> _eq_straddle.csv), SPY 0DTE condor (sharpe3_0dte.py -> _eq_0dte.csv); 0DTE starts 2022-11, so its IS-picked k is 0 and only k=.5 is informative
print("\n== rounds 25-27: option streams ==")
R27 = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in ("_eq_straddle.csv", "_eq_0dte.csv")], axis=1).reindex(w.index).fillna(0)
for k in R27:
    z = R27[k] * .1 / (R27[k].std() * 252 ** .5)
    kb = max((0, .25, .5, 1), key=lambda q: sr((p4 + q * z)["2020-03-03":"2022"]))
    o = (p4 + kb * z)["2023":]
    print(f"{k:24} S IS {sr(z['2020-03-03':'2022']):.2f} OOS {sr(z['2023':]):.2f} corr p4 {p4.corr(z):.2f} | IS-picked k {kb}: p4 OOS {sr(o):.2f} minus 10 best {sr(o.drop(o.nlargest(10).index)):.2f} | k .5 OOS {sr((p4 + .5 * z)['2023':]):.2f}")

# round 28: every saved candidate stream at once. Selection and weights on IS (2020-03-03..2022) only: keep streams with IS S > .3,
# corr with p4 < .3 (R28_CORR) and >= 250 IS days; each scaled to 10% IS vol; equal weight k (grid on IS) or IS mean-variance weights (shrunk to equal).
print("\n== round 28: all weak streams together ==")
A = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True).add_prefix(f[4:-4] + ": ") for f in sorted(glob.glob("_eq_*.csv")) + ["_intraday_sig.csv"]], axis=1)
A = A.loc[:, ~A.columns.duplicated()]
A = A.apply(lambda c: c.pct_change() if c.dropna().min() > .2 else c).reindex(w.index).fillna(0)  # some files hold equity levels, not returns
I, O = slice("2020-03-03", "2022"), slice("2023", None)
srs = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0
keep = [k for k in A if (A[k][I] != 0).sum() >= 250 and srs(A[k][I]) > float(os.environ.get("R28_MIN", .3)) and abs(A[k][I].corr(p4[I])) < float(os.environ.get("R28_CORR", .3))]
print("  excluded, IS S > .8:", {k: (round(srs(A[k][I]), 2), round(A[k][I].corr(p4[I]), 2), int((A[k][I] != 0).sum())) for k in A if k not in keep and srs(A[k][I]) > .8})
Z = pd.DataFrame({k: A[k] * .1 / (A[k][I].std() * 252 ** .5) for k in keep})
for k in keep:
    print(f"  {k:45} S IS {srs(Z[k][I]):5.2f} OOS {srs(Z[k][O]):5.2f} corr p4 {Z[k].corr(p4):.2f}")
print("  avg pairwise corr", round((Z.corr().values.sum() - len(keep)) / max(len(keep) ** 2 - len(keep), 1), 2))
eqw = Z.mean(1)
k = max((srs((p4 + b * eqw)[I]), b) for b in np.arange(0, 3.01, .25))[1]
mv = np.linalg.solve(Z[I].cov().values + np.eye(len(keep)) * Z[I].var().mean(), Z[I].mean().values)  # ridge = shrink to equal
mvs = Z @ (mv / np.abs(mv).sum())
k2 = max((srs((p4 + b * mvs)[I]), b) for b in np.arange(0, 3.01, .25))[1]
for lab, x in (("p4", p4), (f"p4 + {k} equal-weight basket ({len(keep)})", p4 + k * eqw), (f"p4 + {k2} IS mean-variance basket", p4 + k2 * mvs),
               ("p4 + 1 equal-weight basket", p4 + eqw), ("p4 + 2 equal-weight basket", p4 + 2 * eqw)):
    print(f"  {lab:42} IS {srs(x[I]):5.2f} OOS {srs(x[O]):5.2f} minus 10 best OOS {srs(x[O].drop(x[O].nlargest(10).index)):5.2f} by year {dict((y, round(srs(v), 2)) for y, v in x[O].groupby(x[O].index.year))}")
