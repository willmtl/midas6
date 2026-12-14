"""Checks on leftover.py: (a) put spreads marked at quotes (short ask - long bid) instead of intrinsic; (b) XSP
(cash-settled mini-SPX, spot = FRED SP500 / 10) spreads vs SPY; (c) box-spread lending rate implied by XSP quotes
(buy K1 call + K2 put, sell K2 call + K1 put, K1/K2 ~ 0.9/1.1 spot, 30-60 DTE) vs T-bills (DTB3) and Fed Funds
(DFF, IBKR's benchmark); (d) the final wheel with cash at IBKR Pro (DFF - 0.5%, nothing on the first $10,000),
in SGOV (DTB3 - 0.09%) and in boxes (DTB3 + the mean box-mid spread).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/leftover_check.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Ticker
from engine.experiments.leftover import bt, blk, W, spread, CAP, SLV
from engine.experiments.wheel import stats
# FRED times out from the stack: SP500 and DFF are read from CSVs fetched with curl (fredgraph.csv?id=..., in engine/reports)
fred = lambda s: pd.read_csv(f"engine/reports/{s}.csv", index_col=0, parse_dates=True).iloc[:, 0].apply(pd.to_numeric, errors="coerce").ffill()

f = lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
x = object.__new__(Ticker)                                           # XSP has no stock bars: a bare Ticker on its chain
x.close = (fred("SP500") / 10).reindex(bt.sessions).dropna()
ch = pd.concat([data.chain_eod("XSP", y) for y in range(2020, 2027)], ignore_index=True)
x.chain = {d: g.reset_index(drop=True) for d, g in ch.groupby("date")}; x._surf = {}
print('XSP sessions with quotes:', len(x.chain), 'of', len(bt.sessions))

base = W('QQQ', CAP, puts=~blk); rest = W('QQQ', CAP - SLV, puts=~blk)
res = {'final wheel': f(stats(base))}
for name, t in (('QQQ', 'QQQ'), ('SPY', 'SPY'), ('XSP', x)):
    for w in (0.05, 0.10):
        for m in ((False, True) if name != 'XSP' else (False, True)):
            e = spread(t, w, mark=m).reindex(base.index).ffill()
            tag = f'{name} spread {w:.0%} ' + ('quote marks' if m else 'intrinsic marks')
            res[f'sleeve: {tag}'] = f(stats(e.dropna()))
            res[f'wheel + {tag}'] = f(stats(rest + e.fillna(SLV)))

box = {}
for d in sorted(x.chain)[::5]:
    g, S = x.chain[d], x.close.get(d)
    if S is None:
        continue
    g = g[((g.expiration - d).dt.days.between(30, 60)) & (g.bid > 0) & (g.ask >= g.bid)]
    if g.empty:
        continue
    e = g.expiration[((g.expiration - d).dt.days - 45).abs().idxmin()]; g = g[g.expiration == e]
    c, p = (g[g.right == r].set_index("strike") for r in ("C", "P")) if (g.right == "C").any() else (g[g.right == r].set_index("strike") for r in ("CALL", "PUT"))
    ks = c.index.intersection(p.index)
    if len(ks) < 2:
        continue
    k1, k2 = ks[np.abs(ks - 0.9 * S).argmin()], ks[np.abs(ks - 1.1 * S).argmin()]
    if k2 <= k1:
        continue
    mid = lambda q, k: (q.bid[k] + q.ask[k]) / 2
    cost_mid = mid(c, k1) - mid(c, k2) + mid(p, k2) - mid(p, k1)
    cost_ask = c.ask[k1] - c.bid[k2] + p.ask[k2] - p.bid[k1]
    T = (e - d).days / 365
    box[d] = dict(mid=np.log((k2 - k1) / cost_mid) / T, ask=np.log((k2 - k1) / cost_ask) / T)
box = pd.DataFrame(box).T
r3, ff = bt.rate.reindex(box.index), (fred("DFF") / 100).reindex(box.index, method="ffill")
print(f'box samples {len(box)}: mid {box["mid"].mean():.4f}, at the ask {box["ask"].mean():.4f}, DTB3 {r3.mean():.4f}, DFF {ff.mean():.4f}, '
      f'median box mid - DTB3 {(box["mid"] - r3).median():.4f}')
ffs = ((fred("DFF") / 100).reindex(bt.rate.index, method="ffill") - bt.rate)[bt.rate.index >= '2020-03-02'].mean()
print(f'mean DFF - DTB3 since 2020-03: {ffs:.4f}')
res['cash at T-bills (backtest)'] = res['final wheel']
res['cash at IBKR Pro (DFF - 0.5%, first $10k unpaid)'] = f(stats(W('QQQ', CAP, puts=~blk, cash_spread=ffs - 0.005, cash_free=10000)))
res['cash in SGOV (DTB3 - 0.09%)'] = f(stats(W('QQQ', CAP, puts=~blk, cash_spread=-0.0009)))
res['cash in boxes (DTB3 + median box-mid spread)'] = f(stats(W('QQQ', CAP, puts=~blk, cash_spread=float((box["mid"] - r3).median()))))
print(pd.DataFrame(res).T.round(2).to_string())
