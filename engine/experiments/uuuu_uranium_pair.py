#!/usr/bin/env python3
"""UUUU vs URANIUM: is there a stat-arb between Energy Fuels and the uranium price?

No daily spot U3O8 or SPUT NAV history is free, so uranium = U-UN.TO (Sprott Physical Uranium Trust, before 2021
Uranium Participation Corp: both hold physical U3O8) in USD. Rare earths = REMX. Equity alternative = URNM (2020+).
Rolling 252d OLS of UUUU daily returns on the factors, betas from the past only. Residual e = r_uuuu - b.r_f.
Signal z = sum of last L residuals / (sd * sqrt(L)); hold sign*(-1 if z>k, +1 if z<-k) next day, hedged, so the
book earns pos * e. Costs: 10 bps per unit position change (UUUU + hedge legs) and 3%/yr borrow while short UUUU.
sign -1 = mean reversion, +1 = residual momentum. Grid picked on in-sample IR (to 2022), scored 2023+.

Run in the backend container:
  deck-stack exec backend -- python -u engine/experiments/uuuu_uranium_pair.py
"""
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf

SPLIT = "2023-01-01"
COST, BORROW, WIN = 0.0010, 0.03, 252


def closes(tks):
    d = yf.download(tks, period="max", progress=False, auto_adjust=True)["Close"]
    return d.ffill(limit=3)


def residuals(r, y, xs):
    e = pd.Series(np.nan, index=r.index)
    rr = r[[y] + xs].dropna()
    for i in range(WIN, len(rr)):
        w = rr.iloc[i - WIN:i]
        X = np.column_stack([np.ones(WIN), w[xs].values])
        b = np.linalg.lstsq(X, w[y].values, rcond=None)[0]
        e[rr.index[i]] = rr[y].iloc[i] - b[0] - rr[xs].iloc[i].values @ b[1:]
    return e.dropna()


def book(e, L, k, sign):
    z = e.rolling(L).sum() / (e.rolling(WIN).std() * np.sqrt(L))
    pos = (sign * (-(z > k).astype(float) + (z < -k).astype(float))).shift(1).fillna(0)
    return pos * e - COST * pos.diff().abs().fillna(0) - (pos < 0) * BORROW / 252


def ir(p):
    return p.mean() / p.std() * np.sqrt(252) if p.std() > 0 else 0.0


if __name__ == "__main__":
    px = closes(["UUUU", "U-UN.TO", "CADUSD=X", "REMX", "URNM", "MP"])
    px["U-UN.TO"] = px["U-UN.TO"] * px["CADUSD=X"]
    r = px.drop(columns="CADUSD=X").pct_change().dropna(how="all")
    r = r[r.index >= "2011-01-01"]

    print("daily return correlation with UUUU, by year")
    print(r.groupby(r.index.year).corr()["UUUU"].unstack()[["U-UN.TO", "URNM", "REMX", "MP"]].round(2).to_string())

    for name, xs in [("physical U + REMX", ["U-UN.TO", "REMX"]), ("URNM + REMX", ["URNM", "REMX"])]:
        e = residuals(r, "UUUU", xs)
        rr = r.loc[e.index]
        print(f"\n== {name}: residuals {e.index[0].date()} .. {e.index[-1].date()}")
        print(f"hedge R2 {1 - e.var() / rr['UUUU'].var():.2f}   residual vol {e.std() * np.sqrt(252):.0%}/yr")
        print("residual autocorr lag1..5:", " ".join(f"{e.autocorr(l):+.3f}" for l in range(1, 6)))
        rows = []
        for sign in (-1, 1):
            for L in (1, 3, 5, 10, 20, 60):
                for k in (1.0, 1.5, 2.0):
                    p = book(e, L, k, sign)
                    rows.append((sign, L, k, ir(p[p.index < SPLIT]), ir(p[p.index >= SPLIT]),
                                 p[p.index >= SPLIT].sum(), (p != 0).mean()))
        g = pd.DataFrame(rows, columns=["sign", "L", "k", "IR_is", "IR_oos", "oos_sum", "active"])
        print(g.round(2).to_string(index=False))
        best = g.loc[g.IR_is.idxmax()]
        print(f"picked in-sample: sign {best.sign:+.0f} L {best.L:.0f} k {best.k}  IS IR {best.IR_is:.2f}  "
              f"OOS IR {best.IR_oos:.2f}   grid OOS IR median {g.IR_oos.median():.2f}, "
              f"share > 0 {(g.IR_oos > 0).mean():.0%}")
