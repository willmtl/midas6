"""Call rules for the days the final wheel sells no call (holding shares, down+intra false): (a) a far call at a low delta
on those days, (b) a middle delta when 2 of the 3 legs hold, (c) variants of each leg (EMA length, red day vs down day,
residual DD score threshold). Final wheel otherwise (earnings skip, exp_same, 0.20 puts, 7 days, +roll).
IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
f = lambda e: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(e))
base = dict(roll=True, pd_=0.20, dte=7, exp_same=True, cap=208_627, puts=~pd.Series(earnings_block(bt.sessions), sess))


def show(name, calls, cd=0.5):
    e = wheel(bt, 'QQQ', calls.reindex(sess).fillna(False).astype(bool), cd=cd, **base)[0].reindex(sess).ffill()
    print(f"  {name:44s} {f(e)} | {f(e[IS])} | {f(e[OOS])}", flush=True)


ema50, srt, red, dn = x.adj < ind.ema(x.adj, 50), x.isortino < 0, x.adj < b.adj_open, x.adj < x.adj.shift(1)
sig = ema50 & srt & red
legs = ema50.astype(int) + srt.astype(int) + red.astype(int)
every = pd.Series(True, x.index)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
show('final: 0.50 on down+intra, else none', sig)
for lo in (0.05, 0.10, 0.15, 0.20):
    show(f'0.50 on down+intra, else {lo:.2f}', every, sig.map({True: 0.5, False: lo}))
for lo in (0.05, 0.10):
    show(f'0.50 on down+intra, else {lo:.2f} on red days', sig | red, sig.map({True: 0.5, False: lo}))
for mid in (0.30, 0.40):
    show(f'0.50 on 3 legs, {mid:.2f} on 2 legs', legs >= 2, legs.map({3: 0.5, 2: mid}).fillna(0.5))
for n in (20, 30, 75, 100):
    show(f'EMA{n} instead of EMA50', (x.adj < ind.ema(x.adj, n)) & srt & red)
show('down day (close < previous) instead of red', ema50 & srt & dn)
show('red or down day', ema50 & srt & (red | dn))
for th in (0.1, 0.25, -0.1, -0.25):
    show(f'residual DD score < {th}', ema50 & (x.isortino < th) & red)
show('red & EMA50 & (DD score < 0 or SMA200 down)', ema50 & red & (srt | (x.adj < x.adj.rolling(200).mean())))
