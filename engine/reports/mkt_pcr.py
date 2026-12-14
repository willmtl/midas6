"""Market-wide Cboe put/call ratio (USI:PCC total, USI:PCCE equity) and VIX/MOVE (equity vs bond vol): at QQQ/SPY peaks,
forward-return quintiles, and as the third leg of the QQQ best wheel's call signal.
Data: deck-stack exec tv -- tv/tv_fetch.js USI:PCC|USI:PCCE|TVC:MOVE|CBOE:VIX D 2000"""
import dataclasses, json, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
q, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
tv = lambda s: pd.DataFrame(json.load(open(f'engine/.cache/tv/{s}_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp).reindex(q.index).ffill()
z = lambda s: (s - s.shift(1).rolling(60).mean()) / s.shift(1).rolling(60).std()   # vs the previous 60 sessions
F = pd.DataFrame({'pcc_z': z(tv('USI_PCC').rolling(5).mean()), 'pcce_z': z(tv('USI_PCCE').rolling(5).mean()),
                  'vix_move': tv('CBOE_VIX') / tv('TVC_MOVE') * 100})
F['vm_z'] = z(F.vix_move)
for tk in ('QQQ', 'SPY'):
    c = bt.t[tk].ind.adj; f20 = (c.shift(-20) / c - 1) * 100; dd60 = (c[::-1].rolling(60, min_periods=1).min()[::-1].shift(-1) / c - 1) * 100
    peak = (c == c.rolling(41, center=True).max()) & (dd60 <= -10)
    print(f'\n{tk} peaks (top of +-20 sessions, then >= 10% fall within 60):'); print(F[peak].assign(fall=dd60[peak]).round(2).to_string())
    print('all days mean:', F.mean().round(2).to_dict(), '| peaks:', F[peak].mean().round(2).to_dict())
    for f in F:
        g = pd.DataFrame({'f20': f20, 'dd60': dd60}).groupby(pd.qcut(F[f], 5, labels=False)).mean()
        print(f'  {f} quintile 0..4 fwd20 %: ' + ' '.join(f'{v:+.2f}' for v in g.f20) + ' | worst60 %: ' + ' '.join(f'{v:.1f}' for v in g.dd60))
base = (q.adj < ind.ema(q.adj, 50)) & (q.adj < b.adj_open); dd = q.isortino < 0
M = {'PCC z < -1 (complacent)': F.pcc_z < -1, 'PCCE z < -1': F.pcce_z < -1, 'VIX/MOVE z > 1': F.vm_z > 1, 'VIX/MOVE z < -1': F.vm_z < -1}
V = {'DD < 0 (best)': dd}
for k, m in M.items(): V[f'DD<0 or {k}'] = dd | m; V[f'DD<0 and not {k}'] = dd & ~m
V['DD<0 and not PCC z > 1 (fear)'] = dd & ~(F.pcc_z > 1)
res = {}
for name, leg in V.items():
    e, log = wheel(bt, 'QQQ', base & leg, True, 0.20, dte=7, exp_same=True, cd=0.5)
    s = stats(e); res[name] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, calls=sum(l[1] == 'sold C' for l in log))
print(); print(pd.DataFrame(res).T.round(2).to_string())
print('\nlast', q.index[-1].date(), F.iloc[-1].round(2).to_dict(), 'PCC %.2f PCCE %.2f MOVE %.1f' % (tv('USI_PCC').iloc[-1], tv('USI_PCCE').iloc[-1], tv('TVC_MOVE').iloc[-1]))
