"""New idea 98 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26: Daily Treasury Statement customs receipts (tariff
revenue) jump -> importers / XRT vs domestic retail. Series (DTS deposits), spliced: 'Customs and Certain Excise Taxes'
(2005-10 .. 2020-05), 'DHS - Customs and Certain Excise Taxes' (2020-05 .. 2025-11), 'DHS - Customs Duties, Taxes, and
Fees' (2025-11 ->). Signal: 20-session sum y/y, known one session after the record date. Sampled every 20th session.
Forward 20 sessions: XRT - SPY (retail, import-heavy), plus XLY - SPY. Top / bottom third by the 2006-2019 cut, and a
jump definition (y/y above +25%). Per half (<2020, 2020-23, 2024+)."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
import puts as P
exec(open('engine/experiments/ideas100b/evh.py').read())
USE_EOD = True
D = pd.read_parquet('engine/.cache/treasury/dts_deposits_withdrawals.parquet')
D['record_date'] = pd.to_datetime(D.record_date); D['v'] = pd.to_numeric(D.transaction_today_amt, errors='coerce')
C = ['Customs and Certain Excise Taxes', 'DHS - Customs and Certain Excise Taxes', 'DHS - Customs Duties, Taxes, and Fees']
s = D[(D.transaction_type == 'Deposits') & D.transaction_catg.isin(C)].groupby('record_date').v.sum().sort_index()
s20 = s.rolling(20).sum()
prev = s20.reindex(s20.index - pd.Timedelta(days=364), method='nearest', tolerance=pd.Timedelta(days=5)).to_numpy()
y = pd.Series(s20.to_numpy() / prev - 1, index=s20.index).dropna()
print(f"customs y/y: {len(y)} days {y.index[0].date()} .. {y.index[-1].date()}")
print("  y/y at each year end:", {yr: f"{v:+.0%}" for yr, v in y.groupby(y.index.year).last().items()})
spy = pxc('SPY'); cal = spy.index
sig = y.reindex(cal, method='ffill', limit=3).shift(1)
F = {}
for tk in ('XRT', 'XLY'):
    p = pxc(tk)
    if p is None: continue
    p = p.reindex(cal); F[tk] = (p.shift(-20) / p - 1) - (spy.shift(-20) / spy - 1)
E = pd.DataFrame(F); E['s'] = sig; E = E.dropna(subset=['s']).iloc[::20]; E['d'] = E.index
lo, hi = E.loc[E.d < '2020', 's'].quantile([1 / 3, 2 / 3])
print(f"2006-19 tercile cuts: {lo:+.1%} / {hi:+.1%}")
for c in F:
    for nm, a, b in (('<2020', '2000', '2020'), ('2020-23', '2020', '2024'), ('2024+', '2024', '2030')):
        e = E[(E.d >= a) & (E.d < b)]
        print(f"  {c}-SPY 20d {nm:7s} | " + ann('top third', e.loc[e.s >= hi, c]) + " | " + ann('bottom third', e.loc[e.s <= lo, c])
              + " | " + ann('jump >+25%', e.loc[e.s > .25, c]) + f" | all med {e[c].median():+.2%}")
    for nm, a, b in (('<2020', '2000', '2020'), ('2020+', '2020', '2030')):
        e = E[(E.d >= a) & (E.d < b)]
        print(f"  rank corr signal vs {c}-SPY {nm}: {e[['s', c]].corr('spearman').iloc[0, 1]:+.2f} (n {len(e)})")
