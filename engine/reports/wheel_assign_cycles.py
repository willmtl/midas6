"""Final QQQ wheel: every assignment cycle (put assigned -> shares -> called away), per share: put strike, put premium,
call premiums, call strike, cycle P&L, and how far QQQ closed above the call strike when called away (upside given
up). Also the same wheel with hold_under (no call below cost basis) and with fills nearer the mid / below the bid."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
OOS = slice('2023-12-29', None)   # from the 2023 year-end close
S = bt.t['QQQ'].close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
e, log = wheel(bt, 'QQQ', **base)[:2]
rows, cur = [], None
for x in log:
    if x[1] == 'sold P': last = x
    elif x[1] == 'assigned': cur = dict(assigned=x[0], put_k=last[2], put_prem=last[3], call_prem=0.0, n_calls=0)
    elif x[1] == 'sold C' and cur: cur['call_prem'] += x[3]; cur['n_calls'] += 1; cur['call_k'] = x[2]
    elif x[1] == 'rolled' and cur: cur['rolled'] = True
    elif x[1] == 'called away' and cur:
        cur |= dict(away=x[0], pnl=cur['call_k'] - cur['put_k'] + cur['put_prem'] + cur['call_prem'], above=S[x[0]] - cur['call_k'])
        rows.append(cur); cur = None
c = pd.DataFrame(rows)
c['pnl_pct'] = c.pnl / c.put_k * 100
c['below_basis'] = c.call_k < c.put_k - c.put_prem
pd.set_option('display.width', 200)
print(c[['assigned', 'away', 'put_k', 'put_prem', 'n_calls', 'call_prem', 'call_k', 'pnl', 'pnl_pct', 'above', 'below_basis']].round(2).to_string())
print(f"\ncycles {len(c)}, losing {int((c.pnl < 0).sum())}, called away below basis {int(c.below_basis.sum())}, "
      f"mean pnl {c.pnl_pct.mean():.2f}%, sum of losses {c.pnl[c.pnl < 0].sum():.2f}$/sh, sum of gains {c.pnl[c.pnl > 0].sum():.2f}$/sh, "
      f"upside past call strike {c.above.clip(lower=0).sum():.2f}$/sh; still holding: {cur is not None}; rolls ignored in pnl")
print('\n[all | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final (sell calls below basis)':36s} {f(e.reindex(sess))} | {f(e.reindex(sess)[OOS])}")
for lab, k in (('hold_under (no call below basis)', dict(hold_under=True)), ('fill 25% toward ask', dict(fill=0.25)),
               ('fill at mid', dict(fill=0.5)), ('fill 10% below bid', dict(fill=-0.1)), ('fill 25% below bid', dict(fill=-0.25))):
    v = wheel(bt, 'QQQ', **(base | k))[0].reindex(sess); print(f"  {lab:36s} {f(v)} | {f(v[OOS])}")
