"""+roll gaps not tested before (2026-12-19), on the final wheel (wheel_roll.py setup):
  1 drop in ATR units: roll only once QQQ is k x ATR14 below its level at the sale (k 0.25 / 0.5 / 1)
  2 roll resale sized up: the put sold right after a +roll gets one extra contract (user cap = cash contracts + 1 put);
    '+1 put on every sale' as the reference for the same leverage spent everywhere
  3 live loop breaker (wheel_live MAX_ROLLS: a buyback with >= 3 buybacks in the 7 days before is refused): how often it bites
  4 roll up on a rise: buy back a put once QQQ is x above its level at the sale (>= 2 days left), next session's ask, re-sell
  5 real fills: not backtestable (EOD chains); fill = 0 here already pays the whole spread on both legs
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/wheel_roll_untested.py"""
import os
import dataclasses
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})
t = bt.t['QQQ']; b = t.bars
tr = pd.concat([b.high - b.low, (b.high - b.close.shift()).abs(), (b.low - b.close.shift()).abs()], axis=1).max(axis=1) \
    if {'high', 'low'} <= set(b.columns) else b.close.diff().abs()          # shortcut: close-to-close range if no high/low
atr = tr.rolling(14).mean()
sess = list(bt.sessions)

e0, log0 = W()
rolled = [x[0] for x in log0 if x[1] == 'rolled']
nxt = {sess[sess.index(d) + 1] for d in rolled if sess.index(d) + 1 < len(sess)}


def extra(days):
    """choose(): a put filled on `days` (None = all) gets the usual pick plus one contract."""
    def ch(f, right, s, sh, cash):
        if right != 'P' or (days is not None and f not in days):
            return None
        row = pick(s, 0.20, 7, (0.10, 0.30), bt.cfg.costs)
        return None if row is None else (row, int(cash // (row.strike * 100)) + 1)
    return ch


V = {'final wheel (any drop)': None} \
    | {f'1 roll once {k} x ATR14 below sale': dict(roll_if=lambda d, o, s, k=k: s < o['spot'] - k * atr[d]) for k in (0.25, 0.5, 1.0)} \
    | {'2 +1 put on the roll resale': dict(choose=extra(nxt)), '2 ref: +1 put on every sale': dict(choose=extra(None))} \
    | {f'4 roll up once {x:.0%} above sale': dict(pstop=(0, False, lambda d, o, s, x=x: s > o['spot'] * (1 + x) and (o['expiration'] - d).days >= 2))
       for x in (0.01, 0.02, 0.03)}
out, IS = [], lambda e: e[e.index <= '2023-12-31']
for k, r in V.items():
    e, log = (e0, log0) if r is None else W(**r); s = stats(e); s1, s2 = stats(IS(e)), stats(e[e.index >= e.index[e.index <= '2023-12-31'][-1]])  # OOS from the prior year-end close
    out.append(f"{k:38s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:7.2f}   IS {s1['cagr'] * 100:6.2f}/{s1['sharpe']:4.2f}"
               f"  OOS {s2['cagr'] * 100:6.2f}/{s2['sharpe']:4.2f}  rolls {sum(x[1] == 'rolled' for x in log):3d}")
buys = sorted(x[0] for x in log0 if x[1] in ('rolled', 'rolled C'))
bite = [d for d in buys if sum(d - pd.Timedelta(days=7) <= x < d for x in buys) >= 3]
out.append(f"3 breaker: {len(buys)} buybacks (put + call rolls), {len(bite)} would be refused live: {[str(d.date()) for d in bite]}")
out.insert(0, f"{'variant':38s}   CAGR Sharpe    DD    IS 2020-23 CAGR/Shp   OOS 2024+")
_tmp = str('engine/reports/wheel_roll_untested.txt') + ".tmp"
open(_tmp, 'w').write('\n'.join(out) + '\n')
os.replace(_tmp, 'engine/reports/wheel_roll_untested.txt')
print('\n'.join(out))
