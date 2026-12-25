"""Buyback authorization lead (buyback_authsize.md: authorization >= 5% of market cap, market cap >= $1B, day-after open ->
close) split by the IBKR borrow fee (IBorrowDesk, last value on or before the filing date). Does a high fee (crowded short)
help or hurt the day-after drift?
  deck-stack exec backend -- python -W ignore -m engine.experiments.buyback_authsize_fee"""
import pandas as pd
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed', 'fd'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).sort_values('filed')
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee'], filters=[('ticker', 'in', list(E.ticker.unique()))])
B['ticker'] = B.ticker.astype(str)
B = B.groupby(['ticker', 'date']).fee.max().reset_index().sort_values('date')
E = pd.merge_asof(E, B, left_on='filed', right_on='date', by='ticker', tolerance=pd.Timedelta(days=7))
E['oos'] = E.filed >= '2024-01-01'
def st(r):
    r = r.dropna()
    if len(r) < 5: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return f'n {len(r):4d} med {r.median() * 100:+5.2f} win {(r > 0).mean():4.0%} ex-top5% {r.sort_values().iloc[:-top].mean() * 100:+5.2f}'
out = [f'events {len(E)}, fee known {E.fee.notna().sum()}; fee quantiles 50/90/99%: {E.fee.quantile([.5, .9, .99]).round(2).tolist()}']
for name, m in [('fee < 1%', E.fee < 1), ('fee 1-5%', E.fee.between(1, 5)), ('fee >= 5%', E.fee > 5), ('fee unknown', E.fee.isna())]:
    out += [f'{name:12s} all {st(E.oc[m])}', f'{"":12s} IS  {st(E.oc[m & ~E.oos])}', f'{"":12s} OOS {st(E.oc[m & E.oos])}']
print('\n'.join(out)); open('engine/reports/buyback_authsize_fee.txt', 'w').write('\n'.join(out) + '\n')
