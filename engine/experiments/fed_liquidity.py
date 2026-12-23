"""Fed net liquidity and money growth vs the Nasdaq (popular macro claim "net liquidity drives stocks": WALCL - TGA -
reverse repo; older version Sprinkel 1964 / Homa & Jaffee 1971, money growth leads stock prices, later refuted by Rozeff
1974 as already priced). FRED WALCL (Wed, $M), WTREGEN (Wed, $M), RRPONTSYD (daily, $B), M2SL (monthly, published ~1
month late so lagged 1 extra month), Nasdaq Composite NASDAQCOM. Slope t of next Nasdaq returns on the 4/13-week log
change of net liquidity (weekly, Thu close -> known Wed level) and on M2 YoY growth (monthly); books long when the signal
is above its expanding median, else cash, vs buy-and-hold. CAGR / Sharpe / DD per period.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/fed_liquidity.py"""
import numpy as np
import pandas as pd


def tstat(x, y):   # same as epu_timing.py (importing it runs that study)
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


f = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
nq = f('NASDAQCOM')


def run(sig, px, per, ann, hs, lab):
    print(f"\n{lab}  slope t (h > 1 windows overlap: t / sqrt(h), rough) [" + ' | '.join(p for p, _, _ in per) + "]  books CAGR Sharpe DD")
    for n, s in sig.items():
        for h in hs:
            d = pd.DataFrame({'x': s, 'y': px.shift(-h) / px - 1}).dropna()
            print(f"  {n:28s} next {h:2d} " + ' | '.join(f"{tstat(d.x[a:b], d.y[a:b]) / h ** .5:+.1f}" for _, a, b in per))
    y = px.pct_change().shift(-1)

    def show(z):
        eq = (1 + z).cumprod()
        return f"{(eq.iloc[-1] ** (ann / len(z)) - 1) * 100:+5.1f}% {z.mean() / z.std() * ann ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"
    first = max(s.dropna().index[60] for s in sig.values())   # one common start for the benchmark and every book
    print(f"  {'buy-and-hold':34s} " + ' | '.join(show(y[first:].dropna()[a:b]) for _, a, b in per))
    for n, s in sig.items():
        hi = s > s.expanding(52 if ann == 52 else 36).median()
        for bl, m in (('top half', hi), ('bottom half', ~hi & s.notna())):
            z = y.where(m, 0)[first:].dropna()
            print(f"  {n + ' ' + bl:34s} " + ' | '.join(show(z[a:b]) for _, a, b in per))


wk = nq.resample('W-THU').last()
rrp = f('RRPONTSYD').resample('W-WED').last().reindex(f('WALCL').index).fillna(0) * 1000
liq = np.log((f('WALCL') - f('WTREGEN') - rrp).dropna())
liq.index = liq.index + pd.Timedelta(days=2)   # Wed level released Thu 16:30, after the Thu close: first usable at the next W-THU bar
liq = liq.reindex(wk.index, method='ffill')
run({'net liq 4w change': liq.diff(4), 'net liq 13w change': liq.diff(13), 'WALCL 13w change': np.log(f('WALCL')).diff(13).pipe(lambda s: s.set_axis(s.index + pd.Timedelta(days=2))).reindex(wk.index, method='ffill')},
    wk, (('2003-2012', '2003', '2012'), ('2013-2019', '2013', '2019'), ('2020+', '2020', '2030'), ('all', '2003', '2030')), 52, (1, 4, 13), 'weekly')
mo = nq.resample('ME').last()
m2 = f('M2SL'); m2.index = m2.index + pd.offsets.MonthEnd(2)   # month t level (dated the 1st) known end of t+1
m2 = m2.reindex(mo.index)
run({'M2 YoY growth': np.log(m2).diff(12), 'M2 3m growth': np.log(m2).diff(3), 'M2 growth minus 3y mean': np.log(m2).diff(12) - np.log(m2).diff(12).rolling(36).mean()},
    mo, (('1972-1994', '1972', '1994'), ('1995-2009', '1995', '2009'), ('2010+', '2010', '2030'), ('all', '1972', '2030')), 12, (1, 3, 12), 'monthly')
