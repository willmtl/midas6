"""Does dip + borrow stress add to the wheel stack (wheel_final_equity.csv, 2020-03+)? (a) wheel return in the 20 sessions
after each signal vs all 20-session windows; (b) overlay: on signal, add k x capital of IWM or QQQ (next open -> close
20 sessions later, 2 bp a side, financed at 0), no overlap; wheel alone vs wheel + overlay: CAGR, Sharpe, max drawdown,
per year. Signal and cuts as market_borrow_stress3 (IS <= 2023).
  deck-stack exec backend -- python -W ignore -m engine.experiments.market_borrow_stress5"""
import numpy as np, pandas as pd
S = pd.read_csv('engine/reports/market_borrow_stress_rows.csv', index_col=0, parse_dates=True)
z = ((S.htb - S.htb.rolling(252, 120).mean().shift(1)) / S.htb.rolling(252, 120).std().shift(1)).dropna()
IS = z.index < '2024-01-01'; hot = z > z[IS].quantile(.8)
W = pd.read_csv('engine/reports/wheel_final_equity.csv', index_col=0, parse_dates=True).wheel
idx = W.index.intersection(z.index); W = W[idx]; wr = W.pct_change().fillna(0)
P = pd.DataFrame({d: pd.read_parquet(f'engine/.cache/grouped/{d:%Y-%m-%d}.parquet', columns=['ticker', 'open', 'close'])
                  .set_index('ticker').loc[['QQQ', 'IWM']].stack() for d in z.index}).T
def stats(r):
    eq = (1 + r).cumprod(); yrs = len(r) / 252
    return f'CAGR {eq.iloc[-1] ** (1 / yrs) - 1:+6.1%} Sharpe {r.mean() / r.std() * 252 ** .5:4.2f} maxDD {(eq / eq.cummax() - 1).min():6.1%}'
out = []
for etf in ('IWM', 'QQQ'):
    O, C = P[(etf, 'open')], P[(etf, 'close')]
    past = C / C.shift(20) - 1; sig = (past < past[IS].quantile(1 / 3)) & hot
    sig = sig.reindex(idx).fillna(False).values
    pos = np.zeros(len(idx)); starts, i = [], 0  # pos[t] = ETF exposure earning return of day t
    while i < len(idx) - 21:
        if sig[i]: starts.append(i); pos[i + 1:i + 21] = 1; i += 21
        else: i += 1
    Ox, Cx = O.reindex(idx).values, C.reindex(idx).values
    er = np.zeros(len(idx))
    for s in starts:  # day s+1: open -> close; days s+2..s+20: close -> close
        er[s + 1] = Cx[s + 1] / Ox[s + 1] - 1 - .0002
        er[s + 2:s + 21] = Cx[s + 2:s + 21] / Cx[s + 1:s + 20] - 1
        er[s + 20] -= .0002
    w20 = W.shift(-20) / W - 1
    fw = pd.Series([w20.iloc[s + 1] if s + 1 < len(idx) else np.nan for s in starts], index=idx[starts])
    out.append(f'\n{etf}: {len(starts)} signals since {idx[0]:%Y-%m}: ' + ', '.join(f'{d:%Y-%m-%d}' for d in idx[starts]))
    out.append(f'  wheel next 20 sessions after signal: median {fw.median():+.2%} (n {len(fw.dropna())}) vs all windows {w20.median():+.2%}')
    out.append(f'  wheel alone            {stats(wr)}')
    for k in (.25, .5, 1.0):
        r = pd.Series(wr.values + k * er, index=idx)
        out.append(f'  wheel + {k:4.2f}x {etf}       {stats(r)} | 2024+ {stats(r[idx >= "2024"])}')
    out.append(f'  wheel alone 2024+                                                   | 2024+ {stats(wr[idx >= "2024"])}')
    yr = pd.DataFrame({'wheel': wr, 'add': .5 * er}, index=idx).groupby(idx.year).sum()
    out.append('  per year, overlay 0.5x adds (simple sum of daily returns): ' + ', '.join(f'{y} {a:+.1%}' for y, a in yr['add'].items()))
print('\n'.join(out)); open('engine/reports/market_borrow_stress5.txt', 'w').write('\n'.join(out) + '\n')
