"""Overnight QQQ after a close below VWAP (vwap_batch.py section 4-5), made tradable and put next to the final wheel.
Signal at 15:50 (last price of the 15:45 bar vs session VWAP so far), buy QQQ market-on-close, sell market-on-open.
Cost 2 bp a round trip plus one night of margin interest (T-bills + 0.5%) on the overlay. Overlay = k x QQQ notional
per $1 of wheel equity on signal nights, P&L added to the wheel's daily return. Reference: plain wheel leverage
(margin timing work: constant leverage is the bar to beat). Also an SPY check; signals at 15:50 (NYSE MOC cutoff), 15:55 (Nasdaq MOC cutoff,
last price of the 15:50 bar) and the official close (sclose, look-ahead reference).
[all 2020-03+ | IS <= 2023 | OOS 2024+] cagr / sharpe / max dd.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/vwap_overnight_wheel.py"""
import dataclasses
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

COST = 2e-4


def sig(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    if len(b) < 70 or b.volume.sum() == 0:
        return None
    v = pd.Series(ind.vwap(b).values, b.index.strftime('%H:%M'))
    c = pd.Series(b.close.values, v.index)
    return (d, c.get('15:45', float('nan')) < v.get('15:45', float('nan')),
            c.get('15:50', float('nan')) < v.get('15:50', float('nan')), c.iloc[-1] < v.iloc[-1])


bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
ws = pd.DatetimeIndex(bt.sessions)
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
          puts=~earnings_block(bt.sessions))[0].reindex(ws)
rw = e.pct_change().fillna(0)
tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in ws})
f = lambda r: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(pd.concat([pd.Series(1.0, [r.index[0] - pd.offsets.BDay()]), (1 + r).cumprod()])))   # base 1.0 the session before: keep day one
row = lambda k, r: print(f"{k:44s} {f(r)} | {f(r[:'2023'])} | {f(r['2024':])}", flush=True)
print('[all 2020-03+ | IS <= 2023 | OOS 2024+] cagr / sharpe / max dd')
row('final wheel', rw)
for L in (1.15, 1.25, 1.4):
    row(f'final wheel x{L} (margin)', L * rw - (L - 1) * (tb + .005 / 252))
for tk in ('QQQ', 'SPY'):
    b = data.bars(tk, '2017-01-01')
    with ThreadPoolExecutor(8) as ex:
        S = pd.DataFrame([s for s in ex.map(lambda d: sig(tk, d), b.index) if s], columns=['d', 's1550', 's1555', 'sclose']).set_index('d')
    # return earned on day d's row = overnight from the previous close (signal day) to d's open
    # split-only closes: add the ex-dividend cash back on ex-dates (the overnight holder keeps the dividend)
    dv = data.dividends(tk)
    dvd = (pd.Series(dv.cash_amount.values, pd.to_datetime(dv.ex_dividend_date)).groupby(level=0).sum()
           if len(dv) else pd.Series(dtype=float)).reindex(b.index).fillna(0)
    ovn = ((b.open + dvd) / b.close.shift() - 1).shift(-1).reindex(S.index)
    for k in ('s1550', 's1555', 'sclose'):
        x = (ovn - COST).where(S[k].astype(bool), 0).fillna(0)
        print(f"{tk} {k} alone 2017+: {f(x)} in {S[k].mean():.0%} of nights; 2020-03+: {f(x['2020-03':])}")
    for sk in ('s1550', 's1555'):
        x = (ovn - COST - tb.reindex(ovn.index).fillna(0) - .005 / 252).where(S[sk].astype(bool), 0).fillna(0)
        x = x.shift().reindex(ws).fillna(0)   # book the overnight P&L on the session it lands in
        print(f"{tk} {sk} overlay corr to wheel {x.corr(rw):+.2f}")
        for k in (.5, 1.0, 1.5):
            row(f'wheel + {k} x {tk} overnight below VWAP ({sk[1:3]}:{sk[3:]})', rw + k * x)
