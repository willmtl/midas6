"""DD-vs-SPY put gate (puts only while QQQ's DD score vs SPY is green, from wheel_rot_brake.py) on the final wheel (earnings skip, exp_same), against the final wheel itself at the same leverage and at the leverage that
matches the gate's max drawdown. IS <= 2023, OOS 2024+, and by year.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_dd_gate_final.py"""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
earn = ~pd.Series(earnings_block(bt.sessions), sess)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))


def run(puts, lev):
    return wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
                 puts=puts, lev=lev)[0].reindex(sess).ffill().fillna(CAP)


def show(name, e):
    yl = e.groupby(e.index.year).last(); yr = yl / yl.shift(1).fillna(e.iloc[0]) - 1   # from the prior year-end close
    print(f"  {name:30s} {f(e)} | {f(e[IS])} | {f(e[OOS])} | " + " ".join(f"{v * 100:5.1f}" for v in yr))


print("[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd | yearly % " + " ".join(str(y) for y in sorted(set(sess.year))))
green = (x.isortino > 0).reindex(sess).fillna(False).astype(bool)   # x = QQQ vs SPY
print(f"DD vs SPY: green on {green.mean():.0%} of sessions")
for lev in (1.0, 1.25, 1.5):
    g = run(green & earn, lev)
    show(f"DD gate lev {lev}", g)
    dd = stats(g)['max_dd']
    lo, hi = 0.5, 2.5                                           # final wheel's leverage at the gate's max drawdown
    for _ in range(8):
        m = (lo + hi) / 2; lo, hi = (m, hi) if stats(run(earn, m))['max_dd'] > dd else (lo, m)
    show(f"final at same DD (lev {lo:.2f})", run(earn, lo))
for lev in (1.0, 1.25, 1.5):
    show(f"final lev {lev}", run(earn, lev))
