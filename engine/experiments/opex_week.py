"""OPEX-week effect on SPY and QQQ: (1) weekly returns (last close of the prior week -> last close of the week, split-adj,
not dividend-adj) in the monthly OPEX week (the week of the 3rd Friday) vs the week after vs the other weeks, 1999+;
(2) sell a ~7 DTE 0.20d put at the close of the prior week's last session (bid), settled at intrinsic on its expiry,
P&L in % of spot, labelled by the week it covers: always vs only OPEX week vs only the week after.
Columns all | IS <= 2023 | OOS 2024+ (equity part also 1999-2019 vs 2020+).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/opex_week.py"""
import dataclasses, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config


def stats(x):
    x = pd.Series(x, dtype=float).dropna()
    return f"{len(x):5d} {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)):+.1f} win {(x > 0).mean() * 100:3.0f}%"


def label(sess):
    """Per session: 'opex' in the week of the month's 3rd Friday, 'after' the week after, else 'other'."""
    wk = sess.to_period('W')
    third = {(y, m): pd.Timestamp(y, m, 1) + pd.offsets.WeekOfMonth(week=2, weekday=4) for y, m in zip(sess.year, sess.month)}
    opex = {pd.Timestamp(f).to_period('W') for f in third.values()}
    return pd.Series(np.where(wk.isin(opex), 'opex', np.where((wk - 1).isin(opex), 'after', 'other')), index=sess)


print('== weekly returns %, by week type')
for tk in ('SPY', 'QQQ'):
    a = data.bars(tk, '1999-03-10')['adj_close']
    lab = label(a.index)
    w = pd.DataFrame({'ret': a.groupby(a.index.to_period('W')).last().pct_change() * 100,
                      'lab': lab.groupby(a.index.to_period('W')).first()}).dropna()
    if a.index[-1].dayofweek < 4:        # unfinished last week (data ends on a Monday): not a full weekly return
        w = w.iloc[:-1]
    yr = w.index.year
    for k in ('opex', 'after', 'other'):
        s = w[w.lab == k].ret
        print(f'  {tk} {k:5s} all {stats(s)} | <=2019 {stats(s[yr[w.lab == k] <= 2019])} | 2020+ {stats(s[yr[w.lab == k] >= 2020])}')
    print(f'  {tk} since {a.index[0].date()}')

print('\n== short 7 DTE 0.20d put, % of spot per trade')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
for tk in ('SPY', 'QQQ'):
    t = bt.t[tk]; S = t.close; sess = pd.DatetimeIndex([d for d in bt.sessions if d in S.index])
    lab = label(sess)
    last = pd.Series(sess, index=sess).groupby(sess.to_period('W')).max()
    rows = []
    for d in last.values[:-1]:
        d = pd.Timestamp(d)
        p = pick(t.surface(d, 'P', bt.rate[d]), 0.20, 7, (0.10, 0.30), bt.cfg.costs)
        if p is None or p.expiration > S.index[-1] or any(d < x <= p.expiration for x in t.splits):
            continue
        nxt = sess[sess > d][0]
        se = S[:p.expiration].iloc[-1]   # expiry on a holiday: settle on the previous session
        rows.append(dict(lab=lab[nxt], oos=nxt.year >= 2024, pnl=(p.bid - max(p.strike - se, 0)) / S[d] * 100))
    r = pd.DataFrame(rows)
    for k, m in (('always', r.lab.notna()), ('opex', r.lab == 'opex'), ('after', r.lab == 'after'), ('other', r.lab == 'other')):
        s = r[m]
        print(f'  {tk} {k:6s} all {stats(s.pnl)} | IS {stats(s[~s.oos].pnl)} | OOS {stats(s[s.oos].pnl)} | sum/yr {s.pnl.sum() / 6.8:+.2f}')
