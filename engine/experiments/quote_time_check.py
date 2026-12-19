"""15:50 ET vs end-of-day (ThetaData EOD, ~16:15) QQQ option quotes, same contracts (user: "what time are you using for
your option spread ... check and retest"), 2026-12-19. Every cached chain5m QQQ file (one session x one expiry, 5-minute
NBBO; the wheel's ~7 DTE expiries) joined to chain_eod on (date, expiration, right, strike); OTM strikes bucketed by
distance from the 16:00 close. Spread = ask - bid; mid gap = EOD mid - 15:50 mid (signed: the underlying's 15:50 -> 16:15
move sits in it); 'gap / half spread' says if the timing error is bigger than a mid fill's slack.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/quote_time_check.py"""
import glob
import pandas as pd
import engine.data as D

S = D.bars('QQQ').set_index('date').close if 'date' in D.bars('QQQ') else D.bars('QQQ').close
S.index = pd.to_datetime(S.index).normalize()
fs = sorted(glob.glob(str(D.ROOT / 'chain5m/QQQ/*.parquet')))
eod = pd.concat(D.chain_eod('QQQ', y) for y in sorted({int(f.split('/')[-1][:4]) for f in fs}))
rows = []
for f in fs:
    a = pd.read_parquet(f)
    for hm in ('15:50', '16:00'):
        b = a[a.timestamp.dt.strftime('%H:%M') == hm].copy()
        b['date'] = b.timestamp.dt.tz_localize(None).dt.normalize(); b['t'] = hm
        rows.append(b[['date', 'expiration', 'right', 'strike', 'bid', 'ask', 't']])
q = pd.concat(rows)
q = q.pivot_table(index=['date', 'expiration', 'right', 'strike'], columns='t', values=['bid', 'ask']).dropna()
q.columns = [f'{v}{t[:2]}{t[3:]}' for v, t in q.columns]
x = q.reset_index().merge(eod[['date', 'expiration', 'right', 'strike', 'bid', 'ask']], on=['date', 'expiration', 'right', 'strike'])
x = x[(x.bid1550 > 0) & (x.bid > 0) & (x.bid1600 > 0)]
x['S'] = x.date.map(S)
x['otm'] = (x.right == 'P') * (1 - x.strike / x.S) + (x.right == 'C') * (x.strike / x.S - 1)
x['b'] = pd.cut(x.otm, [0, 0.02, 0.04, 0.07, 0.12], labels=['0-2%', '2-4%', '4-7%', '7-12%'])
x['m50'], x['m60'], x['mE'] = (x.bid1550 + x.ask1550) / 2, (x.bid1600 + x.ask1600) / 2, (x.bid + x.ask) / 2
x['s50'], x['s60'], x['sE'] = x.ask1550 - x.bid1550, x.ask1600 - x.bid1600, x.ask - x.bid
x['gap'] = x.mE - x.m50
x['era'] = x.date.dt.year.map(lambda y: 'IS 2020-23' if y < 2024 else 'OOS 2024+')
g = x.dropna(subset=['b']).groupby(['era', 'right', 'b'], observed=True)
out = pd.DataFrame({'n': g.size(), 'sessions': g.date.nunique(), 'mid 15:50': g.m50.median(),
                    'spread 15:50': g.s50.median(), 'spread 16:00': g.s60.median(), 'spread EOD': g.sE.median(),
                    'EOD/15:50 spread': (g.sE.median() / g.s50.median()),
                    'mid gap median': g.gap.median(), '|mid gap| median': g.gap.apply(lambda s: s.abs().median()),
                    '|gap| / half spread': g.apply(lambda d: (d.gap.abs() / (d.s50 / 2)).median())}).round(3)
txt = (__doc__.split('\n  deck')[0] + f"\n\n{x.date.nunique()} sessions, {len(x)} contract-days\n\n" + out.to_string())
open('engine/reports/quote_time_check.txt', 'w').write(txt + '\n'); print(txt)
