"""New idea 97 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Daily Treasury Statement defense vendor payments,
20-session sum year over year -> ITA forward 20 / 60 sessions.
Series (DTS withdrawals): 'Defense Vendor Payments (EFT)' 2005-10 .. 2023-09; from 2023-10 the DTS split defense into new
lines, the closest being 'Dept of Defense (DoD) - misc' (different scope), so y/y is computed within each series only
(the new one has y/y from 2024-10). Known the next session (DTS publishes at 16:00 the following business day: lag 1
session after the record date, then trade at that close).
Sampled every 20th session (non-overlapping 20-session forwards). Signal buckets: top / bottom third by the 2006-2019 cut.
Forward: ITA, ITA - SPY. Per half (<2020, 2020-23, 2024+)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
USE_EOD = True
D = pd.read_parquet('engine/.cache/treasury/dts_deposits_withdrawals.parquet')
D['record_date'] = pd.to_datetime(D.record_date); D['v'] = pd.to_numeric(D.transaction_today_amt, errors='coerce')
D = D[D.transaction_type == 'Withdrawals']


def yoy(cat):
    s = D[D.transaction_catg == cat].groupby('record_date').v.sum().sort_index()
    s20 = s.rolling(20).sum()
    prev = s20.reindex(s20.index - pd.Timedelta(days=364), method='nearest', tolerance=pd.Timedelta(days=5)).to_numpy()
    out = pd.Series(s20.to_numpy() / prev - 1, index=s20.index)
    return out[out.index >= s.index[0] + pd.Timedelta(days=380)].dropna()


y = pd.concat([yoy('Defense Vendor Payments (EFT)'), yoy('Dept of Defense (DoD) - misc')]).sort_index()
y = y[~y.index.duplicated()]
print(f"y/y series: {len(y)} days {y.index[0].date()} .. {y.index[-1].date()}; gap 2023-10 .. 2024-10 (series change)")
spy, ita = pxc('SPY'), pxc('ITA'); cal = ita.index
sig = y.reindex(cal, method='ffill', limit=3).shift(1)            # known one session after the record date
F = {}
for h in (20, 60):
    F[f'r{h}'] = ita.shift(-h) / ita - 1; F[f'x{h}'] = F[f'r{h}'] - (spy.reindex(cal).shift(-h) / spy.reindex(cal) - 1)
E = pd.DataFrame(F); E['s'] = sig; E = E.dropna(subset=['s']).iloc[::20]; E['d'] = E.index
lo, hi = E.loc[E.d < '2020', 's'].quantile([1 / 3, 2 / 3])
print(f"2006-19 tercile cuts: {lo:+.1%} / {hi:+.1%}")
for c in ('r20', 'x20', 'r60', 'x60'):
    for nm, a, b in (('<2020', '2000', '2020'), ('2020-23', '2020', '2024'), ('2024+', '2024', '2030')):
        e = E[(E.d >= a) & (E.d < b)]
        print(f"  {c} {nm:7s} | " + ann('top third', e.loc[e.s >= hi, c]) + " | " + ann('bottom third', e.loc[e.s <= lo, c])
              + f" | all med {e[c].median():+.2%}")
for nm, a, b in (('<2020', '2000', '2020'), ('2020+', '2020', '2030')):
    e = E[(E.d >= a) & (E.d < b)]
    print(f"  rank corr signal vs x20 {nm}: {e[['s', 'x20']].corr('spearman').iloc[0, 1]:+.2f}; vs x60 {e[['s', 'x60']].corr('spearman').iloc[0, 1]:+.2f} (n {len(e)})")
