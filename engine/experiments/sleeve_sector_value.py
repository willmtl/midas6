"""Sector sleeve that buys stocks: when the sector rule (sleeve_sectors.py) takes a sector, buy its cheapest stock(s) by
price-to-book instead of the ETF, picked at entry and held while the sector is held. Point in time: holdings from SEC
N-PORT (engine/.cache/nport_rosters.json, copy of .data/nport_rosters.json, used 60 days after the quarter end), book
value and shares from FinancialReport on avail_date, P/B on the as-traded price (price_basis), returns on adjusted Candle closes.
Run: deck-stack exec backend -- sh -c 'cd /app && PYTHONPATH=/app:/app/backend python engine/experiments/sleeve_sector_value.py'"""
import os, json
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import pandas as pd
from core.models import Candle, FinancialReport
from engine.experiments.sleeve_sectors import slots, NG, N3, LOW, DEEP, X0, G, R, sess, rw, e, eq, f, yr, IS, OOS, SEC

RO = {k: sorted((pd.Timestamp(p) + pd.Timedelta(days=60), v) for p, v in d.items())
      for k, d in json.load(open('engine/.cache/nport_rosters.json')).items() if k in SEC}
TK = sorted({t for k in RO for _, v in RO[k] for t in v})
rows = [r for i in range(0, len(TK), 200) for r in Candle.objects.filter(ticker__in=TK[i:i + 200], interval='1d', date__gte='2019-06-01').values_list('ticker', 'date', 'close')]
C = pd.DataFrame(rows, columns=['t', 'd', 'c']).assign(d=lambda x: pd.to_datetime(x.d)).pivot_table('c', 'd', 't').reindex(sess).ffill(limit=5)
fr = pd.DataFrame(list(FinancialReport.objects.filter(ticker__in=list(C.columns), shares_outstanding__gt=0).values_list('ticker', 'period_end', 'avail_date', 'shares_outstanding', 'total_equity')),
                  columns=['t', 'p', 'a', 'sh', 'eq']).dropna(subset=['p'])
from pit_fundamentals import repaired_avail_dates   # raw avail_date can be <= period_end (look-ahead); per ticker (frequency floor)
fr['a'] = pd.concat([repaired_avail_dates(x.p, x.a) for _, x in fr.groupby('t')])
fr = fr.assign(a=lambda x: pd.to_datetime(x.a)).dropna().sort_values(['a', 'p']).drop(columns='p').drop_duplicates(['t', 'a'], keep='last')
asof = lambda col: fr.pivot_table(col, 'a', 't').reindex(sess.union(fr.a.unique())).ffill().reindex(sess)
from price_basis import as_traded_close   # as-traded price: split-adjusted C x as-reported shares makes future splitters look cheap
PB = as_traded_close(C) * asof('sh') / asof('eq').where(lambda x: x > 0)   # price-to-book, positive equity only
# shortcut: bad candle prints can fake a huge daily move; capped at +-50%, delisted days earn 0
RA = pd.concat([R, C.pct_change(fill_method=None).clip(-0.5, 0.5).fillna(0)], axis=1)
print(f'rosters {len(TK)} tickers, {C.shape[1]} with candles, {PB.notna().any().sum()} with P/B')

def cheap(m):   # the m lowest-P/B roster names of sector k known at d, else the ETF
    def pick(d, k):
        ros = next((v for a, v in reversed(RO[k]) if a <= d), [])
        p = PB.loc[d, [t for t in ros if t in PB.columns]].dropna()
        return tuple(p[p > 0].nsmallest(m).index) or (k,)
    return pick

RULES = {'DD/RSI entry, top 3, parked exit': (N3, X0, None, 3), 'just green, lowest 20d RSI, top 3, parked exit': (NG, X0, LOW, 3),
         'just green, deepest below 52w high, top 1, exit on red DD': (NG, ~G, DEEP, 1)}
from engine.experiments.sleeve_sectors import D
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"{'wheel alone':66s} {f(e)} | {f(e[IS])} | {f(e[OOS])}  2022 {yr(e).get(2022):5.1f}")
for rn, (n_, x_, p_, n) in RULES.items():
    for bn, pk in (('ETF', None), ('cheapest P/B stock', cheap(1)), ('3 cheapest P/B stocks', cheap(3))):
        r, last = slots(n_, x_, D if p_ is None else p_, n=n, **({'pick': pk, 'RA': RA} if pk else {}))
        print(f"{rn + ' -> ' + bn:66s} sleeve {f(eq(r))}  corr {r.corr(rw):4.2f}  2022 {yr(eq(r)).get(2022):5.1f}  now {last}")
        m = eq(0.8 * rw + 0.2 * r)
        print(f"{'':4s}20% mix{'':57s} {f(m)} | {f(m[IS])} | {f(m[OOS])}  2022 {yr(m).get(2022):5.1f}")
# trade list of the best variant: lowest 20d RSI sector, top 3, parked exit -> cheapest P/B stock (fills at the next close, returns incl. no dividends)
r, _ = slots(NG, X0, LOW, n=3, pick=cheap(1), RA=RA)
pos, rows, open_ = r.attrs['pos'], [], {}
for i, x in enumerate(pos[:-1]):
    d1 = sess[min(i + 1, len(sess) - 1)]
    for k, ts in x - (pos[i - 1] if i else frozenset()): open_[(k, ts)] = d1
    for k, ts in pos[i - 1] - x if i else (): rows.append((k, ts, open_.pop((k, ts)), d1))
rows += [(k, ts, d0, None) for (k, ts), d0 in open_.items()]
PX = (1 + RA).cumprod()
for k, ts, d0, d1 in sorted(rows, key=lambda t: t[2]):
    ret = PX.loc[d1 or sess[-1], list(ts)].mean() / PX.loc[d0, list(ts)].mean() - 1
    print(f"{k:5s} {','.join(ts):6s} {d0.date()} -> {d1.date() if d1 else 'open      '}  {ret * 100:+7.1f}%")
