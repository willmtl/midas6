"""Buying a put and a call together (long ATM straddle) on the megacaps, on ThetaData EOD chains: buy at the ask, sell at
the bid, strike nearest the raw close on the entry day, first expiry after the exit. Around each report (P = last
session before the news: report day for after-close, the day before for before-open):
  run-up   buy P-5, sell P (catch the implied-vol rise into the report, out before the crush)
  through  buy P, sell P+1 (bet the move beats the price)
  both     buy P-5, sell P+1
  monthly  buy ~30 DTE on each month's first session, sell 15 sessions later (always long vol, no earnings timing)
Per trade return on the premium paid; book = 5% of capital per trade (shortcut: trades of a name don't overlap, names
do; no compounding). Splits inside a trade are not handled (rare at 5-15 sessions)."""
import numpy as np
import pandas as pd
from engine import data

NAMES = ('AAPL', 'MSFT', 'NVDA', 'AMZN', 'META', 'GOOGL', 'AVGO', 'AMD', 'TSLA', 'QQQ')
YEARS = range(2020, 2027)


def straddle(ch, S, d0, d1):   # premium-relative return of the ATM straddle bought at d0's ask, sold at d1's bid
    g0, g1 = ch.get(d0), ch.get(d1)
    if g0 is None or g1 is None or d0 not in S.index: return np.nan
    g0 = g0[g0.expiration > d1]
    if g0.empty: return np.nan
    g0 = g0[g0.expiration == g0.expiration.min()]
    k = g0.strike.iloc[(g0.strike - S[d0]).abs().argmin()]
    a = g0[g0.strike == k].set_index('right')
    b = g1[(g1.expiration == a.expiration.iloc[0]) & (g1.strike == k)].set_index('right')
    if not {'P', 'C'} <= set(a.index) or not {'P', 'C'} <= set(b.index) or (a.ask <= 0).any(): return np.nan
    return (b.bid['P'] + b.bid['C']) / (a.ask['P'] + a.ask['C']) - 1


rows = []
for tk in NAMES:
    ch = {d: g for d, g in pd.concat([data.chain_eod(tk, y) for y in YEARS]).groupby('date')}
    S = data.bars(tk, start='2019-12-01').close
    ss = pd.DatetimeIndex(sorted(ch)).intersection(S.index)
    at = lambda i: ss[i] if 0 <= i < len(ss) else None
    if tk != 'QQQ':
        for _, e in data.earnings(tk).iterrows():
            r = pd.Timestamp(e.report_date)
            i = ss.searchsorted(r, 'right') - 1 if str(e.when).lower().startswith('a') else ss.searchsorted(r) - 1
            if i < 5 or i + 1 >= len(ss) or abs((ss[i] - r).days) > 4: continue
            for k, (a, b) in {'run-up': (i - 5, i), 'through': (i, i + 1), 'both': (i - 5, i + 1)}.items():
                rows.append((tk, k, ss[a], straddle(ch, S, ss[a], ss[b])))
    for d in pd.Series(ss, ss).groupby([ss.year, ss.month]).first():
        i = ss.get_loc(d)
        if at(i + 15) is None: continue
        g = ch[d]; g = g[(g.expiration - d).dt.days.between(25, 45)]
        if g.empty: continue
        sub = {d: g, ss[i + 15]: ch[ss[i + 15]]}
        rows.append((tk, 'monthly', d, straddle(sub, S, d, ss[i + 15])))

T = pd.DataFrame(rows, columns=['tk', 'kind', 'd', 'ret']).dropna()
pd.set_option('display.width', 200)
print('per trade return on premium: n / mean / median / win%  (mean by name, then all names)')
agg = lambda x: f"{len(x):3d} {x.mean() * 100:+6.1f}% {x.median() * 100:+6.1f}% {(x > 0).mean() * 100:3.0f}%"
for k in ('run-up', 'through', 'both', 'monthly'):
    t = T[T.kind == k]
    print(f"{k:8s} ALL {agg(t.ret)} | IS<=2023 {agg(t[t.d <= '2023-12-31'].ret)} | OOS 2024+ {agg(t[t.d > '2023-12-31'].ret)}")
    print('         ' + '  '.join(f"{n} {g.mean() * 100:+.0f}%" for n, g in t.groupby('tk').ret))
    yr = t.groupby(t.d.dt.year).ret.sum() * 0.05 * 100   # book: 5% of capital per trade, no compounding
    print('         book % by year (5% per trade):', yr.round(1).to_dict())
