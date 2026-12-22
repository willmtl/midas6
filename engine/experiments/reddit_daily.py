"""Two daily-bar Reddit setups, long only, trade at the signal day's close, 1 bp per side.
 ibs   - r/Daytrading 1rktyiu "70% win rate": enter when close < max(high,10) - 2.5 * (mean(high,25) - mean(low,25)) and
         IBS = (close-low)/(high-low) < 0.3; exit when close > yesterday's high. Also the plain IBS < 0.2 -> hold one day.
         SPY QQQ IWM DIA; vs buy-hold, and vs buy-hold scaled to the same exposure (cash earns 0).
 ema   - r/Daytrading 1l7m5x2 "simplest swing": close crosses above EMA200, not near the high (close < 0.95 x 252d max),
         'trending up' = close > close 5 sessions ago. 60 liquid large caps (today's names: survivorship flatters both
         the event and the control). Forward 10/20-session return minus the same stock's unconditional mean.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/reddit_daily.py"""
import numpy as np
import pandas as pd
from engine import data, metrics
from engine.experiments.income_etfs import total_return

START, COST = '2010-01-01', 1e-4


def bars(tk):
    b = data.bars(tk, start=START)
    k = b.adj_close / b.close   # split-adjust OHLC
    return pd.DataFrame({c: b[c] * k for c in ('open', 'high', 'low', 'close')})


def run(b, entry, exit_):
    """Daily strategy returns: in from the close of an entry day to the close of the exit day."""
    pos, held = np.zeros(len(b)), False
    for i in range(len(b)):
        held = (not exit_.iloc[i]) if held else bool(entry.iloc[i])
        pos[i] = held
    pos = pd.Series(pos, b.index)
    r = b.tr.pct_change().fillna(0)   # with dividends
    return pos.shift().fillna(0) * r - pos.diff().abs().fillna(0) * COST, pos


def show(name, r, pos, bh, trades):
    eq = (1 + r).cumprod(); s = metrics.stats(eq)
    expo = pos.mean(); bs = metrics.stats((1 + bh * expo).cumprod())
    print(f"  {name:12s} CAGR {s['cagr'] * 100:5.1f}% Shp {s['sharpe']:4.2f} DD {s['max_dd'] * 100:6.1f}% expo {expo * 100:3.0f}% "
          f"trades {len(trades):4d} win {(trades > 0).mean() * 100:3.0f}% | B&H at same expo CAGR {bs['cagr'] * 100:5.1f}% "
          f"Shp {bs['sharpe']:4.2f} DD {bs['max_dd'] * 100:6.1f}%")


def trade_rets(r, pos):
    ids = (pos.diff() == 1).cumsum()[pos.shift().fillna(0) == 1]
    return r.loc[ids.index].groupby(ids).apply(lambda x: (1 + x).prod() - 1)


print("== IBS mean reversion (1rktyiu); halves split at 2021")
for tk in ('SPY', 'QQQ', 'IWM', 'DIA'):
    b = bars(tk).assign(tr=lambda x: total_return(tk, START)[0].reindex(x.index))
    ibs = (b.close - b.low) / (b.high - b.low).replace(0, np.nan)
    band = b.high.rolling(10).max() - 2.5 * (b.high.rolling(25).mean() - b.low.rolling(25).mean())
    bh = b.tr.pct_change().fillna(0)
    s = metrics.stats((1 + bh).cumprod())
    print(f"{tk} {b.index[0]:%Y-%m}..  B&H CAGR {s['cagr'] * 100:5.1f}% Shp {s['sharpe']:4.2f} DD {s['max_dd'] * 100:6.1f}%")
    for name, en, ex in (('reddit', (b.close < band) & (ibs < .3), b.close > b.high.shift()),
                         ('ibs<0.2 1d', ibs < .2, pd.Series(True, b.index))):
        r, pos = run(b, en, ex)
        for part, m in (('all', slice(None)), ('<2021', slice(None, '2020-12-31')), ('2021+', slice('2020-12-31', None))):   # from the 2020 close: stats() keeps the first 2021 return
            show(f"{name} {part}", r[m], pos[m], bh[m], trade_rets(r[m], pos[m]))

print("\n== EMA200 break (1l7m5x2), forward return minus the stock's unconditional mean, %")
NAMES = ('AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO AMD NFLX COST JPM V MA UNH HD PG XOM CVX LLY ABBV MRK PEP KO WMT BAC '
         'DIS ADBE CRM ORCL INTC CSCO QCOM TXN MU AMAT LRCX PYPL SHOP UBER ABNB COIN PLTR SNOW CRWD PANW NOW INTU BA CAT '
         'GE GS MS NKE SBUX MCD T VZ ISRG').split()
ev = []
for tk in NAMES:
    try:
        b = bars(tk)
    except Exception as e:
        print(tk, 'skip', e); continue
    c = b.close; e200 = c.ewm(span=200, adjust=False).mean()
    sig = (c > e200) & (c.shift() <= e200.shift()) & (c < .95 * c.rolling(252).max()) & (c > c.shift(5))
    sig.iloc[:252] = False
    for h in (10, 20):
        fwd = c.shift(-h) / c - 1
        last = -10 ** 9   # EMA200 whipsaws re-fire within h: keep a name's breaks >= h sessions apart
        for p in np.flatnonzero(sig.to_numpy(dtype=bool)):
            if not np.isnan(fwd.iat[p]) and p - last >= h:
                ev.append(dict(tk=tk, d=c.index[p], h=h, x=fwd.iat[p] - fwd.mean())); last = p
ev = pd.DataFrame(ev)
for h, x in ev.groupby('h'):
    for part, m in (('all', x.d > '1900'), ('<2021', x.d < '2021'), ('2021+', x.d >= '2021')):
        y = x[m].x * 100
        # t clustered loosely by month (events bunch in rebounds)
        mo = y.groupby(x[m].d.dt.to_period('M')).mean()
        print(f"  {h:2d}d {part:6s} n {len(y):4d} excess {y.mean():+5.2f}% t(month) {mo.mean() / mo.std() * np.sqrt(len(mo)):+4.1f} "
              f"win {(x[m].x > 0).mean() * 100:3.0f}%")
