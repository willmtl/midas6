# What drives each sector (user: "multi factor analysis to figure out exactly what drives each sector", 2026-12-26).
# Weekly returns of the 11 SPDR sectors, 2014..2026, regressed jointly on style factors (ETF spreads: market SPY, size IWM-SPY,
# value IWD-IWF, momentum MTUM-SPY, quality QUAL-SPY, low vol USMV-SPY) and macro factors (FRED weekly changes: 10y yield,
# 2s10s curve, Baa-10y credit spread (ICE high-yield on FRED is 3y only), 10y breakeven; log returns: WTI oil, broad dollar). Explanatory, not a trade signal.
# Columns: effect = sector % move per 1-sd week of the factor (joint regression), t; share = covariance share of variance
# (beta * cov(f, y) / var(y), sums to R2; negative = overlaps with correlated factors). Halves + last 3y for stability.
# shortcut: price returns (adj_close is split-only), plain OLS t (weekly returns, little autocorrelation); XLC starts 2018-06.
#   deck-stack exec backend -- sh -c 'cd /app && PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/sector_factors.py'
import numpy as np, pandas as pd
import engine.data as D

SECT = {"XLC": "Communication", "XLY": "Cons Discretionary", "XLP": "Cons Staples", "XLE": "Energy", "XLF": "Financials",
        "XLV": "Health Care", "XLI": "Industrials", "XLK": "Technology", "XLB": "Materials", "XLRE": "Real Estate", "XLU": "Utilities"}
ETF = list(SECT) + ["SPY", "IWM", "IWD", "IWF", "MTUM", "QUAL", "USMV"]
px = pd.DataFrame({t: D.bars(t, "2013-06-01").adj_close for t in ETF})
px.index = pd.to_datetime(px.index)
r = px.resample("W-FRI").last().pct_change()
fr = pd.DataFrame({s: D.fred(s) for s in ("DGS10", "T10Y2Y", "BAA10Y", "T10YIE", "DCOILWTICO", "DTWEXBGS")})
fr.index = pd.to_datetime(fr.index)
fw = fr.resample("W-FRI").last()
F = pd.DataFrame({"market": r.SPY, "size": r.IWM - r.SPY, "value": r.IWD - r.IWF, "momentum": r.MTUM - r.SPY,
                  "quality": r.QUAL - r.SPY, "low vol": r.USMV - r.SPY,
                  "10y yield": fw.DGS10.diff(), "curve 2s10s": fw.T10Y2Y.diff(), "credit spread": fw.BAA10Y.diff(),
                  "breakeven": fw.T10YIE.diff(), "oil": np.log(fw.DCOILWTICO.where(fw.DCOILWTICO > 0)).diff(),
                  "dollar": np.log(fw.DTWEXBGS).diff()})["2014":]


def fit(y, X):
    d = pd.concat([y, X], axis=1).dropna()
    y, X = d.iloc[:, 0].values, d.iloc[:, 1:]
    Z = (X - X.mean()) / X.std()
    A = np.column_stack([np.ones(len(Z)), Z.values])
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    e = y - A @ b
    se = np.sqrt(np.diag(np.linalg.inv(A.T @ A)) * e.var(ddof=A.shape[1]))
    share = b[1:] * np.array([np.cov(Z[c], y)[0, 1] for c in Z]) / y.var(ddof=1)
    return pd.DataFrame({"effect": b[1:] * 100, "t": b[1:] / se[1:], "share": share * 100}, index=X.columns), 1 - e.var() / y.var(), len(y)


pd.set_option("display.width", 230)
print(f"weekly {F.index[0].date()}..{F.index[-1].date()}; factor correlations above 0.5:")
cm = F.corr()
print("  " + ", ".join(f"{a}/{b} {cm.at[a, b]:+.2f}" for i, a in enumerate(cm) for b in cm.columns[i + 1:] if abs(cm.at[a, b]) > .5))
eff, shr, summ = {}, {}, []
for tk, name in SECT.items():
    res, r2, n = fit(r[tk], F)
    eff[tk], shr[tk] = res.effect.round(2).astype(str) + np.where(res.t.abs() > 2.6, "*", ""), res.share
    ex, r2x, _ = fit(r[tk] - r.SPY, F.drop(columns="market"))         # what moves it vs the market
    halves = [fit(r[tk][a:b], F[a:b])[0].share.drop("market").idxmax() if r[tk][a:b].count() > 100 else "-" for a, b in (("2014", "2019"), ("2020", "2026"))]
    last3 = fit(r[tk][-156:], F[-156:])[0].share.drop("market").nlargest(2)
    top = ex.share.nlargest(3)
    summ.append(dict(sector=f"{tk} {name}", n=n, R2=round(100 * r2), R2_vs_mkt=round(100 * r2x),
                     drivers_vs_market=", ".join(f"{k} {v:.0f}% ({'+' if ex.effect[k] > 0 else '-'})" for k, v in top.items()),
                     top_2014_19=halves[0], top_2020_26=halves[1], top_last3y=", ".join(last3.index)))
print("\n== effect: sector % per 1-sd week of each factor, joint regression (* = |t| > 2.6)")
print(pd.DataFrame(eff).T.to_string())
print("\n== share of weekly variance explained by each factor (%; sums to R2)")
print(pd.DataFrame(shr).T.round(0).astype(int).to_string())
print("\n== summary: R2 vs market = sector minus SPY on the non-market factors; drivers ranked by share, sign = direction")
print(pd.DataFrame(summ).to_string(index=False))
# ✅ 2026-12-26 info (engine/reports/sector_factors.md): beyond the market, sectors move on value-vs-growth, low vol and oil; rates minor.
