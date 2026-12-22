"""Put/call ratios (volume, open interest; contracts with DTE <= 60) for QQQ, SPY, Mag 7, around price peaks and as a forward-return predictor."""
import os, numpy as np, pandas as pd
from engine import data
N = ('QQQ', 'SPY', 'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA'); F = 'engine/reports/pcr_daily.csv'
if not os.path.exists(F):
    rows = []
    for tk in N:
        for y in range(2020, 2027):
            v = data.chain_eod(tk, y).groupby(['date', 'right']).volume.sum().unstack()
            o = data.open_interest(tk, y).groupby(['date', 'right']).open_interest.sum().unstack()
            rows.append(pd.DataFrame({'tk': tk, 'pcr_vol': v.P / v.C, 'pcr_oi': o.P / o.C, 'oi': o.P + o.C}))
    _tmp = str(F) + ".tmp"
    pd.concat(rows).rename_axis('date').to_csv(_tmp)
    os.replace(_tmp, F)
p = pd.read_csv(F, parse_dates=['date']).replace([np.inf, -np.inf], np.nan)
out, ev = [], []
for tk in N:
    a = data.bars(tk).set_index('date') if 'date' in data.bars(tk).columns else data.bars(tk)
    c = a['adj_close'] if 'adj_close' in a else a['close']
    x = p[p.tk == tk].set_index('date').reindex(c.index)
    for k in ('pcr_vol', 'pcr_oi', 'oi'):   # z vs the previous 60 sessions (OI: % change over 20 sessions instead)
        s = x[k].rolling(5, 1).mean() if k == 'pcr_vol' else x[k]
        x[k + '_z'] = (s - s.rolling(60).mean().shift(1)) / s.rolling(60).std().shift(1)
    x['oi_chg'] = x.oi.where(x.oi > 0).pct_change(20, fill_method=None) * 100
    x['fwd20'] = (c.shift(-20) / c - 1) * 100
    x['fwd_dd60'] = (c[::-1].rolling(60, 1).min()[::-1].shift(-1) / c - 1) * 100   # worst close in the next 60 sessions
    peak = (c == c.rolling(41, center=True).max()) & (x.fwd_dd60 <= -10)   # top of +-20 sessions followed by a >= 10% fall
    x['tk'] = tk; out.append(x.dropna(subset=['pcr_vol_z']))
    for d in c.index[peak]:
        w = x.loc[:d].tail(11)
        ev.append(dict(tk=tk, date=d.date(), fall=x.fwd_dd60[d], pcr_vol_z=x.pcr_vol_z[d], pcr_oi_z=x.pcr_oi_z[d], oi_chg=x.oi_chg[d],
                       pcr_vol_z_10d_before=w.pcr_vol_z.iloc[0]))
X = pd.concat(out); E = pd.DataFrame(ev)
print('peaks (top of +-20 sessions, then >= 10% fall within 60):', len(E)); print(E.round(2).to_string(index=False))
print('\nall days mean: pcr_vol_z %.2f pcr_oi_z %.2f oi_chg %.1f | peaks: %.2f %.2f %.1f' % (X.pcr_vol_z.mean(), X.pcr_oi_z.mean(), X.oi_chg.mean(), E.pcr_vol_z.mean(), E.pcr_oi_z.mean(), E.oi_chg.mean()))
print('share of days with pcr_vol_z < -1: all %.0f%%, peaks %.0f%%' % ((X.pcr_vol_z < -1).mean() * 100, (E.pcr_vol_z < -1).mean() * 100))
for f in ('pcr_vol_z', 'pcr_oi_z', 'oi_chg'):
    q = pd.qcut(X[f], 5, labels=False, duplicates='drop')
    g = X.groupby(q)[['fwd20', 'fwd_dd60']].mean()
    print(f'\n{f} quintile (0 = lowest = most calls): fwd 20d % / worst 60d %')
    print(' | '.join(f'q{i}: {r.fwd20:+.2f} / {r.fwd_dd60:.1f}' for i, r in g.iterrows()))
    for tk in ('QQQ', 'SPY'):
        y = X[X.tk == tk]; g = y.groupby(pd.qcut(y[f], 5, labels=False, duplicates='drop')).fwd20.mean()
        print(f'  {tk}: ' + ' '.join(f'{v:+.2f}' for v in g))
