"""SPXW 0DTE break-even condor (zerodte_breakeven_ic.py, IV=1m MID=entry) replayed on ThetaData 1-second NBBO, so stops
see the spikes between 1-minute marks. Same condors (strikes, mid entry fills, credit, settlement C); per short:
stop when its ask >= short fill + credit on 2 consecutive seconds (IBKR's default "double bid/ask" trigger for options),
market fill at the ask LAT seconds after the trigger, long sold at its bid then; bought back at 0.05 when the ask <= 0.05;
else held to the cash close. $0.65 a leg. Quotes cached per contract-day in engine/.cache/q1s/.
Needs a STANDARD options subscription.
  deck-stack exec backend -- env THETADATA_API_KEY=... THREADS=2 python -u -m engine.experiments.beic_1s"""
import datetime as dt
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data

FEE, NICKEL, LAT = .0065, .05, int(os.environ.get('LAT', 1))
CACHE = Path('engine/.cache/q1s')
cd = pd.read_parquet('engine/.cache/zerodte_beic_0.12_30_SPXW_1m_midentry.parquet').query("fill == 'mark'")
cd = cd[cd.d >= os.environ.get('SINCE', '2021')]  # SINCE=2026-12-01 for a quick check


def path(d, r, k):
    f = CACHE / f"{d:%Y%m%d}_{r}_{k:g}.parquet"
    if f.exists():
        return f
    for i in range(4):
        try:
            x = data._theta().option_history_quote(
                symbol='SPXW', expiration=d.date(), strike=f'{k:g}', right='put' if r == 'P' else 'call', date=d.date(),
                interval='1s', start_time='09:45:00', end_time='16:00:00').to_pandas()
            break
        except Exception:
            time.sleep(2 + 4 * i)
    else:
        return None
    ts = x.timestamp.dt
    x = pd.DataFrame(dict(t=(ts.hour * 3600 + ts.minute * 60 + ts.second).astype('int32'), b=x.bid.astype('float32'),
                          a=x.ask.astype('float32')))
    f.parent.mkdir(parents=True, exist_ok=True)
    _tmp = str(f) + ".tmp"
    x.to_parquet(_tmp)
    os.replace(_tmp, f)
    return f


need = {(row['d'], r, row[k + r]) for row in cd.to_dict('records') for r in 'PC' for k in 'sl'}
print(f"{len(cd)} condors, {len(need)} contract-days", flush=True)
with ThreadPoolExecutor(int(os.environ.get('THREADS', 2))) as ex:
    for i, _ in enumerate(ex.map(lambda n: path(*n), sorted(need)), 1):
        if i % 1000 == 0:
            print(f"  {i}/{len(need)}", flush=True)


def side(row, r):
    s, l, C = row['s' + r], row['l' + r], row['C']
    fs, fl = (CACHE / f"{row['d']:%Y%m%d}_{r}_{k:g}.parquet" for k in (s, l))
    if not (fs.exists() and fl.exists()):
        return None
    qs = pd.read_parquet(fs).set_index('t')
    h, m = map(int, row['t'].split(':'))
    qs = qs[(qs.index > h * 3600 + m * 60) & (qs.a > 0)]
    stop, a = row['f' + r] + row['credit'], qs.a.to_numpy()
    hit = np.flatnonzero((a[1:] >= stop) & (a[:-1] >= stop))
    nk = np.flatnonzero(a <= NICKEL)
    iv_ = lambda k: max((k - C) if r == 'P' else (C - k), 0)
    if len(hit) and (not len(nk) or hit[0] + 1 < nk[0]):
        j = min(hit[0] + 1 + LAT, len(a) - 1)
        ql = pd.read_parquet(fl).set_index('t').b
        return -a[j] + ql.asof(qs.index[j]) - 4 * FEE, 1, a[j] - stop
    if len(nk):
        return -NICKEL + iv_(l) - 3 * FEE, 0, np.nan
    return -iv_(s) + iv_(l) - 2 * FEE, 0, np.nan


out = []
for row in cd.to_dict('records'):
    v = [side(row, r) for r in 'PC']
    if None not in v:
        out.append(dict(d=row['d'], credit=row['credit'], pnl1m=row['pnl'], pnl=row['credit'] + sum(x[0] for x in v),
                        stops1m=row['stops'], stops=sum(x[1] for x in v), slip=sum(x[2] for x in v if x[1])))
x = pd.DataFrame(out)
_dst = f'engine/.cache/beic_1s_lat{LAT}.parquet'
_tmp = str(_dst) + ".tmp"
x.to_parquet(_tmp)
os.replace(_tmp, _dst)
sh = lambda r: r.mean() / r.std() * np.sqrt(252)
print(f"\n{len(x)} of {len(cd)} condors with 1s quotes, latency {LAT}s. Stops per condor 1m {x.stops1m.mean():.2f} vs 1s "
      f"{x.stops.mean():.2f}; 1s fill - stop per stop: mean {x.slip.sum() / x.stops.sum():.3f} "
      f"(condors with > 5 pts, stub quotes: {(x.slip > 5).sum()})")
for col in ('pnl1m', 'pnl'):
    dd = x.groupby('d').agg(pnl=(col, 'sum'), cr=('credit', 'sum'))
    ret = dd.pnl / (50 * dd.cr)
    eq = (1 + ret).cumprod()
    yrs = (ret.index[-1] - ret.index[0]).days / 365.25
    parts = " ".join(f"{n} {sh(ret[m]):.2f}" for n, m in (('IS', ret.index.year <= 2023), ('OOS', ret.index.year >= 2024)))
    print(f"[{'1-min marks' if col == 'pnl1m' else '1-second'}] P&L {x[col].mean():+.3f} pts/condor, "
          f"CAGR {100 * (eq.iloc[-1] ** (1 / yrs) - 1):+.1f}% Sharpe {sh(ret):.2f} ({parts}) DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():.1f}%")
    print("   by year %: " + " ".join(f"{y}:{100 * ((1 + r).prod() - 1):+.1f}" for y, r in ret.groupby(ret.index.year)))
