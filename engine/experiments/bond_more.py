"""Bonds while they are cheap, part 2 (2026-12-26; part 1 = bond_value.py on a synthetic 10y from DGS10).
A. Real ETF total returns (split-adjusted close + dividends on the ex-date): TLT, IEF (Treasuries), TIP (inflation-linked),
   LQD (investment-grade corporate), HYG (high yield). Point-in-time monthly switch: hold the ETF next month when its "cheap"
   signal is in the top 40% of its trailing 10 years, else T-bills. Signals (month-end, FRED csv):
   TLT/IEF term spread DGS10 - DTB3; TIP real yield DFII10; LQD BAA10Y (Baa minus 10y); HYG also BAA10Y (shortcut: FRED's HY OAS free history is only 3 years; use ICE HY OAS if bought).
   Splits: IS <= 2014, OOS 2015+. Medians of 12m forward excess by signal tercile (trailing-10y percentile, no look-ahead).
B. Main strategy (mix_sweep, IS Sharpe >= 3.1 row) with a bond sleeve added as an overlay (weight x activity, the stack holds
   the rest), always-on and gated by the same cheap signal (known the day before). Refit with mix_sweep's objective.
  deck-stack exec backend -- python engine/experiments/bond_more.py"""
exec(open('engine/experiments/ideas100b/mixh.py').read())
sys.path.insert(0, 'engine/experiments')
from income_etfs import total_return

fr = lambda s: fredc(s, 1)
SIG = {'TLT': fr('DGS10') - fr('DTB3').reindex(fr('DGS10').index).ffill(), 'IEF': None, 'TIP': fr('DFII10'),
       'LQD': fr('BAA10Y'), 'HYG': fr('BAA10Y')}
SIG['IEF'] = SIG['TLT']
pct = {k: v.resample('ME').last().rolling(120, min_periods=60).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
       for k, v in SIG.items()}
bm = (fr('DTB3') / 100 / 12).resample('ME').last()                       # monthly bill return, rate at month-end

def stats(r, b, lab):
    r = r.dropna(); b = b.reindex(r.index); x = r - b
    a = (1 + r).prod() ** (12 / len(r)) - 1; eq = (1 + r).cumprod(); dd = (eq / eq.cummax() - 1).min()
    ex = (1 + np.sort(r.values)[:-6]).prod() ** (12 / len(r)) - 1
    sh = x.mean() / x.std() * 12 ** .5 if x.std() > 0 else np.nan
    return f'    {lab:24s} CAGR {a*100:5.2f} Sharpe(xs) {sh:5.2f} maxDD {dd*100:6.1f} CAGR ex-6-best {ex*100:5.2f}'

print('A. ETF total returns, switch = hold when cheap signal >= 60th pct of trailing 10y, else bills')
TRd = {}
for tk in SIG:
    tr = total_return(tk, '2003-01-01')[0]; TRd[tk] = tr.pct_change().fillna(0)
    m = tr.resample('ME').last().pct_change().dropna(); b = bm.reindex(m.index).ffill()
    on = (pct[tk].reindex(m.index, method='ffill') >= .6).shift(1).fillna(False)
    print(f'  {tk} {m.index[0].date()}..{m.index[-1].date()}, now pct {pct[tk].dropna().iloc[-1]*100:.0f} '
          f'(signal {SIG[tk].iloc[-1]:.2f}, {SIG[tk].index[-1].date()})')
    f12 = ((1 + m).rolling(12).apply(np.prod, raw=True) - (1 + b).rolling(12).apply(np.prod, raw=True)).shift(-12)
    p = pct[tk].reindex(m.index, method='ffill')
    for lab, per in (('IS <=2014', slice(None, '2014')), ('OOS 2015+', slice('2015', None))):
        t = [f12.loc[per][(p.loc[per] >= lo) & (p.loc[per] < hi)] for lo, hi in ((0, 1/3), (1/3, 2/3), (2/3, 1.01))]
        print(f'   {lab}: fwd 12m excess by pct tercile (cheap last): ' + ' | '.join(
            f'med {x.median()*100:+5.1f} win {(x > 0).mean()*100:3.0f}% n{len(x)}' for x in t))
        print(stats(m.loc[per], b, 'always hold'))
        print(stats(m.where(on, b).loc[per], b, f'switch (on {on.loc[per].mean()*100:.0f}%)'))
        print(stats(b.loc[per], b, 'bills'))

print('\nB. Main strategy + bond sleeve (overlay, refit; 2020-04+)')
w0 = main()
for tk in SIG:
    r = TRd[tk].reindex(ix).fillna(0)
    g = pv((pct[tk] >= .6).astype(float).reindex(ix.union(pct[tk].index)).ffill().reindex(ix))
    print(f'  {tk}: corr to stack {np.corrcoef(r, S.G)[0, 1]:+.2f}, cheap-gate on {g.mean():.0%} of days')
    overlay(f'+{tk} always', {tk: (r, pd.Series(1.0, ix))})
    overlay(f'+{tk} when cheap', {tk: (r, g)})
