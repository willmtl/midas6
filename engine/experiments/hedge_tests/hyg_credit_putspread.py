# HYG put spread when credit weakens ahead of equities, vs the same premium on QQQ put spreads (same dates), vs HYG
# spreads bought every month regardless (does the signal add anything). Credit proxy over 2020-26: HYG/IEF total-return
# ratio (FRED BAMLH0A0HYM2 is only served from 2023-12; checked on that overlap). Signal at the close of d:
#   20d change of log(HYG/IEF) <= its trailing 252d 10th percentile (shifted, no look-ahead) and QQQ >= 97% of its 63d high.
# Trade at d (HYG: EOD NBBO, HYG has no cached 15:50 chain; QQQ: 15:50): first expiration >= 30 days, long strike nearest
# spot x kl, short nearest spot x ks, premium budget B of equity per trade, held to expiration, one at a time.
# Output: engine/reports/hyg_credit_putspread.txt
import numpy as np, pandas as pd, engine.data as D
from engine.experiments.hedge_tests.common import base, rf, chains, put_spread_book, st, shp
gb = base(); sess = gb['2020-03-02':].index; F = rf(sess); B = .005
px = lambda t: D.bars(t, '2016-01-01').adj_close
h, i, q = px('HYG'), px('IEF'), px('QQQ')
c = np.log(h / i).reindex(q.index).ffill(); c20 = c.diff(20)
weak = c20 <= c20.rolling(252).quantile(.10).shift(1)
up = q >= .97 * q.rolling(63).max()
sig = (weak & up).reindex(sess).fillna(False)
out = [f'signal days 2020-03+: {sig.sum()} ({sig[:"2023"].sum()} IS, {sig["2024":].sum()} OOS); first days of runs: {(sig & ~sig.shift(1, fill_value=False)).sum()}']
hy = pd.read_csv('engine/.cache/fred/BAMLH0A0HYM2.csv', index_col=0, parse_dates=True).squeeze().reindex(q.index).ffill()
ov = pd.DataFrame({'proxy': -c20, 'oas': hy.diff(20)}).dropna()
out.append(f'proxy check 2024+: corr(-20d HYG/IEF change, 20d OAS change) {ov.proxy.corr(ov.oas):.2f}; OAS 20d change on signal days median {ov.oas[sig.reindex(ov.index).fillna(False)].median():+.2f} vs all {ov.oas.median():+.2f}')
# does the signal predict anything? forward 21d returns from signal closes vs all days
fw = lambda p: (p.shift(-21) / p - 1).reindex(sess)
for t, p in (('QQQ', q), ('HYG', h)):
    r = fw(p)
    for lbl, m in (('IS', r.index < '2024'), ('OOS', r.index >= '2024')):
        a, s_ = r[m].dropna(), r[m & sig].dropna()
        out.append(f'{t} fwd 21d {lbl}: signal median {s_.median():+.2%} p10 {s_.quantile(.1):+.2%} (n {len(s_)}) | all median {a.median():+.2%} p10 {a.quantile(.1):+.2%}')
def book(tk, kl, ks, on):
    C, src = chains(tk); S = D.bars(tk).close
    want = lambda d, s, held: (30, kl, ks, lambda debit, nd, s: B / debit) if held is None and on.get(d, False) else None
    p, T = put_spread_book(C, S, sess, want); return p, T, src
monthly = pd.Series(False, sess); monthly[sess.to_series().groupby(sess.to_period('M')).first().values] = True
hed = {}
for lbl, tk, kl, ks, on in (('HYG ATM/-4% on signal', 'HYG', 1.0, .96, sig), ('HYG 98/94 on signal', 'HYG', .98, .94, sig),
                            ('QQQ ATM/-10% on signal', 'QQQ', 1.0, .90, sig), ('QQQ 97/87 on signal', 'QQQ', .97, .87, sig),
                            ('HYG ATM/-4% every month', 'HYG', 1.0, .96, monthly)):
    hed[lbl] = book(tk, kl, ks, on)
out.append('\n== trades: return on premium (pnl / premium); n, IS sum, OOS sum, median, win, best, top-2 share of total, worst')
for lbl, (p, T, src) in hed.items():
    if not len(T): out.append(f'{lbl}: no trades'); continue
    T['ret'] = T.pnl / T.prem; oos = T.d0 >= '2024'
    top2 = T.pnl.nlargest(2).sum() / T.pnl.sum() if T.pnl.sum() > 0 else np.nan
    out.append(f'{lbl:28s} [{src}] n {len(T)} IS {T.ret[~oos].sum():+.2f} (n{(~oos).sum()}) OOS {T.ret[oos].sum():+.2f} (n{oos.sum()}) median {T.ret.median():+.2f} '
               f'win {(T.ret > 0).mean():.0%} best {T.ret.max():+.2f} top-2 share {top2:.2f} worst {T.ret.min():+.2f}; equity P&L {p.sum()*100:+.2f} pt, premium {T.prem.sum()*100:.2f} pt')
out.append('\n== beside the benchmark: cagr / Sharpe / max dd | IS 2020-23 | OOS 2024+ | excess-of-bill Sharpe | worst month')
out.append(f'{"base":32s} {st(gb[sess], F)}')
for lbl, (p, T, _) in hed.items(): out.append(f'{"base + " + lbl:32s} {st(gb[sess] + p, F)}')
# the base's worst months: what each hedge paid
M = pd.DataFrame({'base': (1 + gb[sess]).resample('ME').prod() - 1, **{l: p.resample('ME').sum() for l, (p, _, _) in hed.items()}})
out.append('\n== base\'s 8 worst months (pct of equity): hedge P&L in that month'); out.append(M.nsmallest(8, 'base').mul(100).round(2).to_string())
print('\n'.join(out)); open('engine/reports/hyg_credit_putspread.txt', 'w').write('\n'.join(out) + '\n')
