"""Diversify instead of timing: the no-hindsight mix (regime.py) blended with gold, long bonds and managed futures (DBMF from 2019-05,
KMLM from 2021, else BIL), by inverse 60d vol (risk parity) with an optional leverage to a vol target, or a monthly switch to the
stream with the best 63d return / vol (pick 1 or 2). Weights from yesterday's data, monthly rebalance, 0.1% per unit turnover, leverage above 1x financed at BIL."""
import numpy as np, pandas as pd, yfinance as yf
from mag7 import stats
from regime import mix, per

X = yf.download(["GLD", "TLT", "DBMF", "KMLM", "BIL", "IEF"], start="2016-01-01", progress=False, auto_adjust=True).Close
R0 = X.pct_change(fill_method=None)
MF = R0.DBMF.fillna(R0.KMLM).fillna(R0.BIL)   # managed futures; BIL before 2019-05


def blend(S, w):
    w = w.where(w.index.to_series().dt.month.diff().ne(0)).ffill().shift(1).fillna(0)
    fin = (w.sum(axis=1) - 1).clip(lower=0) * R0.BIL.reindex(S.index).fillna(0)   # leverage on the HELD weights, borrowed at BIL
    return (w * S).sum(axis=1) - .001 * w.diff().abs().sum(axis=1).fillna(0) - fin


if __name__ == "__main__":
    for name in (10, 20):
        m = mix[name]
        S = pd.DataFrame({"mix": m, "GLD": R0.GLD, "TLT": R0.TLT, "IEF": R0.IEF, "MF": MF}).reindex(m.index).fillna(0)
        vol = S.rolling(60).std() * 252 ** .5
        print(f"\n== PIT{name} + POC playbook: CAGR DD sharpe 2018+ | 2018-19 | 2020-23 | 2024+")
        print(f"{'mix alone':44} {per(m)}")
        print("corr 2018+:", S["2018":].corr().round(2)["mix"].to_dict())
        for cols in (["mix", "GLD"], ["mix", "GLD", "TLT"], ["mix", "GLD", "MF"], ["mix", "GLD", "TLT", "MF"], ["mix", "GLD", "IEF", "MF"]):
            iv = 1 / vol[cols]; w0 = iv.div(iv.sum(axis=1), axis=0)
            for tv in (None, .2, .3):
                lev = 1 if tv is None else (tv / (blend(S[cols], w0).rolling(60).std() * 252 ** .5)).clip(upper=2)
                w = w0.mul(lev, axis=0) if tv else w0
                print(f"{'risk parity ' + '+'.join(cols) + (f' lev to {tv:.0%} vol (max 2x)' if tv else ''):44} {per(blend(S[cols], w))}")
            for mw in (.5, .6, .7):
                w = pd.DataFrame({c: mw if c == "mix" else (1 - mw) / (len(cols) - 1) for c in cols}, index=S.index)
                print(f"{'fixed ' + f'{mw:.0%} mix, rest equal ' + '+'.join(cols[1:]):44} {per(blend(S[cols], w))}")
        sc = S.rolling(63).mean() / S.rolling(63).std()
        for k in (1, 2):
            pick = sc.rank(axis=1, ascending=False) <= k
            print(f"{f'monthly switch: best {k} by 63d return/vol':44} {per(blend(S, pick.div(pick.sum(axis=1), axis=0)))}")
