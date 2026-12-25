"""Long side of fee_shock_short: the high-fee names went UP after the fee first reached F (shorting them lost). Long at the
next open after the fee date, cover at the close h sessions later, 20 bp a side, no borrow. Excess = minus IWM same window
(reported, not traded: the book is long only). Reads engine/reports/fee_shock_short_rows.csv. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- python -W ignore -m engine.experiments.fee_shock_long"""
import pandas as pd
R = pd.read_csv('engine/reports/fee_shock_short_rows.csv', parse_dates=['d'])
for h in (5, 10, 20, 40): R[f'x{h}'] = R[f'long{h}'] - R[f'iwm{h}']

def st(r):
    r = r.dropna()
    if len(r) < 5: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):4d} med {r.median() * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% {r.sort_values().iloc[:-top].mean() * 100:+6.1f} '
            f'p5 {r.quantile(.05) * 100:+6.1f} worst {r.min() * 100:+5.0f}')
def block(name, S, col):
    return [f'{name:40s} all {st(S[col])}', f'{"":40s} IS  {st(S[col][~S.oos])}', f'{"":40s} OOS {st(S[col][S.oos])}']
out = ['long after the fee first reaches F (shortable, 30 days below before); % of entry, 20 bp a side; x = minus IWM']
for F in (50, 100, 200):
    for lo in (10, 5):
        S = R[(R.F == F) & (R.px >= lo)]
        out.append(f'\nfee >= {F}%, price >= ${lo}:')
        for h in (5, 10, 20, 40): out += block(f'  {h} sessions long', S, f'long{h}')
        out += block('  20 sessions minus IWM', S, 'x20')
        if lo == 10:
            out += block('  20 long, not on the Reg SHO list', S[S.regsho == False], 'long20')
            out.append('  by year (20 long): ' + ', '.join(f'{y} {len(x)}:{x.median() * 100:+.1f}' for y, x in S.groupby(S.d.dt.year).long20))
            out.append('  by price (20 long): ' + ', '.join(f'{b} {len(x)}:{x.median() * 100:+.1f}' for b, x in S.groupby(pd.cut(S.px, [10, 20, 50, 1e9]), observed=True).long20))
print('\n'.join(out)); open('engine/reports/fee_shock_long.txt', 'w').write('\n'.join(out) + '\n')
