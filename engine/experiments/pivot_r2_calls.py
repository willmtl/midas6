"""Weekly R2 covered calls inside the full QQQ wheel (RESEARCH_LOG TODO 2026-12-21, pivots as strike selectors): live wheel
(put 0.20 / 7 days / +roll / earnings skip, calls on 'down+intra' days, 15:50 NBBO) with the call strike at the prior full
week's floor R2 (and R1) instead of the 0.50 delta control. Strike = listed call nearest the level on the expiry pick() chose,
never below the spot (raw OHLC, known at the prior Friday close). Full metric set, IS 2020-23 vs OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app QUOTE=15:50 THETADATA_API_KEY=... python -u engine/experiments/pivot_r2_calls.py"""
import os
import dataclasses
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('QQQ',)), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
base = dict(dte=7, exp_same=True, cap=208_627, puts=~pd.Series(earnings_block(bt.sessions), sess))
raw = data.bars('QQQ', '2019-12-01')
wk = raw.resample('W-FRI').agg({'high': 'max', 'low': 'min', 'close': 'last'}).dropna()
P = (wk.high + wk.low + wk.close) / 3
lvl = pd.DataFrame({'R1': 2 * P - wk.low, 'R2': P + wk.high - wk.low})
lvl.index = lvl.index + pd.Timedelta(days=1)                       # usable from the Saturday after the week closes
lvl = lvl.reindex(sess, method='ffill')
HIT = []

def chooser(name):
    def ch(f, right, surf, sh, cash):
        if right != 'C' or surf is None or surf.empty:
            return None
        row = pick(surf, 0.5, 7, (0.4, 0.6), bt.cfg.costs)          # same expiry as the control
        if row is None:
            return None
        g = surf[(surf.expiration == row.expiration) & (surf.bid > 0) & (surf.strike >= surf.spot)]
        if not len(g):
            return None
        r = g.loc[(g.strike - lvl.at[f, name]).abs().idxmin()]
        HIT.append((name, f, r.strike / r.spot - 1, r.delta))
        return r, sh // 100
    return ch

def metrics(e):
    r = e.pct_change().dropna(); m = e.resample('ME').last().pct_change().dropna()
    yrs = len(r) / 252; cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    dd = e / e.cummax() - 1; ulcer = np.sqrt((dd ** 2).mean())
    q = m.quantile(.05)
    return dict(cagr=100 * cagr, dd=100 * dd.min(), sharpe=r.mean() / r.std() * 252 ** .5,
                omega=r[r > 0].sum() / -r[r < 0].sum(), sortino=r.mean() / r[r < 0].std() * 252 ** .5,
                cvar5m=100 * m[m <= q].mean(), martin=cagr / ulcer if ulcer else np.nan,
                worst_d=100 * r.min(), worst_m=100 * m.min())

calls = rules(bt, 'QQQ')['down+intra']
out = ["QQQ wheel, 15:50 NBBO, calls on down+intra days; call strike rule vs the 0.50 delta control"]
for name, kw in (('0.50 delta control', dict(cd=0.5)), ('weekly R2', dict(cd=0.5, choose=chooser('R2'))),
                 ('weekly R1', dict(cd=0.5, choose=chooser('R1')))):
    e = wheel(bt, 'QQQ', calls, True, 0.20, **base, **kw)[0].reindex(sess).ffill()
    for per, s in (('all', e), ('IS 2020-23', e[:'2023']), ('OOS 2024+', e['2023-12-29':]),
                   ('slide 21-11..22-12', e['2021-11-19':'2022-12-28'])):
        out.append(f"  {name:20s} {per:20s} " + " ".join(f"{k} {v:.2f}" for k, v in metrics(s).items()))
    print("\n".join(out[-4:]), flush=True)
h = pd.DataFrame(HIT, columns=['rule', 'd', 'otm', 'delta'])
out.append("call strike picked (OTM % / delta quantiles 10/50/90):")
for k, g in h.groupby('rule'):
    out.append(f"  {k}: n {len(g)} otm {100 * g.otm.quantile([.1, .5, .9]).round(4).tolist()} delta {g.delta.quantile([.1, .5, .9]).round(2).tolist()}")
print("\n".join(out[-3:]))
_tmp = str('engine/reports/pivot_r2_calls.md') + ".tmp"
open(_tmp, 'w').write("```\n" + "\n".join(out) + "\n```\n")
os.replace(_tmp, 'engine/reports/pivot_r2_calls.md')
