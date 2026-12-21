"""Split the mix into its two streams and recombine by risk: PIT top 10/20 momentum book alone, POC playbook alone (idle cash in BIL,
N=10 and N=20 slots), then inverse-vol blends of book + playbook (+ GLD, managed futures), levered to a vol target (max 2x, margin at BIL)."""
import pandas as pd
from regime import B, tr, per, R
from regime2 import MF, R0, blend
from swing_portfolio import sim

bil = R["BIL"]
pb = {}
for N in (10, 20):
    e = sim(tr, N, .002, B[10].index.to_series(), (1 + bil.reindex(B[10].index).fillna(0)).cumprod(), True)[3]
    pb[N] = e.pct_change().fillna(0)
if __name__ == "__main__":
    for bk in (10, 20):
        book = B[bk].pct_change().fillna(0)
        S = pd.DataFrame({"book": book, "pb10": pb[10], "pb20": pb[20], "GLD": R0.GLD, "MF": MF}).reindex(book.index).fillna(0)
        if bk == 10:
            for c in ("pb10", "pb20"):
                print(f"{'playbook alone ' + c + ', idle in BIL':52} {per(S[c])}")
        print(f"\n{f'PIT{bk} book alone':52} {per(S.book)}   corr book/pb10 {S['2018':].corr().loc['book', 'pb10']:.2f}")
        vol = S.rolling(60).std() * 252 ** .5
        for cols in (["book", "pb10"], ["book", "pb20"], ["book", "pb20", "GLD"], ["book", "pb20", "GLD", "MF"]):
            iv = 1 / vol[cols]; w0 = iv.div(iv.sum(axis=1), axis=0)
            for tv in (None, .25, .35):
                if tv:
                    lev = (tv / (blend(S[cols], w0).rolling(60).std() * 252 ** .5)).clip(upper=2)
                    w = w0.mul(lev, axis=0); r = blend(S[cols], w) - (w.sum(axis=1).shift(1).fillna(0) - 1).clip(lower=0) * bil.reindex(S.index).fillna(0)
                else:
                    r = blend(S[cols], w0)
                print(f"{'risk parity ' + '+'.join(cols) + (f' lev to {tv:.0%} (max 2x)' if tv else ''):52} {per(r)}")
