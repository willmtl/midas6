"""Buff Dormeier, "Investing with Volume Analysis" (2011): the Volume Price Confirmation Indicator and VWMA crossovers.
VPCI = (VWMA_L - SMA_L) x (VWMA_S / SMA_S) x (VMA_S / VMA_L), S = 5, L = 20 (Dormeier's short-term setting), and 10/50.
Positive = volume confirms the price trend. Dormeier's claim: an SMA crossover filtered by VPCI beats the plain crossover.
SPY / QQQ daily 2017-2026 (data.bars), long or cash, 1 bp per unit traded, position set at the close for the next day:
- SMA(S) > SMA(L) crossover alone, and the same only while VPCI > 0 (Dormeier's filter);
- VWMA(L) > SMA(L) alone (volume-weighted price above plain price = buying on volume);
- the 50/200 trend book (the best trend rule found earlier) with and without VPCI(10/50) > 0.
CAGR / Sharpe / DD [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/vpci.py"""
from engine import data
from engine.experiments.income_etfs import total_return

COST = 1e-4


def show(x):
    def one(s):
        return (f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f} "
                f"DD {((1 + s).cumprod() / (1 + s).cumprod().cummax().clip(lower=1) - 1).min() * 100:6.1f}%")
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, '2016-01-01')
    c, v = b.adj_close, b.volume * b.close / b.adj_close
    r = total_return(tk, '2016-01-01')[0].pct_change().reindex(c.index)   # with dividends (adj_close is split-only); labelled by its own date (position from the prior close), so the year splits are exact
    sma = lambda n: c.rolling(n).mean()
    vwma = lambda n: (c * v).rolling(n).sum() / v.rolling(n).sum()
    vpci = lambda s, l: (vwma(l) - sma(l)) * (vwma(s) / sma(s)) * (v.rolling(s).mean() / v.rolling(l).mean())
    book = lambda m: (lambda p: (p.shift() * r - p.diff().abs().shift() * COST)['2017':].dropna())(m.astype(float))
    print(f"\n{tk}   [all | <=2021 | 2022+]")
    print(f"  {'buy-and-hold':34s} {show(r['2017':].dropna())}")
    for s, l in ((5, 20), (10, 50)):
        x = sma(s) > sma(l)
        print(f"  {f'SMA {s}/{l}':34s} {show(book(x))}  in {x['2017':].mean():.0%}")
        print(f"  {f'SMA {s}/{l} and VPCI {s}/{l} > 0':34s} {show(book(x & (vpci(s, l) > 0)))}")
        print(f"  {f'VWMA {l} > SMA {l}':34s} {show(book(vwma(l) > sma(l)))}")
    x = sma(50) > sma(200)
    print(f"  {'SMA 50/200':34s} {show(book(x))}")
    print(f"  {'SMA 50/200 and VPCI 10/50 > 0':34s} {show(book(x & (vpci(10, 50) > 0)))}")
    print(f"  {'SMA 50/200 or VPCI 10/50 > 0':34s} {show(book(x | (vpci(10, 50) > 0)))}")
