"""Real stop slippage for the SPXW 0DTE break-even condor (zerodte_breakeven_ic.py, IV=1m MID=entry): for each stop event
the 1-minute test fills at the ask of the first 1-min mark >= the stop. Here: ThetaData tick NBBO of the short leg from
the previous mark to 1 minute after; the stop triggers on the first tick ask >= stop and fills at the ask LAT seconds
later (0 / 0.25 / 1 s = IBKR market stop latency). Then the condor book is redone with tick fills.
Needs a STANDARD options subscription.
  deck-stack exec backend -- python -u -m engine.experiments.tick_stops"""
import datetime as dt
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data

LAT = (0.0, 0.25, 1.0)
EV = pd.read_parquet('engine/.cache/zerodte_beic_stops_SPXW_1m_midentry.parquet')
OUT = Path('engine/.cache/tick_stops.parquet')


def one(e):
    d, t = e.d.date(), dt.datetime.strptime(e.t, '%H:%M')
    try:
        x = data._theta().option_history_quote(
            symbol='SPXW', expiration=d, strike=f'{e.strike:g}', right='put' if e.right == 'P' else 'call', date=d,
            interval='tick', start_time=f'{t - dt.timedelta(minutes=1):%H:%M:%S}',
            end_time=f'{t + dt.timedelta(minutes=1):%H:%M:%S}').to_pandas()
    except Exception as err:
        return dict(e._asdict(), err=str(err)[:80])
    ts = x.timestamp.dt.tz_localize(None)
    x = x.assign(ts=ts)[(x.ask > 0)]
    mark = x[x.ts <= pd.Timestamp.combine(d, t.time())]
    hit = x[x.ask >= e.stop]
    r = dict(e._asdict(), n_ticks=len(x), ask_mark_tick=mark.ask.iloc[-1] if len(mark) else np.nan)
    if hit.empty:
        return r
    t0 = hit.ts.iloc[0]
    r['cross'] = t0
    for L in LAT:
        q = x[x.ts <= t0 + pd.Timedelta(seconds=L)]
        r[f'fill_{L}'] = q.ask.iloc[-1]
    return r


done = pd.read_parquet(OUT).query('err.isna()') if OUT.exists() else pd.DataFrame(columns=['d', 't0', 'right', 'strike'])
key = lambda f: list(zip(f.d.astype(str), f.t0, f.right, f.strike))
todo = EV[~pd.Series(key(EV)).isin(set(key(done))).to_numpy()]
print(f"{len(EV)} stop events, {len(todo)} to fetch", flush=True)
rows = []
with ThreadPoolExecutor(int(os.environ.get('THREADS', 4))) as ex:
    for i, r in enumerate(ex.map(one, todo.itertuples(index=False)), 1):
        rows.append(r)
        if i % 200 == 0 or i == len(todo):
            done = pd.concat([done, pd.DataFrame(rows)], ignore_index=True) if len(done) else pd.DataFrame(rows)
            _tmp = str(OUT) + ".tmp"
            done.to_parquet(_tmp)
            os.replace(_tmp, OUT)
            rows = []
            print(f"  {i}/{len(todo)}", flush=True)

x = done[done.get('fill_0.0', pd.Series(dtype=float)).notna()].copy()
print(f"tick fill > 1-min ask (stub quotes, e.g. 2025-04-09 ask 1997): {(x['fill_1.0'] > x.ask).sum()}, capped at the 1-min ask")
for L in LAT:
    x[f'fill_{L}'] = np.minimum(x[f'fill_{L}'], x.ask)
print(f"\n{len(done)} events, {len(x)} with a tick cross, errors {done.get('err', pd.Series()).notna().sum()}")
print(f"1-min mark check: |tick ask at mark - 1m ask| median {np.nanmedian(np.abs(x.ask_mark_tick - x.ask)):.3f}")
print(f"overshoot vs stop, pts (mean / median): 1-min mark {(x.ask - x.stop).mean():.3f} / {(x.ask - x.stop).median():.3f}")
for L in LAT:
    o = x[f'fill_{L}'] - x.stop
    print(f"  tick +{L}s: {o.mean():.3f} / {o.median():.3f}   p90 {o.quantile(.9):.3f}")

# condor book with tick fills: mark P&L + (1-min fill - tick fill) on each stopped short
cd = pd.read_parquet('engine/.cache/zerodte_beic_0.12_30_SPXW_1m_midentry.parquet')
cd = cd[cd.fill == 'mark']
sh = lambda r: r.mean() / r.std() * np.sqrt(252)
for L in ('1m',) + LAT:
    adj = 0.0 if L == '1m' else cd.merge((x.ask - x[f'fill_{L}']).groupby([x.d, x.t0]).sum().rename('a'),
                                         left_on=['d', 't'], right_index=True, how='left').a.fillna(0).to_numpy()
    p = cd.pnl + adj
    dd = pd.DataFrame(dict(pnl=p.to_numpy(), cr=cd.credit.to_numpy()), index=cd.d).groupby(level=0).sum()
    ret = dd.pnl / (50 * dd.cr)
    eq = (1 + ret).cumprod()
    yrs = (ret.index[-1] - ret.index[0]).days / 365.25
    parts = " ".join(f"{n} {sh(ret[m]):.2f}" for n, m in (('IS', ret.index.year <= 2023), ('OOS', ret.index.year >= 2024)))
    print(f"[{L} stop fills] P&L {p.mean():+.3f} pts/condor, CAGR {100 * (eq.iloc[-1] ** (1 / yrs) - 1):+.1f}% "
          f"Sharpe {sh(ret):.2f} ({parts}) DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():.1f}%")
    print("   by year %: " + " ".join(f"{y}:{100 * ((1 + r).prod() - 1):+.1f}" for y, r in ret.groupby(ret.index.year)))
