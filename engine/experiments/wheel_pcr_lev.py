"""Put-call ratio as an option-writing switch (Pacific-Basin Finance Journal 2025, "Low risk, high return: improving option
writing performance with put-call ratios in Taiwan": write more when the put-call ratio signals fear, PCR beats VIX as the
guide). Cboe total (USI:PCC) and equity (USI:PCCE) put/call ratios from TradingView (engine/reports/mkt_pcr.py fetch), 5-day
mean as a z-score vs the previous 60 sessions, known at the close. Put-leverage switch on the final QQQ wheel: 1.5x while
z > 1 (fear); control: z < -1 (complacency); vs constant leverage at the same average.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_pcr_lev.py"""
import json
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
tv = lambda s: pd.DataFrame(json.load(open(f'engine/.cache/tv/{s}_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp).reindex(sess).ffill()
z = lambda s: (s - s.shift(1).rolling(60).mean()) / s.shift(1).rolling(60).std()   # same as mkt_pcr.py
pc, pe = z(tv('USI_PCC').rolling(5).mean()), z(tv('USI_PCCE').rolling(5).mean())
C = {'PCC z > 1 (fear)': pc > 1, 'PCCE z > 1 (fear)': pe > 1, 'PCC z > 0.5': pc > 0.5, 'PCC z < -1 (control)': pc < -1}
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
