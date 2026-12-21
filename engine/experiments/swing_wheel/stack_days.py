import pandas as pd
S = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
r = S.pct_change().dropna()
print('daily vol %.1f%%, mean %.3f%%' % (r.std()*252**.5*100, r.mean()*100))
q = r.abs().sort_values(ascending=False)
for k in (10, 25, 50): print(f'top {k} |days| share of variance: {(r[q.index[:k]]**2).sum()/(r**2).sum()*100:.0f}%')
print('worst 12 days:', ' '.join(f'{d:%Y-%m-%d} {v*100:.1f}' for d, v in r.nsmallest(12).items()))
print('best 8 days:', ' '.join(f'{d:%Y-%m-%d} {v*100:.1f}' for d, v in r.nlargest(8).items()))
m = (1 + r).resample('ME').prod() - 1; print('months <0: %d of %d, worst %s' % ((m < 0).sum(), len(m), ' '.join(f'{d:%Y-%m} {v*100:.1f}' for d, v in m.nsmallest(6).items())))
print('Sharpe without top-10 worst days: %.2f' % (r.drop(r.nsmallest(10).index).mean() / r.drop(r.nsmallest(10).index).std() * 252**.5))
