"""Do the flagship's criteria predict returns on large caps? Universe: point-in-time top 100 by market cap at each month end
(engine/.cache/top100_pit.json from top_pit.py 100). Per stock-month: sector accel rank (flagship ranking of config.SECTOR_ETFS),
P/B (cap / latest available equity), 12m share-count growth, A/D divergence (3m A/D up, 3m price down). Scored against the next
1m and 3m returns: monthly rank IC, top-minus-bottom tercile, and a flagship-like book vs the equal-weight top 100.
Not tested: tl_support entry (needs the engine's trendline). Run: deck-stack exec backend -- python engine/experiments/largecap_criteria.py"""
import os, sys, json, django
sys.path[:0] = ['backend', '.']; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rotation.settings'); django.setup()
import numpy as np, pandas as pd
import config, sector_holdings
from core.models import Candle, FinancialReport

top = json.load(open('engine/.cache/top100_pit.json'))
days = pd.to_datetime(sorted(top)); me = pd.Series(days, days).resample('ME').last().dropna()
uni = {m: top[str(d.date())] for m, d in me.items()}
etfs = dict(config.SECTOR_ETFS)
sector = {}
for n, e in etfs.items():
    for t in sector_holdings.get_holdings(n):
        sector.setdefault(t, e)
tk = sorted({t for v in uni.values() for t in v})

def daily(tickers, start='2018-06-01'):
    d = pd.DataFrame.from_records(Candle.objects.filter(ticker__in=tickers, interval='1d', date__gte=start)
                                  .values('ticker', 'date', 'high', 'low', 'close', 'volume'))
    d['date'] = pd.to_datetime(d.date)
    return {c: d.pivot(index='date', columns='ticker', values=c).astype(float) for c in ('high', 'low', 'close', 'volume')}

D = daily(tk); E = daily(sorted(set(etfs.values())))['close']
r = D['close'].pct_change(fill_method=None); r = r.mask(r.abs() > 0.45, 0.0)   # shortcut: >45% daily moves treated as splits (raw closes)
px = (1 + r.fillna(0)).cumprod().where(D['close'].ffill().notna()).resample('ME').last()
mfm = ((D['close'] - D['low']) - (D['high'] - D['close'])) / (D['high'] - D['low']).replace(0, np.nan)
adl = (mfm.fillna(0) * D['volume']).cumsum().resample('ME').last()
ad_div = ((adl - adl.shift(3)) > 0) & (px.pct_change(3) < 0)
etf_m = E.resample('ME').last(); accel = etf_m.pct_change(3) - etf_m.pct_change(3).shift(3)
srank = accel.rank(axis=1, ascending=False)

rep = pd.DataFrame.from_records(FinancialReport.objects.filter(ticker__in=tk).values('ticker', 'period_end', 'avail_date', 'total_equity', 'shares_outstanding'))
from pit_fundamentals import repaired_avail_dates   # raw avail_date can be <= period_end (look-ahead)
rep = rep.dropna(subset=['period_end']); rep['avail_date'] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in rep.groupby('ticker')])
rep = rep.assign(avail_date=pd.to_datetime(rep.avail_date)).sort_values('avail_date')
def pit(field):
    p = rep.dropna(subset=[field]).pivot_table(index='avail_date', columns='ticker', values=field, aggfunc='last')
    return p.reindex(p.index.union(px.index)).ffill(limit=400).reindex(px.index)   # limit is in rows; fine as a staleness cap
eq, sh = pit('total_equity'), pit('shares_outstanding')
cap = D['close'].resample('ME').last() * sh
pb = (cap / eq).where(eq > 0)
g = sh / sh.shift(12); sh_g12 = (g - 1).where((g > 0.55) & (g < 1.8))          # outside: split, not issuance
full = px.index.map(pd.offsets.BMonthEnd().rollback) <= D["close"].index.max()   # partial last month: no forward return
pxf = px.where(pd.Series(full, px.index), axis=0)
f1, f3 = pxf.shift(-1) / px - 1, pxf.shift(-3) / px - 1

rows = []
for m, names in uni.items():
    if m not in px.index:
        continue
    for t in names:
        e = sector.get(t)
        rows.append(dict(m=m, t=t, sec_rank=srank.loc[m].get(e, np.nan) if e and m in srank.index else np.nan,
                         pb=pb.loc[m].get(t, np.nan), sh_g12=sh_g12.loc[m].get(t, np.nan),
                         ad_div=bool(ad_div.loc[m].get(t, False)), f1=f1.loc[m].get(t, np.nan), f3=f3.loc[m].get(t, np.nan)))
P = pd.DataFrame(rows)
print(f"{P.m.min().date()} to {P.m.max().date()}, {P.m.nunique()} months, {len(P)} stock-months; sector known {P.sec_rank.notna().mean():.0%}, "
      f"P/B {P.pb.notna().mean():.0%}, share growth {P.sh_g12.notna().mean():.0%}")

# factor sign: high score = flagship prefers it (top sector, cheap, no issuance, A/D divergence)
fac = {'sector accel (top=best)': -P.sec_rank, 'cheap P/B': -P.pb, 'low share growth': -P.sh_g12, 'A/D divergence': P.ad_div.astype(float)}
print(f"\n{'criterion':26}{'IC 1m':>8}{'t':>6}{'IC 3m':>8}{'top-bot 1m':>12}{'top-bot 3m':>12}")
for name, s in fac.items():
    X = P.assign(s=s)
    out = []
    for h in ('f1', 'f3'):
        ic = X.dropna(subset=['s', h]).groupby('m').apply(lambda x: x.s.rank().corr(x[h].rank()) if x.s.nunique() > 1 else np.nan).dropna()
        out.append(ic)
    def spread(h):
        def one(x):
            x = x.dropna(subset=['s', h])
            if x.s.nunique() < 2: return np.nan
            if x.s.nunique() == 2: return x[x.s == x.s.max()][h].mean() - x[x.s == x.s.min()][h].mean()
            q = x.s.rank(pct=True); return x[q > 2 / 3][h].mean() - x[q <= 1 / 3][h].mean()
        return X.groupby('m').apply(one).mean()
    i1, i3 = out
    print(f"{name:26}{i1.mean():>+8.3f}{i1.mean() / i1.std() * len(i1) ** .5:>6.1f}{i3.mean():>+8.3f}{spread('f1'):>+12.2%}{spread('f3'):>+12.2%}")

# flagship-like book: top-10 sector, cheaper-half P/B within the month's top 100, share growth <= 30%; equal weight, monthly
P['cheap'] = P.groupby('m').pb.rank(pct=True) <= 0.5
book = P[(P.sec_rank <= 10) & P.cheap & ~(P.sh_g12 > 0.30)]
bm, ew = book.groupby('m').f1.mean(), P.groupby('m').f1.mean()
both = pd.DataFrame({'ew': ew.dropna()}); both['book'] = bm.reindex(both.index).fillna(both.ew)   # empty book month: hold the top 100
print(f"months with an empty book: {bm.reindex(both.index).isna().sum()} of {len(both)}")
def st(x): return f"total {(1 + x).prod() - 1:+.0%}, Sharpe {x.mean() / x.std() * 12 ** .5:.2f}, DD {((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min():.0%}"
print(f"\nflagship-like book ({book.groupby('m').size().mean():.0f} names avg): {st(both.book)}")
print(f"equal-weight top 100:              {st(both.ew)}")
h = len(both) // 2
print(f"halves: book {(1 + both.book[:h]).prod() - 1:+.0%} / {(1 + both.book[h:]).prod() - 1:+.0%}, ew {(1 + both.ew[:h]).prod() - 1:+.0%} / {(1 + both.ew[h:]).prod() - 1:+.0%}")

last = P.m.max(); L = P[P.m == last].set_index('t')
print(f"\nscorecard {last.date()} (sector rank of {accel.shape[1]}; P/B pct = rank in top 100, low = cheap)")
print(f"{'tk':7}{'sector':>8}{'rank':>6}{'P/B':>8}{'pct':>6}{'sh 12m':>8}{'A/D div':>9}  passes")
for t in ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA'] + [x for x in book[book.m == last].t if x not in 'AAPL MSFT NVDA AMZN GOOGL META TSLA'.split()]:
    if t not in L.index: print(f"{t:7} not in top 100"); continue
    x = L.loc[t]; pct = L.pb.rank(pct=True).get(t)
    ok = [n for n, c in (('sector', x.sec_rank <= 10), ('cheap', pct <= 0.5), ('no-dil', not x.sh_g12 > 0.30), ('A/D', x.ad_div)) if c]
    print(f"{t:7}{sector.get(t, '-'):>8}{x.sec_rank:>6.0f}{x.pb:>8.1f}{pct:>6.0%}{x.sh_g12:>+8.1%}{'yes' if x.ad_div else 'no':>9}  {', '.join(ok)}")
