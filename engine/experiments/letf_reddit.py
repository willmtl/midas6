"""r/LETFs favourites on the real ETFs (total return: income_etfs.total_return adds the cash dividends that the
split-only adj_close leaves out, ~3-4%/yr for BIL/AGG/ZROZ/TMF; signals also read the total-return QQQ series):
 sma200  - QQQ close > its 200-day SMA: hold TQQQ (or QLD), else BIL; decided at the close, traded next close.
 voteK2  - 1t7q8or "426-config winner": >= 2 of {QQQ > SMA250, QQQ > SMA100, 21d realized vol < 40%,
           AR(1) of 30 daily returns > 0} at month end -> 100% QLD next month, else ZROZ.
 hfea    - 55% UPRO / 45% TMF, quarterly rebalance.
 9sig    - 60/40 TQQQ/AGG; each quarter end the TQQQ target = last target x 1.09: sell the excess into AGG or buy the
           shortfall from AGG (AGG capped at what's there). Simplified: no "30 down" rule.
Benchmarks: QQQ, QLD, TQQQ buy-hold. 1 bp a side. Columns 2017+ | <2021 | 2021+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/letf_reddit.py"""
import numpy as np
import pandas as pd
from engine import data, metrics
from engine.experiments.income_etfs import total_return

COST = 1e-4
TK = ('QQQ', 'QLD', 'TQQQ', 'UPRO', 'TMF', 'BIL', 'AGG', 'ZROZ')
px = pd.DataFrame({t: total_return(t, '2015-10-01')[0] for t in TK}).dropna()   # with dividends: adj_close is split-only (BIL/AGG/ZROZ/TMF are mostly yield)
r = px.pct_change().fillna(0)
q = px.QQQ


def run(w):
    """Daily target weights decided at the close, traded at the next close, cost on turnover."""
    w = w.reindex(r.index).ffill().fillna(0)
    held = w.shift(2).fillna(0)
    return (held * r[w.columns]).sum(axis=1) - held.diff().abs().sum(axis=1).fillna(0) * COST


def rebal(weights, every):
    """Fixed weights, rebalanced on the last session of each `every` period, drifting in between."""
    ends = set(r.groupby(r.index.to_period(every)).tail(1).index)
    v = pd.Series(weights, dtype=float); out = []
    for d in r.index:
        v = v * (1 + r.loc[d, v.index])
        out.append(v.sum() - 1)
        tot = v.sum()
        if d in ends:
            new = pd.Series(weights) * tot
            tot -= (new - v).abs().sum() * COST
            v = pd.Series(weights) * tot
            out[-1] = tot - 1                                # the day's return net of the rebalance cost
        v = v / v.sum()                                     # keep the book normalised to 1 each day
    return pd.Series(out, index=r.index)


def ninesig():
    v = pd.Series({'TQQQ': .6, 'AGG': .4}); target, out = .6, []
    ends = set(r.groupby(r.index.to_period('Q')).tail(1).index)
    for d in r.index:
        before = v.sum()
        v = v * (1 + r.loc[d, v.index])
        out.append(v.sum() / before - 1)
        if d in ends:
            target *= 1.09
            move = v.TQQQ - target                           # > 0 sell TQQQ into AGG, < 0 buy from AGG
            move = max(move, -v.AGG)
            v = v + pd.Series({'TQQQ': -move, 'AGG': move}) - abs(move) * COST * pd.Series({'TQQQ': 0, 'AGG': 1})
            target = v.TQQQ
            out[-1] = v.sum() / before - 1                   # net of the rebalance cost
    return pd.Series(out, index=r.index)


up = q > q.rolling(200).mean()
strat = {}
for lev in ('TQQQ', 'QLD'):
    strat[f'sma200 {lev}'] = run(pd.DataFrame({lev: up.astype(float), 'BIL': (~up).astype(float)}))
rv = r.QQQ.rolling(21).std() * np.sqrt(252)
ar1 = r.QQQ.rolling(30).apply(lambda x: pd.Series(x).autocorr(), raw=True)
votes = (q > q.rolling(250).mean()).astype(int) + (q > q.rolling(100).mean()) + (rv < .40) + (ar1 > 0)
on = (votes >= 2).where(r.index.isin(r.groupby(r.index.to_period('M')).tail(1).index)).ffill().fillna(False).astype(bool)
strat['voteK2 QLD/ZROZ'] = run(pd.DataFrame({'QLD': on.astype(float), 'ZROZ': (~on).astype(float)}))
strat['hfea 55/45'] = rebal({'UPRO': .55, 'TMF': .45}, 'Q')
strat['9sig'] = ninesig()
for t in ('QQQ', 'QLD', 'TQQQ'):
    strat[f'B&H {t}'] = r[t]

start = r.index[r.index < '2017'][-1]                    # base = last 2016 close; SMA250 warm by then
y21 = r.index[r.index < '2021'][-1]
print(f"from {start.date()}; wheel live reference CAGR 31.31%")
for name, x in strat.items():
    line, e = f"{name:16s}", (1 + x).cumprod()
    for part, m in (('all', slice(start, None)), ('<2021', slice(start, '2020-12-31')), ('2021+', slice(y21, None))):
        s = metrics.stats(e[m])                              # each window starts at its base (prior close)
        line += f" | {part:5s} CAGR {s['cagr']*100:5.1f}% Shp {s['sharpe']:.2f} DD {s['max_dd']*100:6.1f}%"
    print(line)
