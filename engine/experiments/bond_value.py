# "Buy bonds while they are cheap": hold a 10y Treasury when yields are high vs their own history, else T-bills.
# 10y total return is synthesized from FRED DGS10 (1962+): carry + par-bond duration/convexity on the yield change.
# Run: deck-stack exec backend -- python engine/experiments/bond_value.py > engine/reports/bond_value.txt
import numpy as np, pandas as pd

rd = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', parse_dates=['observation_date'], index_col=0).iloc[:, 0].apply(pd.to_numeric, errors='coerce')
y = rd('DGS10').dropna() / 100
bill = rd('DTB3').reindex(y.index).ffill() / 100
cpi = rd('CPIAUCSL')

# par bond, semiannual coupon = yield, 10y: modified duration and convexity at the prior day's yield
def dur_cvx(r, n=20):
    t = np.arange(1, n + 1) / 2; c = r / 2; df = (1 + r / 2) ** -(2 * t)
    cf = np.full(n, c); cf[-1] += 1
    p = (cf * df).sum(); d = (t * cf * df).sum() / p / (1 + r / 2)
    cv = (t * (t + 0.5) * cf * df).sum() / p / (1 + r / 2) ** 2
    return d, cv
dc = np.array([dur_cvx(r) for r in y.shift(1).bfill()])
dy = y.diff().fillna(0)
gap = y.index.to_series().diff().dt.days.fillna(1).values
r10 = y.shift(1).bfill() * gap / 365 - dc[:, 0] * dy + 0.5 * dc[:, 1] * dy ** 2
rb = bill.shift(1).bfill() * gap / 365
ex = r10 - rb                                     # daily excess return of the 10y over T-bills

# check the synthetic series against IEF price moves (IEF ~7-10y, so correlation not level)
try:
    import glob
    ief = pd.read_parquet(sorted(glob.glob('engine/.cache/bars/IEF_2007*'))[0])['adj_close'].pct_change()
    j = pd.concat([ief, r10], axis=1).dropna()
    print(f'synthetic 10y vs IEF daily price return corr {j.corr().iloc[0, 1]:.3f} (n {len(j)})')
except Exception as e:
    print('IEF check skipped:', e)

# monthly signals, known at month end (CPI lagged one month for the release)
m = y.resample('ME').last()
infl = (cpi / cpi.shift(12) - 1).resample('ME').last().shift(1).reindex(m.index).ffill()
sig = pd.DataFrame({
    'level_vs_5y': m - m.rolling(60).mean(),              # cheap vs recent history
    'real_expost': m - infl,                                # 10y minus trailing CPI inflation
    'term_spread': m - bill.resample('ME').last(),          # 10y minus 3m bill (carry)
    'real_vs_10y': (m - infl) - (m - infl).rolling(120).mean(),
})
mex = (1 + ex).resample('ME').prod() - 1
fwd12 = (1 + mex).rolling(12).apply(np.prod, raw=True).shift(-12) - 1
IS, OOS = slice('1962', '1999'), slice('2000', '2026')

def tail_table(s, name):
    d = pd.concat([s, fwd12], axis=1, keys=['s', 'f']).dropna()
    for lab, per in (('IS 1962-99', IS), ('OOS 2000-26', OOS)):
        p = d.loc[per]
        if len(p) < 50: continue
        q = pd.qcut(p.s.rank(method='first'), 5, labels=False)
        rows = []
        for k in range(5):
            f = p.f[q == k]
            rows.append(f'Q{k+1} med {f.median()*100:+5.1f} win {(f>0).mean()*100:3.0f}%')
        print(f'  {name:12s} {lab}: ' + ' | '.join(rows))

print('\nForward 12m excess return of the 10y over T-bills (%), by signal quintile (Q5 = cheapest), monthly obs, overlapping:')
for c in sig: tail_table(sig[c], c)

def stats(r, label):
    r = r.dropna(); a = (1 + r).prod() ** (12 / len(r)) - 1
    x = r - mrb.reindex(r.index); s = x.mean() / x.std() * np.sqrt(12) if x.std() > 0 else np.nan   # Sharpe on excess over bills
    eq = (1 + r).cumprod(); dd = (eq / eq.cummax() - 1).min()
    srt = np.sort(r.values)[::-1]; ex_top = (1 + srt[6:]).prod() ** (12 / len(r)) - 1   # drop the 6 best months
    return f'{label:30s} CAGR {a*100:5.2f} Sharpe {s:5.2f} maxDD {dd*100:6.1f} CAGR ex-6-best {ex_top*100:5.2f}'

mr10 = (1 + r10).resample('ME').prod() - 1; mrb = (1 + rb).resample('ME').prod() - 1
print('\nSwitch: hold 10y next month when signal is in its top 40% of the trailing 10y (point in time), else T-bills.')
for lab, per in (('IS 1962-99', IS), ('OOS 2000-26', OOS), ('2010-26', slice('2010', '2026'))):
    print(lab)
    print('  ' + stats(mr10.loc[per], 'always 10y'))
    print('  ' + stats(mrb.loc[per], 'always T-bills'))
    print('  ' + stats((0.5 * mr10 + 0.5 * mrb).loc[per], 'always 50/50 10y/bills'))
    for c in sig:
        pct = sig[c].rolling(120, min_periods=60).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
        on = (pct >= 0.6).shift(1).reindex(mr10.index).fillna(False)
        sw = mr10.where(on, mrb)
        print('  ' + stats(sw.loc[per], f'{c} switch (on {on.loc[per].mean()*100:.0f}%)'))

print('\nCalendar-year excess return of the 10y over bills, years after the 10y ended the prior year >= 1pp above its 5y mean:')
yy = sig['level_vs_5y'].resample('YE').last(); yr = (1 + mex).resample('YE').prod() - 1
hit = yy[yy >= 0.01].index
for d in hit:
    n = d + pd.offsets.YearEnd(1)
    if n in yr.index: print(f'  {n.year}: signal {yy[d]*100:+.2f}pp -> next-year excess {yr[n]*100:+.1f}%')

now = sig.iloc[-1]
print('\nNow (month-end', sig.index[-1].date(), '):', ', '.join(f'{k} {v*100:+.2f}pp' for k, v in now.items()))
for c in sig:
    h = sig[c].dropna(); print(f'  {c}: percentile vs trailing 10y {(h.iloc[-121:-1] < h.iloc[-1]).mean()*100:.0f}, vs all since {h.index[0].year} {(h < h.iloc[-1]).mean()*100:.0f}')
