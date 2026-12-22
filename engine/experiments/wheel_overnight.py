"""Idle cash of the final QQQ wheel held in QQQ overnight (buy the close, sell the next open) on days with no assigned
shares; the short put stays cash-secured on paper, so this needs a margin account (Reg-T put margin ~20%).
Overnight = open_t / close_t-1 - 1 (unadjusted; ex-div gaps make it slightly pessimistic), minus T-bill already earned,
minus C per side. Intraday (close->open reversed) as control. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
e = e.reindex(sess); rw = e.pct_change().fillna(0)
held = pd.Series(pd.NA, sess, dtype='boolean')
for d, ev, *_ in log:   # shares held from the assignment close until called away / sold / stopped
    if ev in ('assigned', 'called away', 'sold', 'stopped'): held[d] = ev == 'assigned'
held = held.ffill().fillna(False).astype(bool)
b = data.bars('QQQ', start='2020-01-01').reindex(sess)
on = b.open / b.close.shift(1) - 1; intra = b.close / b.open - 1
tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
idle = ~held.shift(1, fill_value=False)   # position decided at the prior close
f = lambda v: (lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}")(stats(v))
eq = lambda r: CAP * (1 + r.fillna(0)).cumprod()
print(f"idle days {idle.mean():.0%}; QQQ overnight mean {on.mean() * 1e4:.1f} bp, intraday {intra.mean() * 1e4:.1f} bp")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"{'final wheel':40s} {f(e)} | {f(e[IS])} | {f(e[OOS])}")
for name, leg in (('overnight', on), ('intraday (control)', intra)):
    for C in (0.0001, 0.0003):
        for w in (0.5, 1.0):
            r = rw + (w * (leg - C * 2 - (tb if name == 'overnight' else 0))).where(idle, 0)   # overnight cash forgoes the T-bill wheel equity already earns
            v = eq(r)
            print(f"{f'+ {w:.1f}x {name}, {C * 1e4:.0f} bp/side':40s} {f(v)} | {f(v[IS])} | {f(v[OOS])}")
print(f"overnight on idle days {on[idle].mean() * 1e4:.1f} bp (n {idle.sum()}), on held days {on[~idle].mean() * 1e4:.1f} bp; "
      f"by year idle: {on[idle].groupby(on[idle].index.year).mean().mul(1e4).round(1).to_dict()}")
