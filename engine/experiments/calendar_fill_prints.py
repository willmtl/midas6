"""Calendar fills from real prints (memory calendar-paper-trade-todo; stack_cal_fill.md: the stack's weekly QQQ double
calendar pays only if filled at phi <= ~0.85 of the way from mid to natural). Before a live paper trade: where do
other traders' prints land on the calendar's own contracts? Legs rebuilt like wheel_ideas_batch6.dcal_weeks: entry
day d, short |delta| 0.15 put and call at the expiry nearest 7 DTE (tol 3), long leg same strike nearest 30 DTE
(tol 7), exit at the session on / before the short expiry, next cycle from there; VIX prior close > 13.
Prints: ThetaData option_history_trade_quote (every trade with the NBBO at that moment) for the 4 contracts on the
entry and exit days, cached per contract-day in engine/.cache/opt_tq/QQQ/. Per print x = (price - mid) / half spread
(0 mid, +-1 at the touch); |x| is the phi that trade paid. Spot from put-call parity at the short expiry; r 4%
(shortcut: delta at 0.15 barely moves with r).
  deck-stack exec backend -- env PYTHONPATH=/app timeout 4h python -m engine.experiments.calendar_fill_prints [start]"""
import sys
import numpy as np
import pandas as pd
from engine import data, vol

OUT = data.ROOT / 'opt_tq' / 'QQQ'
COLS = ['trade_timestamp', 'size', 'condition', 'exchange', 'price', 'bid', 'ask', 'bid_size', 'ask_size']


def chain(start):
    fs = sorted(f for f in (data.ROOT / 'chain_1550' / 'QQQ').glob('*.parquet') if f.stem[:4] >= start[:4])
    c = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates(['date', 'expiration', 'strike', 'right'])
    c = c[(c.date >= start) & (c.ask > 0)]
    c['mid'] = (c.bid + c.ask) / 2
    return c


def cycles(c):
    vix = data.fred('VIXCLS')
    vix = vix.iloc[:, -1] if isinstance(vix, pd.DataFrame) else vix
    g = dict(tuple(c.groupby('date')))
    sess = sorted(g)
    out, i = [], 0
    while i < len(sess) - 1:
        d = sess[i]; x = g[d]
        dte = (pd.to_datetime(x.expiration.unique()) - d).days
        es = pd.to_datetime(x.expiration.unique())
        e7, e30 = es[np.argmin(abs(dte - 7))], es[np.argmin(abs(dte - 30))]
        if abs((e7 - d).days - 7) > 3 or abs((e30 - d).days - 30) > 7 or e7 > sess[-1]:
            i += 1; continue
        k = int(np.searchsorted(sess, e7, side='right')) - 1
        if k <= i:
            i += 1; continue
        if vix.asof(d - pd.Timedelta(days=1)) > 13:
            s = x[pd.to_datetime(x.expiration) == e7].pivot_table(index='strike', columns='right', values='mid')
            s = s.dropna()
            atm = (s.C - s.P).abs().idxmin(); S = atm + s.at[atm, 'C'] - s.at[atm, 'P']
            r = dict(d=d, x=sess[k], e7=e7, e30=e30)
            for rt in 'PC':
                y = x[(pd.to_datetime(x.expiration) == e7) & (x.right == rt) & (x.bid > 0)]
                T = max((e7 - d).days, 1) / 365
                iv = vol.implied_vol(y.mid.to_numpy(), S, y.strike.to_numpy(), T, rt, .04)
                dl = np.abs(vol.bs_delta(S, y.strike.to_numpy(), T, np.nan_to_num(iv, nan=.3), rt, .04))
                K = y.strike.to_numpy()[np.argmin(np.abs(dl - .15))]
                if not ((x.right == rt) & (pd.to_datetime(x.expiration) == e30) & (x.strike == K)).any():
                    break
                r[rt] = K
            else:
                out.append(r)
        i = k
    return pd.DataFrame(out)


def prints(day, exp, K, rt):
    f = OUT / f'{day:%Y%m%d}_{exp:%Y%m%d}_{rt}_{K:g}.parquet'
    if f.exists():
        return pd.read_parquet(f)
    df = data._theta_call(lambda c: c.option_history_trade_quote(symbol='QQQ', expiration=exp.date(), date=day.date(), strike=f'{K:g}',
                                                               right='put' if rt == 'P' else 'call'), f'tq {f.stem}')
    df = pd.DataFrame(columns=COLS) if df is None or len(df) == 0 else df.select(COLS).to_pandas()
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(f)
    return df


def summ(p, by):
    g = p.groupby(by, observed=True)
    return pd.DataFrame({'prints': g.size(), 'contracts': g['size'].sum(), 'at_mid %': g.mid_.mean() * 100,
                         'inside mid-half %': g.half.mean() * 100, 'at/outside touch %': g.touch.mean() * 100,
                         'phi median': g.ax.median(), 'phi mean': g.ax.mean(),
                         'phi size-wtd': g.apply(lambda z: np.average(z.ax, weights=z['size']), include_groups=False),
                         'phi $-wtd': g.apply(lambda z: (z.dev * z['size']).sum() / (z.hs * z['size']).sum(), include_groups=False),
                         'half spread $': g.hs.median()}).round(3)


def main():
    start = sys.argv[1] if len(sys.argv) > 1 else '2023-01-01'
    cy = cycles(chain(start))
    print(f'{len(cy)} cycles {cy.d.min().date()}..{cy.d.max().date()}', flush=True)
    rows = []
    for n, r in enumerate(cy.sort_values('d', ascending=False).itertuples()):   # newest first: a partial run is already recent
        for when, day in (('entry', r.d), ('exit', r.x)):
            for rt in 'PC':
                for leg, exp in (('short 7d', r.e7), ('long 30d', r.e30)):
                    p = prints(day, exp, getattr(r, rt), rt)
                    if len(p):
                        rows.append(p.assign(cycle=r.d, when=when, leg=leg, right=rt))
        if n % 20 == 0:
            print(n, len(cy), r.d.date(), flush=True)
    p = pd.concat(rows)
    p = p[(p.ask > p.bid) & (p.bid > 0)].copy()
    p['ts'] = pd.to_datetime(p.trade_timestamp)
    p['hm'] = p.ts.dt.strftime('%H:%M')
    p = p[(p.hm >= '09:30') & (p.hm < '16:00')]
    p['x'] = (p.price - (p.bid + p.ask) / 2) / ((p.ask - p.bid) / 2)
    p['ax'] = p.x.abs().clip(upper=1.5)
    p['hs'] = (p.ask - p.bid) / 2
    p['dev'] = p.ax * p.hs                                       # $ paid vs mid; the stack's fill cost is phi x sum of half spreads in $
    p['ticks'] = pd.cut((p.ask - p.bid).round(2), [0, .011, .021, .051, .1, 99], labels=['1c', '2c', '3-5c', '6-10c', '>10c'])
    p['mid_'], p['half'], p['touch'] = p.ax <= .1, p.ax <= .5, p.ax >= .95
    p['tod'] = pd.cut(p.ts.dt.hour * 60 + p.ts.dt.minute, [570, 600, 720, 840, 930, 945, 955, 960],
                      labels=['09:30-10', '10-12', '12-14', '14-15:30', '15:30-45', '15:45-55', '15:55-16'], right=False)
    p['sz'] = pd.cut(p['size'], [0, 1, 10, 50, 1e9], labels=['1', '2-10', '11-50', '>50'])
    p['year'] = p.ts.dt.year
    p['spr'] = pd.cut((p.ask - p.bid) / ((p.ask + p.bid) / 2), [0, .02, .05, .1, .2, 9], labels=['<2%', '2-5%', '5-10%', '10-20%', '>20%'])
    pd.set_option('display.width', 250, 'display.max_rows', 300)
    print(f'\n{len(p)} prints, {p["size"].sum():.0f} contracts, cycles {p.cycle.nunique()}')
    for by in (['when', 'leg'], ['tod'], ['sz'], ['leg', 'sz'], ['year'], ['spr'], ['ticks'], ['leg', 'ticks'], ['condition'], ['leg', 'condition']):
        t = summ(p, by)
        if 'condition' in by:
            t = t[t.prints >= 200].sort_values('prints', ascending=False)
        print('\nby', ' / '.join(by)); print(t.to_string())
    w = p[p.hm.between('15:40', '15:59') & (p['size'] <= 10)]
    print('\nfill window 15:40-16:00, size <= 10 (our order):'); print(summ(w, ['when', 'leg']).to_string())
    # per-cycle round trip phi: $-weighted phi (sum |price - mid| / sum half spread) over the cycle's 8 contract-days in the fill window
    cyc = w.groupby('cycle').apply(lambda z: (z.dev * z['size']).sum() / (z.hs * z['size']).sum(), include_groups=False)
    print('\nper-cycle phi (15:40-16:00, size <= 10): n', len(cyc), 'median', round(cyc.median(), 2), 'q25', round(cyc.quantile(.25), 2),
          'q75', round(cyc.quantile(.75), 2), 'share < 0.85:', round((cyc < .85).mean() * 100, 1), '%')
    p.drop(columns=['trade_timestamp']).to_parquet(data.ROOT / 'calendar_fill_prints.parquet')


if __name__ == '__main__':
    main()
