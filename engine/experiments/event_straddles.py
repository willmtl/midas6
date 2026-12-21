"""Is macro-event vol mispriced? Buy (or sell) the SPY / QQQ ATM straddle at the close before a scheduled FOMC decision or
CPI release, close it at the event day's close. Nearest expiry >= event + 2 days; long buys at the ask and sells at the
bid, short the reverse; mid = gross mid to mid. P&L in % of the entry premium. Control: the same one-night trade on
every other session pair one calendar day apart (no event on either day). IS <= 2023, OOS 2024+.
CPI dates are hardcoded 2020-2025 (BLS/FRED calendars unreachable from the container; 2026 left out, not verified).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/event_straddles.py"""
import numpy as np, pandas as pd
from engine import data

FOMC = """2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09""".split()   # scheduled only
CPI = """2020-01-14 2020-02-13 2020-03-11 2020-04-10 2020-05-12 2020-06-10 2020-07-14 2020-08-12 2020-09-11 2020-10-13 2020-11-12 2020-12-10
2021-01-13 2021-02-10 2021-03-10 2021-04-13 2021-05-12 2021-06-10 2021-07-13 2021-08-11 2021-09-14 2021-10-13 2021-11-10 2021-12-10
2022-01-12 2022-02-10 2022-03-10 2022-04-12 2022-05-11 2022-06-10 2022-07-13 2022-08-10 2022-09-13 2022-10-13 2022-11-10 2022-12-13
2023-01-12 2023-02-14 2023-03-14 2023-04-12 2023-05-10 2023-06-13 2023-07-12 2023-08-10 2023-09-13 2023-10-12 2023-11-14 2023-12-12
2024-01-11 2024-02-13 2024-03-12 2024-04-10 2024-05-15 2024-06-12 2024-07-11 2024-08-14 2024-09-11 2024-10-10 2024-11-13 2024-12-11
2025-01-15 2025-02-12 2025-03-12 2025-04-10 2025-05-13 2025-06-11 2025-07-15 2025-08-12 2025-09-11 2025-10-24 2025-12-18""".split()
EVENTS = {'FOMC': pd.to_datetime(FOMC), 'CPI': pd.to_datetime(CPI)}
ALL_EV = set(EVENTS['FOMC']) | set(EVENTS['CPI'])

rows = []
for tk in ('SPY', 'QQQ'):
    S = data.bars(tk, '2019-06-01').close
    by_day = dict(tuple(pd.concat([data.chain_eod(tk, y) for y in range(2020, 2027)]).groupby('date')))
    sess = [d for d in S.index if d in by_day]

    def trade(d0, d1):
        g0, g1 = by_day[d0], by_day[d1]
        exps = np.sort(g0.expiration[g0.expiration >= d1 + pd.Timedelta(days=2)].unique())
        if not len(exps):
            return None
        g0 = g0[g0.expiration == exps[0]]
        k = g0.strike.iloc[(g0.strike - S[d0]).abs().argmin()]
        e = g0[g0.strike == k].set_index('right'); x = g1[(g1.expiration == exps[0]) & (g1.strike == k)].set_index('right')
        if not {'P', 'C'} <= set(e.index) or not {'P', 'C'} <= set(x.index) or (e.bid <= 0).any():
            return None
        e, x = e.loc[['P', 'C']].sum(numeric_only=True), x.loc[['P', 'C']].sum(numeric_only=True)
        return dict(long=(x.bid - e.ask) / e.ask * 100, short=(e.bid - x.ask) / e.bid * 100,
                    mid=(x.bid + x.ask - e.bid - e.ask) / (e.bid + e.ask) * 100, move=abs(S[d1] / S[d0] - 1) * 100)

    for i in range(1, len(sess)):
        d0, d1 = sess[i - 1], sess[i]
        kind = next((k for k, v in EVENTS.items() if d1 in v), None)
        if kind is None and ((d1 - d0).days != 1 or d0 in ALL_EV or d1 in ALL_EV or d1.year > 2025):   # no CPI dates for 2026
            continue
        r = trade(d0, d1)
        if r:
            rows.append(dict(tk=tk, kind=kind or 'control', date=d1, **r))

r = pd.DataFrame(rows)
r['half'] = np.where(r.date.dt.year <= 2023, 'IS', 'OOS')
t = lambda s: s.mean() / s.std() * np.sqrt(len(s))
out = []
for (tk, kind, half), g in list(r.groupby(['tk', 'kind', 'half'])) + [((tk, kind, 'all'), g) for (tk, kind), g in r.groupby(['tk', 'kind'])]:
    out.append(dict(tk=tk, kind=kind, half=half, n=len(g), move=g.move.mean(), mid=g['mid'].mean(), t_mid=t(g['mid']),
                    long=g['long'].mean(), t_long=t(g['long']), long_win=(g['long'] > 0).mean() * 100,
                    short=g['short'].mean(), t_short=t(g['short']), short_win=(g['short'] > 0).mean() * 100))
print('one-night ATM straddle, % of entry premium; move = mean |close-to-close| %')
print(pd.DataFrame(out).sort_values(['tk', 'kind', 'half']).round(2).to_string(index=False))
