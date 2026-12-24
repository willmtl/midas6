import pandas as pd
from engine import data
from engine.experiments.short_leg_carry import STRUCTS, stats
pd.set_option('display.width', 250, 'display.max_rows', 500)
out = []
for tk in ('SPY', 'QQQ'):
    df = pd.read_pickle(data.ROOT / f'short_leg_carry_{tk}.pkl'); d = df.d.astype(str)
    for name in STRUCTS:
        for win in ('on 1555-0945', 'on 1550-0945', 'on 1555-1000', 'on 1555-1555', 'day 0945-1555'):
            c = f'{name}|{win}|'
            if c + 'exe' not in df: continue
            cols = {'sell exe': df[c + 'exe'], 'sell mid': df[c + 'mid'], 'sell hedged': df[c + 'hedged']}
            if win.startswith('day'):
                cols['BUY exe'] = df[c + 'exe'] - 2 * df[c + 'mid']; cols['BUY hedged'] = -(df[c + 'hedged'] - df[c + 'exe']) + cols['BUY exe'] - (df[c + 'hedged'] - df[c + 'exe']).abs() * 0
            for k, s in cols.items():
                st = stats(s, d)
                if st: out.append(dict(tk=tk, struct=name, window=win, kind=k, prem=df[c + 'prem'].mean()) | st)
r = pd.DataFrame(out)
r.to_csv(data.ROOT / 'short_leg_carry.csv', index=False)
c = ['tk', 'struct', 'window', 'kind', 'prem', 'n', 'mean', 't', 'win', 'q05', 'q50', 'worst', 'trim', 'sh', 'is_m', 'oos_m', 'oos_t']
print(r[r.kind.isin(['sell exe', 'sell mid']) & r.window.str.startswith('on 1555-0945')][c].round(2).to_string(index=False))
print('\nexecutable, both halves > 0, trim > 0:')
g = r[r.kind.isin(['sell exe', 'sell hedged', 'BUY exe', 'BUY hedged']) & (r.is_m > 0) & (r.oos_m > 0) & (r.trim > 0)].sort_values('sh', ascending=False)
print(g[c].round(2).to_string(index=False))
print('\nintraday rows:'); print(r[r.window.str.startswith('day')][c].round(2).to_string(index=False))
