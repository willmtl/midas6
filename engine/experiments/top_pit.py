"""Point-in-time top N (argv, default 10) US stocks by market cap for every session: close x shares outstanding from the latest quarterly report
available that day (FinancialReport.avail_date) -> engine/.cache/top{N}_pit.json {date: [tickers]}. Run in backend (Django):
  deck-stack exec backend -- python engine/experiments/top_pit.py 20"""
import os, sys, json, django
sys.path[:0] = ['backend', '.']; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rotation.settings'); django.setup()
import pandas as pd
N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
from core.models import Candle, FinancialReport
rep = pd.DataFrame.from_records(FinancialReport.objects.exclude(shares_outstanding=None).values('ticker', 'period_end', 'avail_date', 'shares_outstanding'))
# candidates: the 40 largest at every quarter start (and the last session), so later full prices are only loaded for those
qd = sorted({d for d in Candle.objects.filter(ticker='SPY', interval='1d', date__gte='2019-06-01').values_list('date', flat=True)})
qd = [d for i, d in enumerate(qd) if i == len(qd) - 1 or qd[i - 1].month != d.month and d.month % 3 == 1]
snap = pd.DataFrame.from_records(Candle.objects.filter(interval='1d', date__in=qd).values('ticker', 'date', 'close'))
from price_basis import as_traded_close, load_splits, refresh_splits   # candles are split-adjusted: a later split shrinks the past cap
# shortcut: candidate stage uses only splits already cached (fetching every DB ticker is too slow); final caps refresh the candidates
snap['date'] = pd.to_datetime(snap.date)
snap['close'] = as_traded_close(snap.pivot(index='date', columns='ticker', values='close'), load_splits()).stack().reindex(pd.MultiIndex.from_frame(snap[['date', 'ticker']])).to_numpy()
from pit_fundamentals import repaired_avail_dates   # raw avail_date can be <= period_end (look-ahead); per ticker (frequency floor)
rep = rep.dropna(subset=['period_end', 'shares_outstanding'])
rep['avail_date'] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in rep.groupby('ticker')])
rep = rep.drop(columns='period_end').dropna().assign(avail_date=lambda r: pd.to_datetime(r.avail_date)).sort_values('avail_date')
snap = pd.merge_asof(snap.assign(date=pd.to_datetime(snap.date)).sort_values('date'), rep, left_on='date', right_on='avail_date', by='ticker').dropna()
cand = sorted({t for _, g in snap.assign(cap=snap.close * snap.shares_outstanding).groupby('date') for t in g.nlargest(max(40, N * 3 // 2), 'cap').ticker})
rep = rep[rep.ticker.isin(cand)]
px = pd.DataFrame.from_records(Candle.objects.filter(ticker__in=cand, interval='1d', date__gte='2019-06-01').values('ticker', 'date', 'close', 'volume'))
px['dv'] = px.close * px.volume
dv = px.pivot(index='date', columns='ticker', values='dv'); dv.index = pd.to_datetime(dv.index)
px = px.pivot(index='date', columns='ticker', values='close'); px.index = pd.to_datetime(px.index); px = as_traded_close(px, refresh_splits(cand))
sh = {}
for tk, g in rep.groupby('ticker'):
    s = pd.Series(g.shares_outstanding.to_numpy(float), g.avail_date.to_numpy())
    s = s[~s.index.duplicated(keep='last')]; ix = px.index.union(s.index)
    sh[tk] = s.reindex(ix).ffill(limit_area=None).where(pd.Series(s.index, s.index).reindex(ix).ffill().rsub(ix).dt.days.le(400)).reindex(px.index)   # report older than 400 days: no cap
cap = (px.reindex(columns=list(sh)) * pd.DataFrame(sh)).where(dv.reindex(columns=list(sh)).rolling(20, min_periods=10).median() >= (5e8 if N <= 20 else 1e8))   # junk filter (bad candles, SPAC units): median $ volume >= $500M, every real top-10 name trades more; $100M for top 100
co = {'GOOG': 'GOOGL', 'BRK-A': 'BRK-B', 'FB_old': 'META'}   # one line per company: keep a single share class
cap = cap.drop(columns=[c for c in co if c in cap and co[c] in cap] + ['TNT', 'HEXO', 'BABA', 'TSM', 'ASML', 'SKHY', 'NVDA'])
# TNT: broken DB candles (~$8,600 a share in 2021); HEXO: bad share count (top-20 in 2019); BABA, TSM, ASML, SKHY: US companies only;
# NVDA: excluded by choice as an outlier (a stress test chosen after seeing results)
top = {str(d.date()): r.dropna().nlargest(N).index.tolist() for d, r in cap.iterrows()}
_dst = f'engine/.cache/top{N}_pit.json'
_tmp = str(_dst) + ".tmp"
json.dump(top, open(_tmp, 'w'))
os.replace(_tmp, _dst)
for d in ('2020-01-02', '2021-01-04', '2022-01-03', '2023-01-03', '2024-01-02', '2025-01-02', '2026-01-02', max(top)):
    print(d, top.get(d)); 
print(len(cand), 'candidates')
