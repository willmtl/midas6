# Washout cluster book (cluster_sleeve.csv, all-names K20 c50: f = gross long weight, x_unhedged_K20 = excess-of-bill
# return per unit of equity; x_hedged_K20 = same with an IWM short, corr 0.84 with -f x IWM) hedged with a cash-funded
# IWM put spread instead of the short: held while f > 0, ~30 DTE (first expiration >= dte_min days), rolled at < 7 DTE,
# resized when the target is off by > 50%; target = f x equity notional (k 1) or f / spread delta (delta-matched).
# Bought at the ask, sold at the bid, marked at mid, 15:50 IWM chains. Beside the benchmark (common.base): base + book + hedge.
# Output: engine/reports/washout_iwm_putspread.txt
import numpy as np, pandas as pd, engine.data as D
from engine.experiments.hedge_tests.common import base, rf, chains, put_spread_book, st, shp
gb = base(); sess = gb['2020-03-02':].index; F = rf(sess)
O = pd.read_csv('engine/reports/cluster_sleeve.csv', index_col=0, parse_dates=True).reindex(sess).fillna(0)
f, xu, xh = O.f_all_K20_c50, O.x_unhedged_K20, O.x_hedged_K20
C, src = chains('IWM'); S = D.bars('IWM').close
out = [f'IWM chains: {src}; book exposure f > 0 on {(f > 0).mean():.0%} of sessions, mean f when on {f[f > 0].mean():.2f}']
def runs(fl, fs, k, delta):
    def want(d, s, h):
        ft = f.get(d, 0)
        if ft <= 0: return 0
        if h is None or (h['e'] - d).days < 7:
            return (30, fl, fs, (lambda debit, nd, s_: k * ft / s_ / nd) if delta else (lambda debit, nd, s_: k * ft / s_))
        tgt = k * ft / s / (h['nd'] if delta else 1)
        return ('resize', tgt) if abs(tgt / h['n'] - 1) > .5 else None
    return put_spread_book(C, S, sess, want)
rows = {'base': gb[sess], 'base + book unhedged': gb[sess] + xu, 'base + book IWM short (x_hedged)': gb[sess] + xh}
hedges = {}
for fl, fs in ((1.0, .90), (.97, .87), (1.0, .95)):
    for k, delta in ((1, False), (1, True), (.5, True)):
        lbl = f'put {fl:.2f}/{fs:.2f} {"delta" if delta else "notional"} x{k}'
        p, T = runs(fl, fs, k, delta); hedges[lbl] = (p, T)
        rows[f'base + book + {lbl}'] = gb[sess] + xu + p
out.append('\n== cagr / Sharpe / max dd | IS 2020-23 | OOS 2024+ | excess-of-bill Sharpe | worst month')
for k, r in rows.items(): out.append(f'{k:52s} {st(r, F)}')
out.append('\n== book alone (excess of bill): Sharpe all | IS | OOS ; hedge P&L sum all | IS | OOS (pt of equity) ; trades, premium paid')
ih = xh - xu
out.append(f'{"book unhedged":40s} {shp(xu):.2f} | {shp(xu[:"2023"]):.2f} | {shp(xu["2024":]):.2f}')
out.append(f'{"book + IWM short":40s} {shp(xh):.2f} | {shp(xh[:"2023"]):.2f} | {shp(xh["2024":]):.2f} ; short P&L {ih.sum()*100:+.2f} | {ih[:"2023"].sum()*100:+.2f} | {ih["2024":].sum()*100:+.2f}')
for lbl, (p, T) in hedges.items():
    x = xu + p
    out.append(f'{"book + " + lbl:40s} {shp(x):.2f} | {shp(x[:"2023"]):.2f} | {shp(x["2024":]):.2f} ; hedge {p.sum()*100:+.2f} | {p[:"2023"].sum()*100:+.2f} | {p["2024":].sum()*100:+.2f} ; {len(T)} trades, premium {T.prem.sum()*100:.2f}' if len(T) else lbl + ' no trades')
# tails: the book's 10 worst weeks, what each hedge paid there
wk = lambda r: r.resample('W-FRI').sum()
W = pd.DataFrame({'book': wk(xu), 'IWM short': wk(ih), **{l: wk(p) for l, (p, _) in hedges.items()}})
out.append('\n== book\'s 10 worst weeks (pt of equity): book loss and each hedge\'s P&L that week')
out.append(W.nsmallest(10, 'book').mul(100).round(2).to_string())
out.append('\n== hedge P&L ex the 5 best hedge weeks (is it one crash?)')
for c in W.columns[1:]: out.append(f'{c:40s} sum {W[c].sum()*100:+.2f}  top5 weeks {W[c].nlargest(5).sum()*100:+.2f}  ex-top5 {(W[c].sum()-W[c].nlargest(5).sum())*100:+.2f}')
print('\n'.join(out)); open('engine/reports/washout_iwm_putspread.txt', 'w').write('\n'.join(out) + '\n')
