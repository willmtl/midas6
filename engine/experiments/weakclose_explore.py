"""Weak gap-up close candidate (gap up, clv < 0.2, VIX up -> buy at the close; candidates_lever.py: TQQQ 30.7% / Sh 0.97 /
DD -33.9, 2010+, idle cash at T-bill), explored:
1. Exits (QQQ signal, traded in TQQQ, 2010+): hold 1-10 sessions, out at the first QQQ up close (max 10), hold 5 with a
   QQQ stop -3% / -5% from the entry close (checked on closes). By-year table for hold 5.
2. Tradeable MOC: the signal from 5-minute bars at 15:50 (QQQ gap from the prior close, clv of the 15:45 bar's close in
   the day's range so far; VIX up proxied by VIXY 15:45 close > VIXY prior-day last bar, no intraday VIX) -> buy TQQQ at
   the 15:55 bar open, hold 5. Agreement with the close signal; book vs the close-signal book on the same days (2017+).
3. Options instead (QQQ chains, 2020-03+): the next session's 15:50 quotes after the signal close (the backtest chains are 15:50
   NBBO, before the 16:00 close and VIX close the signal needs), sell a 0.30-delta put ~7 DTE at the bid, or buy a
   0.50-delta call ~7 DTE at the ask, settled at intrinsic on expiry; vs the same trade on every session (unconditional).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/weakclose_explore.py"""
import dataclasses
import numpy as np, pandas as pd
import yfinance as yf
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config

px = yf.download(['QQQ', 'TQQQ', '^VIX'], start='2009-06-01', auto_adjust=True, progress=False)
o, h, l, c = (px[k] for k in ('Open', 'High', 'Low', 'Close'))
ret = c.pct_change().fillna(0)
tb = yf.download('^IRX', start='2009-06-01', progress=False, multi_level_index=False)['Close'].reindex(c.index).ffill() / 100 / 252
COST = 0.0002
sig = (o.QQQ > c.QQQ.shift()) & ((c.QQQ - l.QQQ) / (h.QQQ - l.QQQ) < .2) & (c['^VIX'] > c['^VIX'].shift())
sh = lambda r: r.mean() / r.std() * np.sqrt(252)


def stats(r, pos, start='2010'):
    r, pos = r[start:], pos[start:]
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    return (f"{100 * (eq.iloc[-1] ** (1 / yrs) - 1):6.1f}% Sh {sh(r):5.2f} DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():6.1f}% "
            f"in {100 * (pos > 0).mean():3.0f}% n {int((pos.diff() > 0).sum())}")


def book(pos, inst='TQQQ'):
    return pos * ret[inst] + (1 - pos) * tb - COST / 2 * pos.diff().abs().fillna(0)


def positions(rule, hold=5, stop=None):
    pos, q = pd.Series(0.0, c.index), c.QQQ.to_numpy()
    s = sig.to_numpy()
    i = 0
    while i < len(q):
        if not s[i]:
            i += 1; continue
        j = i + 1
        while j < len(q) and j - i <= (10 if rule == 'upclose' else hold):
            pos.iloc[j] = 1.0
            if rule == 'upclose' and q[j] > q[j - 1]:
                break
            if stop and q[j] / q[i] - 1 <= -stop:
                break
            if s[j] and rule == 'hold':  # a new signal restarts the hold
                i = j
            j += 1
        i = j if j > i + 1 else i + 1
    return pos


print("1. exits, QQQ signal -> TQQQ, idle cash at T-bill, 2010+ (CAGR Sharpe DD exposure trades)")
for name, pos in [(f'hold {n}', positions('hold', n)) for n in (1, 2, 3, 5, 7, 10)] + \
                 [('first up close (max 10)', positions('upclose'))] + \
                 [(f'hold 5, QQQ stop -{int(100 * s)}%', positions('hold', 5, s)) for s in (.03, .05)]:
    print(f"  {name:24s} {stats(book(pos), pos)} | 2020+ {stats(book(pos), pos, '2020')}")
pos5 = positions('hold', 5)
r5 = book(pos5)['2010':]
print("  hold 5 by year %: " + " ".join(f"{y}:{100 * ((1 + r).prod() - 1):+.0f}" for y, r in r5.groupby(r5.index.year)))
bh = ret.TQQQ['2010':]
print("  TQQQ B&H by year %: " + " ".join(f"{y}:{100 * ((1 + r).prod() - 1):+.0f}" for y, r in bh.groupby(bh.index.year)))

# 2. MOC signal at 15:50
print("\n2. signal at 15:50 from 5-min bars (VIXY proxy for VIX), TQQQ bought at the 15:55 open, hold 5, 2017+")
days = c.index[c.index >= '2017-01-03']
rows = []
for k, d in enumerate(days):
    try:
        b = data.bars_5m('QQQ', f'{d:%Y-%m-%d}')
    except Exception:
        continue
    if b is None or len(b) < 70:
        continue
    pc = data.bars_5m('QQQ', f'{days[k - 1]:%Y-%m-%d}') if k else None
    if pc is None or not len(pc):
        continue
    u = b[b.index.strftime('%H:%M') <= '15:45']
    clv = (u.close.iloc[-1] - u.low.min()) / (u.high.max() - u.low.min())
    if not (b.open.iloc[0] > pc.close.iloc[-1] and clv < .2):
        rows.append(dict(d=d, sig50=False)); continue
    try:
        v, vp, tq = (data.bars_5m(t, f'{x:%Y-%m-%d}') for t, x in (('VIXY', d), ('VIXY', days[k - 1]), ('TQQQ', d)))
    except Exception:
        continue
    v = v[v.index.strftime('%H:%M') <= '15:45']
    t55 = tq[tq.index.strftime('%H:%M') == '15:55']
    if not len(v) or not len(vp) or not len(t55):
        continue
    rows.append(dict(d=d, sig50=bool(v.close.iloc[-1] > vp.close.iloc[-1]), day0=tq.close.iloc[-1] / t55.open.iloc[0] - 1))
m = pd.DataFrame(rows).set_index('d')
s50, sc = m.sig50, sig.reindex(m.index).fillna(False)
print(f"  days {len(m)}: close signal {int(sc.sum())}, 15:50 signal {int(s50.sum())}, both {int((s50 & sc).sum())}")
pos = pd.Series(0.0, c.index)
d0 = pd.Series(0.0, c.index)
for d in m.index[s50.to_numpy()]:
    i = c.index.get_loc(d)
    pos.iloc[i + 1:i + 6] = 1.0
    if pos.iloc[i] == 0:   # already held: no second day-0 position
        d0.iloc[i] = m.day0[d]
r = book(pos) + d0 - COST * (d0 != 0)
print(f"  15:50 signal           {stats(r, pos, '2017')}")
pc5 = pos5.copy()
print(f"  close signal (same yrs) {stats(book(pc5), pc5, '2017')}")

# 3. options entered the next session (chains are 15:50 quotes; the signal needs the 16:00 close)
print("\n3. options the session after the signal close (15:50 quotes), QQQ 2020-03+: per trade mean (t) | unconditional every session")
bt = Backtest(dataclasses.replace(Config(), universe=('QQQ',)), '2020-03-02')
t = bt.t['QQQ']; S = t.close; sess = [d for d in bt.sessions if d in S.index]
out = []
for i, d in enumerate(sess):
    if i + 1 >= len(sess) or sess[i + 1] in t.splits:
        continue
    e = sess[i + 1]   # 15:50 chains: enter the session after the signal close (same-day quotes predate the close)
    for r_, dl in (('P', .30), ('C', .50)):
        s = t.surface(e, r_, bt.rate[e])
        p = pick(s, dl, 7, (dl - .1, dl + .1), bt.cfg.costs) if s is not None else None
        if p is None or pd.Timestamp(p.expiration) > sess[-1]:   # expiry past the data: no settle
            continue
        k = np.searchsorted(sess, p.expiration, side='right') - 1
        if k <= i + 1:
            continue
        x = S[sess[k]]
        if r_ == 'P':
            v = (p.bid - max(p.strike - x, 0) - .0065) / p.strike  # cash-secured, return on strike
        else:
            v = (max(x - p.strike, 0) - p.ask - .0065) / p.ask  # return on premium
        out.append(dict(d=d, kind=r_, v=v, i=i + 1, days=k - i - 1, sig=bool(sig.get(d, False))))
op = pd.DataFrame(out)
for kind, name in (('P', 'sell 0.30d put ~7 DTE (% of strike)'), ('C', 'buy 0.50d call ~7 DTE (% of premium)')):
    x = op[op.kind == kind]
    ne = lambda y: min(len(y), (y.i.max() - y.i.min() + y.days.mean()) / y.days.mean())   # overlapping holds: ~non-overlapping count
    f = lambda y: f"{100 * y.v.mean():+.2f}% (t {y.v.mean() / y.v.std() * np.sqrt(ne(y)):+.1f}, n {len(y)}, hit {(y.v > 0).mean():.0%})"
    print(f"  {name:38s} signal {f(x[x.sig])} | every session {f(x)}")
