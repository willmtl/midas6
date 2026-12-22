"""QQQ close vs VWAP and its crossovers (up and down): session VWAP of the day's regular-hours 5-minute bars (raw prices),
rolling 14-day VWAP and VWAP anchored at the week / month start (daily typical price (H+L+C)/3 x volume, adjusted bars).
(1) put gates on the final wheel (earnings skip, exp_same, 1.0x): puts only above VWAP / only below, only in the 5 sessions
after an up-cross; calls also on a down-cross day. (2) QQQ shares held while the close is above VWAP, else T-bills (signal
at d's close, traded at d+1's close, 5 bp per side), 2020-03 on and, for the daily-bar VWAPs, from the first bar.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_vwap.py"""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
earn = ~pd.Series(earnings_block(bt.sessions), sess)
calls = rules(bt, 'QQQ')['down+intra']

f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
on = lambda s: s.reindex(sess).fillna(False).astype(bool)
run = lambda puts=earn, c=calls: wheel(bt, 'QQQ', c, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
                                       puts=puts, lev=1.0)[0].reindex(sess).ffill().fillna(CAP)
cross = lambda m: m & ~m.shift(1, fill_value=False)
sv = {}
for d in sess:
    q = data.bars_5m('QQQ', f'{d:%Y-%m-%d}')
    if len(q):
        sv[d] = q.close.iloc[-1] / ind.vwap(q).iloc[-1]   # last 5-min close (15:55 bar) / session VWAP, raw prices
sv = pd.Series(sv)
tp, vol = (b.adj_high + b.adj_low + x.adj) / 3 * b.volume, b.volume
anchored = lambda per: tp.groupby(per).cumsum() / vol.groupby(per).cumsum()
lines = {'session VWAP (5-min)': sv > 1,
         'rolling 14d VWAP': x.adj > tp.rolling(14).sum() / vol.rolling(14).sum(),
         'weekly anchored VWAP': x.adj > anchored(x.index.to_period('W-FRI')),
         'monthly anchored VWAP': x.adj > anchored(x.index.to_period('M'))}
print(f'QQQ bars from {x.index[0]:%Y-%m-%d}, session VWAP days {len(sv)} of {len(sess)}')
print('[all | 2020-22 | 2023+] cagr / sharpe / max dd')
show = lambda name, e: print(f"  {name:44s} {f(e)} | {f(e[:'2022'])} | {f(e['2022-12-30':])}", flush=True)
show('final wheel 1.0x', run())
for k, up in lines.items():
    show(f'{k}: puts only above', run(earn & on(up)))
    show(f'{k}: puts only below', run(earn & on(~up)))
    show(f'{k}: puts only 5d after up-cross', run(earn & on(cross(up).astype(int).rolling(5).max() > 0)))
    show(f'{k}: calls also on down-cross', run(c=calls | on(cross(~up))))

ret = total_return('QQQ', '1999-01-01')[0].pct_change().reindex(x.index).fillna(0)   # share leg with dividends (adj is split-only)
rf = (data.fred('DTB3') / 100 / 252).asof(ret.index).shift(1).fillna(0)   # FRED lag 1: posts next day
for a in ('2020-03-02', '2000-01-03'):
    for k, w in (('buy-hold', pd.Series(1.0, ret.index)), *lines.items()):
        if a < '2020' and k.startswith('session'):
            continue
        w = w.reindex(ret.index).fillna(False).astype(float).shift(2).fillna(0)   # signal at d's close, traded at d+1's close
        v = w * ret + (1 - w) * rf - w.diff().abs().fillna(0) * 0.0005
        v = v.iloc[max(ret.index.searchsorted(a) - 1, 0):].copy()   # base at the prior close: stats() drops the first level's return
        v.iloc[0] = 0
        show(f'QQQ shares from {a[:4]} {k}', (1 + v).cumprod())
