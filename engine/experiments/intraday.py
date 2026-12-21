"""Intraday option mispricing on 5-minute NBBO (ThetaData chain_5m, 09:35-15:55), the expiry nearest 30 DTE chosen at the
prior close, every --every-th session from 2021. Underlying at each mark = parity forward at the strike where call and put
mids meet (no stock bars needed; dividends folded in). Buy at ask, sell at bid; t clustered by session.
 box    - box-spread arbitrage at every mark (XSP both sides; SPY/QQQ/AAPL/NVDA long box only: short American legs can
          be exercised early, so a "sell box" edge there is early-exercise value, not arbitrage)
 smile  - an OTM option whose ask IV is under (bid IV over) the straight line through its two neighbours' mid IVs:
          buy (sell) it, delta-hedge at entry, exit at the opposite side 5 / 30 min later or at 15:55
 spike  - ATM straddle after the 30-min ATM IV change reaches its top / bottom decile: fade it (first trigger
          10:05-15:00 per session), delta-hedged at entry, out at 15:55
  deck-stack exec backend -- python -m engine.experiments.intraday [--every 15]"""
import argparse
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.mispricing import wide, pick_exp, show, RATE

TICKERS = ('SPY', 'QQQ', 'XSP', 'AAPL', 'NVDA')


def sessions(tk, every):
    w, _ = wide(tk, spot=False)
    p = pick_exp(w, 30, 20, 40).set_index('date').expiration.sort_index()
    days = p.index[p.index >= '2021-01-01']
    return [(d1, p[d0]) for d0, d1 in list(zip(days[:-1], days[1:]))[::every] if p[d0] > d1]


def frame(tk, d, exp, interval="5m"):
    """(t, strike) rows quoted on both rights: Cb Ca Pb Pa, T, r, spot-equivalent S from the parity forward."""
    q = data.chain_5m(tk, d, exp, interval)
    q = q[(q.bid > 0) & (q.ask >= q.bid)].copy()
    q['t'] = pd.to_datetime(q.timestamp).dt.strftime('%H:%M')
    q = q[q.t.between('09:35', '15:55')]
    side = lambda r, b, a: q[q.right == r][['t', 'strike', 'bid', 'ask']].rename(columns={'bid': b, 'ask': a})
    g = side('C', 'Cb', 'Ca').merge(side('P', 'Pb', 'Pa'), on=['t', 'strike'])
    if g.empty:
        return None
    ts = pd.to_datetime(f'{d:%Y-%m-%d} ' + g.t)
    g['T'] = ((pd.Timestamp(exp) + pd.Timedelta(hours=16)) - ts).dt.total_seconds().to_numpy() / vol.YEAR_SECONDS
    g['r'] = r = float(RATE.asof(d)) if not np.isnan(RATE.asof(d)) else 0.0
    g['cp'] = (g.Cb + g.Ca - g.Pb - g.Pa) / 2
    f = g.loc[g.cp.abs().groupby(g.t).idxmin()].set_index('t')
    g['S'] = g.t.map(f.strike + f.cp * np.exp(r * f['T'])) * np.exp(-r * g['T'])
    return g.sort_values(['t', 'strike']).reset_index(drop=True)


# ---------------------------------------------------------------- box

def box(tk, g):
    out = dict(boxes=0, buy=0, sell=0, over5=0, arbs=[])
    for _, x in g.groupby('t'):
        F = x.S.iloc[0] * np.exp(x.r.iloc[0] * x['T'].iloc[0])
        x = x[(x.strike / F - 1).abs() <= .05]
        K, Cb, Ca, Pb, Pa = (x[c].to_numpy() for c in ('strike', 'Cb', 'Ca', 'Pb', 'Pa'))
        i, j = np.triu_indices(len(K), 1)
        pv = (K[j] - K[i]) * np.exp(-x.r.iloc[0] * x['T'].iloc[0])
        buy = (pv - ((Ca[i] - Pb[i]) - (Cb[j] - Pa[j]))) * 100
        sell = (((Cb[i] - Pa[i]) - (Ca[j] - Pb[j])) - pv) * 100 if tk == 'XSP' else np.full_like(buy, -1.0)
        out['boxes'] += len(i)
        out['buy'] += (buy > 0).sum()
        out['sell'] += (sell > 0).sum()
        out['over5'] += ((buy > 5) | (sell > 5)).sum()
        out['arbs'] += list(buy[buy > 0]) + list(sell[sell > 0])
    return out


# ---------------------------------------------------------------- smile outliers

def smile(g):
    F = g.S * np.exp(g.r * g['T'])
    o = g.assign(right=np.where(g.strike < F, 'P', 'C'))
    o = o[np.abs(np.log(o.strike / F)) < .15].copy()
    put = o.right == 'P'
    o['ob'], o['oa'] = np.where(put, o.Pb, o.Cb), np.where(put, o.Pa, o.Ca)
    a = [o[c].to_numpy() for c in ('S', 'strike', 'T')]
    rt, r = o.right.to_numpy(), o.r.to_numpy()
    for c, p in (('ivm', (o.ob + o.oa) / 2), ('ivb', o.ob), ('iva', o.oa)):
        o[c] = vol.implied_vol(p.to_numpy(), *a, rt, r)
    by = o.groupby(['t', 'right'])                                   # neighbours on the same OTM side
    kp, kn, ip, inn = by.strike.shift(1), by.strike.shift(-1), by.ivm.shift(1), by.ivm.shift(-1)
    o['fit'] = ip + (inn - ip) * (o.strike - kp) / (kn - kp)
    o['delta'] = vol.bs_delta(*a, o.ivm.fillna(.3).to_numpy(), rt, r)
    o['fair'] = vol.bs_price(*a, o.fit.fillna(.3).to_numpy(), rt, r)
    o = o.dropna(subset=['fit', 'ivm', 'ivb', 'iva'])
    times = sorted(g.t.unique())
    pos = {t: i for i, t in enumerate(times)}
    q = g.set_index(['t', 'strike'])[['Cb', 'Ca', 'Pb', 'Pa', 'S']]
    rows = []
    for side, m in (('buy', o.iva < o.fit), ('sell', o.ivb > o.fit)):
        s = o[m]
        for h in (1, 6, 'close'):
            te = s.t.map(lambda t: times[-1] if h == 'close' else (times[pos[t] + h] if pos[t] + h < len(times) else None))
            e = s.assign(te=te.to_numpy()).dropna(subset=['te'])
            e = e[e.te > e.t]
            x = q.reindex(pd.MultiIndex.from_arrays([e.te, e.strike])).to_numpy()
            put = (e.right == 'P').to_numpy()
            eb, ea, eS = np.where(put, x[:, 2], x[:, 0]), np.where(put, x[:, 3], x[:, 1]), x[:, 4]
            hd = e.delta.to_numpy() * (eS - e.S.to_numpy())
            pnl = (eb - e.oa.to_numpy() - hd) if side == 'buy' else (e.ob.to_numpy() - ea + hd)
            edge = (e.fair - e.oa) if side == 'buy' else (e.ob - e.fair)
            rows.append(pd.DataFrame(dict(side=side, h=str(h), pnl=pnl * 100, edge=edge.to_numpy() * 100,
                                          spread=(e.oa - e.ob).to_numpy() * 100)).dropna())
    return pd.concat(rows) if rows else None


# ---------------------------------------------------------------- IV spikes

def atm_series(g):
    a = g.loc[g.cp.abs().groupby(g.t).idxmin()].copy()
    x = [a[c].to_numpy() for c in ('S', 'strike', 'T', 'r')]
    ivc = vol.implied_vol(((a.Cb + a.Ca) / 2).to_numpy(), *x[:3], 'C', x[3])
    ivp = vol.implied_vol(((a.Pb + a.Pa) / 2).to_numpy(), *x[:3], 'P', x[3])
    a['iv'] = (ivc + ivp) / 2
    a['delta'] = vol.bs_delta(*x[:3], np.nan_to_num(a.iv, nan=.3), 'C', x[3]) + vol.bs_delta(*x[:3], np.nan_to_num(a.iv, nan=.3), 'P', x[3])
    m = pd.to_datetime(a.t, format='%H:%M')                          # by clock, not rows: a missing mark must not stretch it
    a['d30'] = a.iv.to_numpy() - pd.Series(a.iv.to_numpy(), m).reindex(m - pd.Timedelta('30min')).to_numpy()
    last = g[g.t == g.t.max()].set_index('strike')
    a = a[a.strike.isin(last.index)]
    a['xb'] = a.strike.map(last.Cb + last.Pb)                        # same straddle at 15:55
    a['xa'] = a.strike.map(last.Ca + last.Pa)
    a['xS'] = last.S.iloc[0]
    return a.set_index('t')


def spike_trades(series):
    allv = pd.concat([s.d30 for s in series.values()]).dropna()
    hi, lo = allv.quantile(.9), allv.quantile(.1)                    # shortcut: thresholds in-sample (pooled per ticker)
    rows = []
    for d, a in series.items():
        a = a[(a.index >= '10:05') & (a.index <= '15:00')]
        for lab, m, sgn in (('fade up: sell after spike', a.d30 >= hi, -1), ('fade down: buy after drop', a.d30 <= lo, 1),
                            ('sell at 10:05 every day', a.index == '10:05', -1)):
            if not m.any():
                continue
            e = a[m].iloc[0]
            hd = -sgn * e.delta * (e.xS - e.S)                       # hedge: shares against the straddle's delta
            pnl = (e.xb - (e.Ca + e.Pa)) if sgn > 0 else ((e.Cb + e.Pb) - e.xa)
            mid = sgn * ((e.xb + e.xa) / 2 - (e.Cb + e.Ca + e.Pb + e.Pa) / 2)
            rows.append(dict(rule=lab, date=d, pnl=(pnl + hd) / e.S * 100, pnl_mid=(mid + hd) / e.S * 100, div=sgn * (a.iv.iloc[-1] - e.iv) * 100))
    return pd.DataFrame(rows)


def ct(df, col, by='date'):
    s = df.groupby(by)[col].mean()
    return s.mean() / s.std() * np.sqrt(len(s)) if len(s) > 2 else np.nan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--every', type=int, default=15)
    args = ap.parse_args()
    brows, srows, prows = [], [], []
    for tk in TICKERS:
        bx, sm, ser, bad = dict(boxes=0, buy=0, sell=0, over5=0, arbs=[]), [], {}, 0
        for d, exp in sessions(tk, args.every):
            try:
                g = frame(tk, d, exp)
            except Exception as ex:                                  # a failed fetch drops the session, counted below
                bad += 1
                print(tk, d.date(), 'fetch failed:', str(ex)[:80])
                continue
            if g is None:
                bad += 1
                continue
            b = box(tk, g)
            for k in ('boxes', 'buy', 'sell', 'over5'):
                bx[k] += b[k]
            bx['arbs'] += b['arbs']
            s = smile(g)
            if s is not None:
                sm.append(s.assign(date=d))
            ser[d] = atm_series(g)
        n = len(ser)
        brows.append(dict(tk=tk, sessions=n, failed=bad, boxes=bx['boxes'], pct_buy_arb=bx['buy'] / max(bx['boxes'], 1) * 100,
                          pct_sell_arb=bx['sell'] / max(bx['boxes'], 1) * 100 if tk == 'XSP' else np.nan,
                          pct_over_5usd=bx['over5'] / max(bx['boxes'], 1) * 100,
                          median_arb_usd=np.median(bx['arbs']) if bx['arbs'] else np.nan))
        if not sm or not ser:                                       # every session failed: nothing to score
            continue
        sm = pd.concat(sm)
        for (side, h), x in sm.groupby(['side', 'h'], sort=False):
            srows.append(dict(tk=tk, side=side, exit=h if h == 'close' else f'+{int(h) * 5}m', signals=len(x), sessions=x.date.nunique(),
                              edge_usd=x.edge.mean(), spread_usd=x.spread.mean(), pnl_usd=x.pnl.mean(), win=(x.pnl > 0).mean() * 100,
                              t=ct(x, 'pnl')))
        sp = spike_trades(ser)
        for rule, x in (sp.groupby('rule', sort=False) if len(sp) else ()):
            prows.append(dict(tk=tk, rule=rule, n=len(x), iv_after_pts=x['div'].mean(), pnl_mid=x.pnl_mid.mean(), pnl=x.pnl.mean(),
                              win=(x.pnl > 0).mean() * 100, t=ct(x, 'pnl')))
    show(f'intraday box: every box within +-5% of the forward, every 5-min mark, ~30 DTE, every {args.every}th session 2021+ ($ per 1-lot)', brows)
    show('intraday smile outliers: OTM option vs line through neighbours\' mid IV, delta-hedged, $ per contract (edge = fair - ask / bid - fair at entry)', srows)
    show('intraday IV spikes: ATM ~30 DTE straddle, delta-hedged at entry, out at 15:55 (% of spot; iv_after_pts = IV move to 15:55 in our favour)', prows)


if __name__ == '__main__':
    main()
