"""Bollinger lower-band + low-RSI confluence: close < BB(20,2) lower band and RSI14 < X, read at the close.
A) SPX/NDX/SPY/QQQ/IWM (TradingView daily closes, split- not dividend-adjusted) event study: forward 5/10/20d return minus the unconditional mean, events max(10, h)+ sessions apart (non-overlapping windows); BB only and
   RSI only beside the confluence (confluence must beat its parts). Placebo: random days, same count, 2000 draws.
   Halves: first / second half of each series' dates.
B) Final QQQ wheel: puts sized 1.5x for 10 sessions after a QQQ signal vs final and plain 1.15x (IS <= 2023, OOS 2024+).
C) Top-10 US stocks by market cap (point in time): forward 20d minus SPY after a signal, IS <= 2020 / OOS 2021+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/bb_rsi_confluence.py"""
import dataclasses, json
import numpy as np
import pandas as pd
from engine import data, tv
from engine.backtest import Backtest
from engine.config import Config
from engine.indicators import rsi
from engine.experiments.wheel import wheel, rules, stats, earnings_block

rng = np.random.default_rng(0)
lowbb = lambda c: c < c.rolling(20).mean() - 2 * c.rolling(20).std()

def spaced(m, gap=10):   # first day of each cluster: no signal in the previous `gap` sessions
    d = m[m].index; pos = m.index.get_indexer(d)
    return d[np.r_[True, np.diff(pos) > gap]] if len(d) else d

def study(fwd, ev, base):   # mean excess (%), t, n, placebo p (share of random draws with a higher mean)
    x = (fwd.reindex(ev).dropna() - base) * 100
    if len(x) < 3: return f"n {len(x):3d}"
    pool = fwd.dropna() - base
    p = np.mean([pool.iloc[rng.integers(0, len(pool), len(x))].mean() * 100 >= x.mean() for _ in range(2000)])
    return f"{x.mean():+6.2f}% t {x.mean() / x.std() * len(x) ** .5:+5.2f} n {len(x):3d} p {p:.3f}"

print('A) index event study: mean excess fwd return vs unconditional | all | 1st half | 2nd half')
for tk in ('SP:SPX', 'NASDAQ:NDX', 'AMEX:SPY', 'NASDAQ:QQQ', 'AMEX:IWM'):
    c = tv.bars(tk, 'D').close; r = rsi(c); mid = c.index[len(c) // 2]
    print(f"{tk} from {c.index[0].date()}, halves split {mid.date()}")
    S = {'BB only': lowbb(c), 'RSI<30 only': r < 30, 'BB & RSI<30': lowbb(c) & (r < 30), 'BB & RSI<35': lowbb(c) & (r < 35),
         'BB & RSI<25': lowbb(c) & (r < 25)}
    for h in (5, 10, 20):
        fwd = c.shift(-h) / c - 1
        for k, m in S.items():
            ev = spaced(m, max(10, h))   # events h+ sessions apart: non-overlapping forward windows for the t-stat
            cells = [study(fwd[s], ev[(ev >= fwd[s].index[0]) & (ev <= fwd[s].index[-1])], fwd[s].mean())
                     for s in (slice(None), slice(None, mid), slice(mid + pd.Timedelta(days=1), None))]
            print(f"  {h:2d}d {k:12s} " + ' | '.join(cells))

print('\nB) final QQQ wheel, puts 1.5x for 10 sessions after a QQQ signal [all | IS <=2023 | OOS 2024+] cagr / sharpe / dd')
CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~pd.Series(earnings_block(bt.sessions), sess))
f = lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}"
run = lambda **k: (lambda e: f"{f(stats(e))} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))
q = data.bars('QQQ', start='2019-01-01').adj_close
for k, th in (('BB & RSI<30', 30), ('BB & RSI<35', 35)):
    sig = (lowbb(q) & (rsi(q) < th)).reindex(sess).fillna(False)
    on = sig.astype(int).rolling(10, min_periods=1).max().astype(bool)
    print(f"  {k}: {int(sig.sum())} signal days, {int(on.sum())} lever days")
    print(f"  {'1.5x after ' + k:28s} {run(lev=on.map({True: 1.5, False: 1.0}))}")
print(f"  {'final':28s} {run()}")
print(f"  {'plain 1.15x':28s} {run(lev=1.15)}")

print('\nC) top-10 US stocks: fwd 20d minus SPY after a signal | all | <=2020 | 2021+')
TOP = {pd.Timestamp(d): [k.replace('-', '.') for k in v] for d, v in json.load(open('engine/.cache/top10_pit.json')).items()}
spy = data.bars('SPY', start='2016-12-01').adj_close
spyf = spy.shift(-20) / spy - 1
rows = []
for tk in sorted({k for v in TOP.values() for k in v}):
    c = data.bars(tk, start='2016-12-01').adj_close
    c = c[(g := c.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]   # ticker reused: bars after the last gap
    xs = (c.shift(-20) / c - 1 - spyf.reindex(c.index))
    for k, m in {'BB only': lowbb(c), 'BB & RSI<30': lowbb(c) & (rsi(c) < 30), 'BB & RSI<35': lowbb(c) & (rsi(c) < 35)}.items():
        for d in spaced(m, 20):   # 20 sessions apart: non-overlapping 20d windows
            if tk in TOP.get(d, []) and pd.notna(xs.get(d)): rows.append((k, d, xs[d]))
    rows += [('all top-10 days', d, xs[d]) for d in xs.index[::20] if tk in TOP.get(d, []) and pd.notna(xs[d])]
R = pd.DataFrame(rows, columns=['k', 'd', 'x'])
for k, g in R.groupby('k'):
    cells = []
    for s in (g, g[g.d <= '2020-12-31'], g[g.d > '2020-12-31']):
        x = s.x * 100
        cells.append(f"{x.mean():+6.2f}% t {x.mean() / x.std() * len(x) ** .5:+5.2f} n {len(x):4d}")
    print(f"  {k:16s} " + ' | '.join(cells))
