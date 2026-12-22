"""Point-in-time top 10 US stocks by market cap for every session: close x shares outstanding from the latest quarterly report
available that day (FinancialReport.avail_date) -> engine/.cache/top10_pit.json {date: [tickers]}. Run in backend (Django)."""
import os, sys, json, django
sys.path.insert(0, 'backend'); os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'rotation.settings'); django.setup()
import pandas as pd
from core.models import Candle, FinancialReport
rep = pd.DataFrame.from_records(FinancialReport.objects.exclude(shares_outstanding=None).values('ticker', 'period_end', 'avail_date', 'shares_outstanding'))
# candidates: the 40 largest at every quarter start (and the last session), so later full prices are only loaded for those
qd = sorted({d for d in Candle.objects.filter(ticker='SPY', interval='1d', date__gte='2019-06-01').values_list('date', flat=True)})
qd = [d for i, d in enumerate(qd) if i == len(qd) - 1 or qd[i - 1].month != d.month and d.month % 3 == 1]
snap = pd.DataFrame.from_records(Candle.objects.filter(interval='1d', date__in=qd).values('ticker', 'date', 'close'))
from price_basis import as_traded_close, load_splits, refresh_splits   # candles are split-adjusted: a later split shrinks the past cap
snap['date'] = pd.to_datetime(snap.date)
snap['close'] = as_traded_close(snap.pivot(index='date', columns='ticker', values='close'), load_splits()).stack().reindex(pd.MultiIndex.from_frame(snap[['date', 'ticker']])).to_numpy()
from pit_fundamentals import repaired_avail_dates   # raw avail_date can be <= period_end (look-ahead); per ticker (frequency floor)
rep = rep.dropna(subset=['period_end', 'shares_outstanding'])
rep['avail_date'] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in rep.groupby('ticker')])
rep = rep.drop(columns='period_end').dropna().assign(avail_date=lambda r: pd.to_datetime(r.avail_date)).sort_values('avail_date')
snap = pd.merge_asof(snap.assign(date=pd.to_datetime(snap.date)).sort_values('date'), rep, left_on='date', right_on='avail_date', by='ticker').dropna()
cand = sorted({t for _, g in snap.assign(cap=snap.close * snap.shares_outstanding).groupby('date') for t in g.nlargest(40, 'cap').ticker})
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
cap = (px.reindex(columns=list(sh)) * pd.DataFrame(sh)).where(dv.reindex(columns=list(sh)).rolling(20, min_periods=10).median() >= 5e8)   # junk filter (bad candles, SPAC units): median $ volume >= $500M, every real top-10 name trades more
co = {'GOOG': 'GOOGL', 'BRK-A': 'BRK-B', 'FB_old': 'META'}   # one line per company: keep a single share class
cap = cap.drop(columns=[c for c in co if c in cap and co[c] in cap] + ['TNT'])   # TNT: broken DB candles (~$8,600 a share in 2021)
top = {str(d.date()): r.dropna().nlargest(10).index.tolist() for d, r in cap.iterrows()}
_tmp = str('engine/.cache/top10_pit.json') + ".tmp"
json.dump(top, open(_tmp, 'w'))
os.replace(_tmp, 'engine/.cache/top10_pit.json')
NON_SP = ['TSM', 'BABA', 'ASML', 'NVO', 'SKHY', 'SPCX', 'ANT']   # US-listed but not S&P 500 members (ADRs, fresh IPOs)
_tmp = str('engine/.cache/top10_sp_pit.json') + ".tmp"
json.dump({str(d.date()): r.drop(NON_SP, errors='ignore').dropna().nlargest(10).index.tolist() for d, r in cap.iterrows()}, open(_tmp, 'w'))
os.replace(_tmp, 'engine/.cache/top10_sp_pit.json')
_tmp = str('engine/.cache/top30_sp_pit.json') + ".tmp"
json.dump({str(d.date()): r.drop(NON_SP, errors='ignore').dropna().nlargest(30).index.tolist() for d, r in cap.iterrows()}, open(_tmp, 'w'))   # candidates are the top 40 each quarter: 30 is safe
os.replace(_tmp, 'engine/.cache/top30_sp_pit.json')
for d in ('2020-01-02', '2021-01-04', '2022-01-03', '2023-01-03', '2024-01-02', '2025-01-02', '2026-01-02', max(top)):
    print(d, top.get(d)); 
print(len(cand), 'candidates')
