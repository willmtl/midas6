"""Fed net liquidity (WALCL - TGA - reverse repo, fed_liquidity.py lead) as a put-leverage switch on the final QQQ wheel:
puts at 1.5x when the 4-week log change of net liquidity (weekly H.4.1 Wednesday level, released Thursday afternoon, so
used from Friday) is above its expanding median from 2003, else 1.0x; also 13-week and change > 0. Compared with
constant leverage at the same average (frontier).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_liq_lev.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
OOSE = slice('2023-12-29', None)   # from the 2023 year-end close (equity levels; OOS stays for per-day series)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
f0 = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
rrp = f0('RRPONTSYD').reindex(f0('WALCL').index, method='ffill').fillna(0) * 1000
liq = np.log((f0('WALCL') - f0('WTREGEN') - rrp).dropna())
liq.index = liq.index + pd.Timedelta(days=2)   # Wednesday level known Friday
d4, d13 = liq.diff(4), liq.diff(13)
C = {'net liq 4w change > median': d4 > d4.expanding(52).median(), 'net liq 13w change > median': d13 > d13.expanding(52).median(),
     'net liq 4w change > 0': d4 > 0, 'net liq 4w change < median (control)': d4 < d4.expanding(52).median()}
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
run = lambda **v: wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd;  frontier = constant lev at the same average')
K = {}
for L in (1.0, 1.1, 1.2, 1.3, 1.4, 1.5):
    e = run(lev=L); K[L] = stats(e)
    print(f"{f'constant {L:.1f}x':38s} avg {L:.2f}x {f(stats(e))} | {f(stats(e[IS]))} | {f(stats(e[OOSE]))}")
Ls = sorted(K)
fr = lambda a, k: np.interp(a, Ls, [K[x][k] for x in Ls])
for n, c in C.items():
    c = c.reindex(sess, method='ffill').fillna(False).astype(bool)
    a = 1 + 0.5 * c.mean()
    e = run(lev=pd.Series(1.0, sess).where(~c, 1.5)); s = stats(e)
    print(f"{f'1.5x when {n}':38s} avg {a:.2f}x (IS {c[IS].mean():.0%} OOS {c[OOS].mean():.0%} on) {f(s)} | {f(stats(e[IS]))} | {f(stats(e[OOSE]))}"
          f"  | frontier {fr(a, 'cagr') * 100:6.2f} / {fr(a, 'sharpe'):.2f} / {fr(a, 'max_dd') * 100:6.2f}  edge {(s['cagr'] - fr(a, 'cagr')) * 100:+.2f} pt")
