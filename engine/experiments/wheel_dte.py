"""Final QQQ wheel with other expiries: fixed 2-14 DTE, and 3 DTE only in some market states (else 7). The earnings skip
window shrinks with the expiry (a 3-day put can be sold closer to the report). IS <= 2023, OOS 2024+."""
import dataclasses, inspect
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

A = 'if sess_dte and right == "P" else dte, (dl'
SRC = inspect.getsource(WH.wheel); assert SRC.count(A) == 1
exec(SRC.replace(A, 'if sess_dte and right == "P" else (dte.get(f, 7) if isinstance(dte, pd.Series) else dte), (dl'), WH.__dict__)   # dte per sale day
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
adj = bt.t['QQQ'].ind.adj
off, r1 = (adj / adj.cummax() - 1).reindex(sess).ffill(), adj.pct_change().reindex(sess).ffill()
blk = lambda n: ~WH.earnings_block(bt.sessions, days=n)
base = dict(calls=WH.rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_623, puts=blk(10))
d3 = lambda c: pd.Series(7, sess).where(~c, 3)
V = {'final wheel (7 DTE)': {}}
for n in (2, 3, 4, 5, 10, 14):
    V[f'{n} DTE'] = dict(dte=n)
for n, w in ((3, 5), (5, 7), (14, 16)):
    V[f'{n} DTE, skip window {w}d'] = dict(dte=n, puts=blk(w))
V['3 DTE, 0.15 delta'] = dict(dte=3, pd_=0.15)
V['3 DTE, 0.25 delta'] = dict(dte=3, pd_=0.25)
V['3 DTE after day < -1%'] = dict(dte=d3(r1 < -.01))
V['3 DTE within 2% of ATH'] = dict(dte=d3(off > -.02))
V['3 DTE off ATH > 10%'] = dict(dte=d3(off < -.10))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(WH.stats(v))
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd', flush=True)
for k, v in V.items():
    e = WH.wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
    print(f"{k:32s} {f(e)} | {f(e[IS])} | {f(e[OOS])}", flush=True)
