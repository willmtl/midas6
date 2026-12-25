# STH SOPR multiple (30DMA / 365DMA) as a standalone BTC strategy. Real BGeometrics STH-SOPR (2022-12+) and a 2014+ proxy.
exec(open("test_f.py").read().split("\nR = {")[0])
s = bg('sth-sopr'); mult = s.rolling(30).mean() / s.rolling(365, min_periods=300).mean()
px = P.reindex(idx); prox = px / px.rolling(155).mean()            # STH SOPR proxy: price vs short-term holders' cost (155d avg)
pm = prox.rolling(30).mean() / prox.rolling(365).mean()
both = pd.concat([mult, pm], axis=1).dropna(); print(f"real multiple from {mult.first_valid_index().date()}; corr real vs proxy multiple {both.corr().iloc[0, 1]:.2f} ({len(both)} days)")
def latch(on, off):
    z = pd.Series(np.nan, idx); z[on.fillna(False)] = 1; z[off.fillna(False)] = 0; return z.ffill().fillna(0).astype(bool)
def rules(m):
    return {'multiple > 1': m > 1, 'multiple crosses up through 1, hold until it drops below 0.97': latch((m > 1) & (m.shift(1) <= 1), m < .97),
            'multiple rising (vs 7d ago)': m > m.shift(7), 'multiple > 1 AND rising': (m > 1) & (m > m.shift(7)),
            'buy below 0.95 (fear), sell above 1.05': latch(m < .95, m > 1.05), 'multiple < 1 (contrarian)': m < 1}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001, pos
def st(x):
    e = (1 + x).cumprod(); return f"{100 * (e.iloc[-1] ** (365 / len(x)) - 1):5.0f}%/{x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else 0:5.2f}/{100 * (e / e.cummax() - 1).min():4.0f}%"
print('\nREAL STH-SOPR multiple (2023-10 .. 2026-12)        2024             2025-26            all     in mkt')
print(f"  {'buy and hold':52s}{st(r['2024':'2024'])}  {st(r['2025':])}  {st(r['2023-10-18':])}")
print(f"  {'saved sleeve':52s}{st(strat(SAVED)[0]['2024':'2024'])}  {st(strat(SAVED)[0]['2025':])}  {st(strat(SAVED)[0]['2023-10-18':])}")
for n, g in rules(mult).items():
    x, pos = strat(g); print(f"  {n:52s}{st(x['2024':'2024'])}  {st(x['2025':])}  {st(x['2023-10-18':])}   {pos['2023-10-18':].mean():.0%}")
print('\nPROXY multiple (price / 155d avg), CAGR/Sharpe/DD   2014-17            2018-21            2022-23            2024+      in mkt   corr w/ saved')
PER = [('2014', '2017'), ('2018', '2021'), ('2022', '2023'), ('2024', '2026')]
print(f"  {'buy and hold':52s}" + ' '.join(st(r[a:b]) for a, b in PER))
xs = strat(SAVED)[0]; print(f"  {'saved sleeve':52s}" + ' '.join(st(xs[a:b]) for a, b in PER))
for n, g in rules(pm).items():
    x, pos = strat(g); print(f"  {n:52s}" + ' '.join(st(x[a:b]) for a, b in PER) + f"   {pos['2014':].mean():.0%}   {x['2014':].corr(xs['2014':]):.2f}")
print(f"\nnow: real multiple {mult.dropna().iloc[-1]:.3f}, proxy {pm.dropna().iloc[-1]:.3f}")
