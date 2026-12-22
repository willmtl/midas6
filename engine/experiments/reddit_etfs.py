"""Reddit's "copy the crowd / copy the pros" ETFs held vs SPY and QQQ over each ETF's own life, dividends reinvested
(income_etfs.total_return). NANC / KRUZ = Democrat / Republican congress members' disclosed trades, BUZZ = social-media
sentiment top 75, GURU = hedge-fund 13F top picks, FFTY = IBD 50 (CANSLIM), SPMO / MTUM = momentum, AVUV = small-cap
value (r/Bogleheads), SCHD = dividend growth, ARKK, SMH. Polygon daily from 2016-12.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/reddit_etfs.py"""
import pandas as pd
from engine import metrics
from engine.experiments.income_etfs import total_return

ETFS = ('NANC', 'KRUZ', 'BUZZ', 'GURU', 'FFTY', 'SPMO', 'MTUM', 'AVUV', 'SCHD', 'ARKK', 'SMH')
ref = {t: total_return(t, '2016-12-01')[0] for t in ('SPY', 'QQQ')}


def line(name, tr):
    s = metrics.stats(tr / tr.iloc[0])
    return f"{name} {s['cagr'] * 100:5.1f}% / {s['sharpe']:.2f} / {s['max_dd'] * 100:4.0f}%"


print("CAGR / Sharpe / max DD, each over the ETF's life (from 2017 at the earliest)")
for t in ETFS:
    try:
        tr = total_return(t, '2016-12-01')[0]
    except Exception as e:
        print(t, 'skip', e); continue
    tr = tr[tr.index >= '2016-12-30']   # from the 2016 year-end close, so the first 2017 session's return counts
    print(f"{t:5s} {tr.index[0]:%Y-%m}  {line(t, tr)} | {line('SPY', ref['SPY'][tr.index[0]:])} | {line('QQQ', ref['QQQ'][tr.index[0]:])}")
