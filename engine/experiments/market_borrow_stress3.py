"""Trade-level test of market_borrow_stress2's best cell: buy IWM / QQQ at the next open when the hard-to-borrow share
z-score is above its IS 80th percentile AND the ETF's past 20-session return is below its IS 33rd percentile; hold h
sessions to the close; no overlapping trades; 2 bp a side. Control: the same rule without the borrow condition (dip alone),
and the borrow condition alone. Cuts fixed on IS (<= 2023). Every trade listed.
  deck-stack exec backend -- python -W ignore -m engine.experiments.market_borrow_stress3"""
import pandas as pd
S = pd.read_csv('engine/reports/market_borrow_stress_rows.csv', index_col=0, parse_dates=True)
z = ((S.htb - S.htb.rolling(252, 120).mean().shift(1)) / S.htb.rolling(252, 120).std().shift(1)).dropna()
IS = z.index < '2024-01-01'
P = pd.DataFrame({d: pd.read_parquet(f'engine/.cache/grouped/{d:%Y-%m-%d}.parquet', columns=['ticker', 'open', 'close'])
                  .set_index('ticker').loc[['QQQ', 'IWM']].stack() for d in z.index}).T

def trades(sig, O, C, h):
    out, i, idx = [], 0, list(z.index)
    while i < len(idx) - h - 1:
        if sig.iloc[i]:
            out.append((idx[i], C.iloc[i + h] / O.iloc[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series(dict(out), dtype=float)
def st(r):
    if len(r) < 3: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):3d} med {r.median() * 100:+5.2f} win {(r > 0).mean():4.0%} ex-best {r.sort_values().iloc[:-top].median() * 100:+5.2f} '
            f'worst {r.min() * 100:+5.1f} | IS n {(r.index < "2024").sum()} {r[r.index < "2024"].median() * 100:+5.2f} OOS n {(r.index >= "2024").sum()} {r[r.index >= "2024"].median() * 100:+5.2f}')
out = []
for etf in ('IWM', 'QQQ'):
    O, C = P[(etf, 'open')], P[(etf, 'close')]
    past = C / C.shift(20) - 1
    dip = past < past[IS].quantile(1 / 3); hot = z > z[IS].quantile(.8)
    for h in (10, 20, 40):
        out.append(f'\n{etf}, hold {h} sessions:')
        for name, sig in [('dip + borrow stress', dip & hot), ('dip alone', dip), ('borrow stress alone', hot), ('every day (buy and hold blocks)', z == z)]:
            r = trades(sig, O, C, h)
            out.append(f'  {name:32s} {st(r)}')
            if name == 'dip + borrow stress' and h == 20:
                out.append('    trades: ' + ', '.join(f'{d:%Y-%m-%d} {x * 100:+.1f}' for d, x in r.items()))
print('\n'.join(out)); open('engine/reports/market_borrow_stress3.txt', 'w').write('\n'.join(out) + '\n')
