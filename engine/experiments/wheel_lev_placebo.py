"""Placebo for the CAGR-only put-leverage switches (net liquidity, stress reversal, put/call z, 2-of-3 combination; see
wheel_combo_lev.py). Leverage only sizes puts at sale and assigned 1.5x lots stay until called away, so realised exposure
may exceed the signal-day average and the constant-leverage frontier may be understated. Each signal is circularly shifted
by 6 random offsets (>= 60 sessions; keeps the on-share and clustering, breaks the timing): if the shifted signals show the
same edge over the frontier, the edge is an exposure artefact, not timing.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_lev_placebo.py"""
import dataclasses
import json
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
f0 = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
rrp = f0('RRPONTSYD').reindex(f0('WALCL').index, method='ffill').fillna(0) * 1000
liq = np.log((f0('WALCL') - f0('WTREGEN') - rrp).dropna())
liq.index = liq.index + pd.Timedelta(days=2)   # Wednesday level known Friday
d4, d13 = liq.diff(4), liq.diff(13)
from engine import data
q = data.bars('QQQ', '2016-01-01').adj_close
h = data.bars('HYG', '2016-01-01').adj_close.reindex(q.index).ffill()
vix = pd.read_csv('engine/.cache/fred/VIXCLS.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna().reindex(q.index).ffill()
st = (q.pct_change(3) < -0.03) & ((h.pct_change(3) < -0.01) | (vix.pct_change(3) > 0.25))
tv = lambda s: pd.DataFrame(json.load(open(f'engine/.cache/tv/{s}_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp).reindex(sess).ffill()
z = lambda s: (s - s.shift(1).rolling(60).mean()) / s.shift(1).rolling(60).std()
on = lambda c: c.reindex(sess, method='ffill').fillna(False).astype(int)
V = pd.DataFrame({'liq': on(d4 > d4.expanding(52).median()), 'stress': on(st.astype(float).rolling(5, min_periods=1).max().astype(bool)),
                  'pcr': on(z(tv('USI_PCC').rolling(5).mean()) > 1)})
print('signal overlap (share of days on):', V.mean().round(2).to_dict(), 'corr:', V.corr().round(2).values.tolist())
n = V.sum(1)
C = {'net liquidity': V.liq > 0, 'stress reversal': V.stress > 0, 'put/call z > 1': V.pcr > 0, 'at least 2 of 3': n >= 2}
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
run = lambda **v: wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
K = {L: stats(run(lev=L)) for L in (1.0, 1.1, 1.2, 1.3, 1.4, 1.5)}
Ls = sorted(K)
fr = lambda a, k: np.interp(a, Ls, [K[x][k] for x in Ls])
rng = np.random.default_rng(0)
offs = rng.integers(60, len(sess) - 60, 6)
print('cagr / sharpe / max dd; edge = CAGR minus constant leverage at the same signal-day average')
for lab, c in C.items():
    E = []
    for k in [0, *offs]:
        cc = pd.Series(np.roll(c.values, k), sess)
        a = 1 + 0.5 * cc.mean()
        s = stats(run(lev=pd.Series(1.0, sess).where(~cc, 1.5)))
        E.append((s['cagr'] - fr(a, 'cagr')) * 100)
        print(f"{lab:18s} shift {k:4d} avg {a:.2f}x {f(s)} edge {E[-1]:+.2f} pt, Sharpe vs frontier {s['sharpe'] - fr(a, 'sharpe'):+.2f}")
    print(f"{lab:18s} REAL edge {E[0]:+.2f} vs placebo mean {np.mean(E[1:]):+.2f} sd {np.std(E[1:]):.2f}, rank {sum(e >= E[0] for e in E[1:])}/6 placebos >= real")
