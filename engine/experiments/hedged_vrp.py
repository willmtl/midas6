"""Follow-up of the two mispricing leads (RESEARCH_LOG 2026-12-13): IWM delta-hedged VRP and index skew top tercile.
Same conventions as mispricing.py (ThetaData EOD closes, sell at the bid / buy at the ask, held to expiry, settled at
intrinsic, % of spot per trade, t with overlapping trades counted as n/overlap) plus a stock-hedge cost of 1 bp of
traded notional on every daily rebalance (entry and unwind included); the share hedge pays/earns ex-date dividends.
 vrp  - daily-hedged short ATM straddle and short 25d put, ~30 DTE, on 13 cached ETFs: monthly (one at a time) and
        weekly (every 5th session, overlapping); is IWM real or the best of many?
 skew - SPY/QQQ, entered daily: hedged short 25d put and hedged risk reversal (short 25d put, long 25d call) by the
        skew's expanding percentile (no look-ahead), terciles
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/hedged_vrp.py [vrp skew]"""
import sys
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.mispricing import wide, pick_exp, ivs, stats, show, splits, spans_split

ETFS = ('SPY', 'QQQ', 'IWM', 'DIA', 'GLD', 'SMH', 'SOXX', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLV')
COST = 1e-4                                   # stock hedge cost per $ traded
OOS = pd.Timestamp('2024-01-01')


def hedge(b, d, exp, legs, r):
    """mispricing.hedge plus the cost of trading the hedge: P&L of shares held against the legs' delta, net of COST."""
    idx = b.index
    i0, i1 = idx.get_loc(d), idx.searchsorted(exp, 'right') - 1
    if i1 <= i0:
        return 0.0
    S = b.close.to_numpy()[i0:i1]
    nxt = b.adj_close.to_numpy()[i0 + 1:i1 + 1] / b.adj_close.to_numpy()[i0:i1]
    T = (exp - idx[i0:i1]).days.to_numpy() / 365
    dlt = sum(s * vol.bs_delta(S, k, T, sig, rt, r) for s, rt, k, sig in legs)
    traded = np.abs(np.diff(np.r_[0.0, dlt, 0.0])) * np.r_[S, S[-1]]
    dv = b["div"].to_numpy()[i0 + 1:i1 + 1] if "div" in b else 0.0   # adj_close is price-only: short hedges pay the dividend
    return float(np.sum(-dlt * (S * (nxt - 1) + dv)) - COST * traded.sum())


def legs(tk):
    """Per session, the ~30 DTE expiry's ATM row (a), 25d put (p) and 25d call (c), with mid IVs."""
    w, b = wide(tk)
    dv = data.dividends(tk)
    b = b.assign(div=pd.Series(dv.cash_amount.astype(float).to_numpy(), pd.to_datetime(dv.ex_dividend_date))
                 .groupby(level=0).sum().reindex(b.index).fillna(0.0))   # raw $ per share on its ex-date (S is raw)
    w = w[w.dte > 0]
    g = w.merge(pick_exp(w, 30, 20, 40), on=['date', 'expiration'])
    g = g[(g.strike / g.S).between(.7, 1.3)].reset_index(drop=True)
    g['ivc'], g['ivp'] = ivs(g)
    g['dc'] = vol.bs_delta(g.S, g.strike, g['T'], g.ivc.fillna(9), 'C', g.r)
    g['dp'] = vol.bs_delta(g.S, g.strike, g['T'], g.ivp.fillna(9), 'P', g.r)
    pick = lambda m, v: g[m & g[v[0]].notna()].assign(k=lambda x: (x[v[1]] - v[2]).abs()).sort_values('k').drop_duplicates('date').set_index('date')
    p, c = pick(g.strike < g.S, ('ivp', 'dp', -.25)), pick(g.strike > g.S, ('ivc', 'dc', .25))
    a = g[g.ivc.notna() & g.ivp.notna()]
    a = a.loc[(a.strike - a.S).abs().groupby(a.date).idxmin()].set_index('date')
    d = p.index.intersection(c.index).intersection(a.index).sort_values()
    return a.loc[d], p.loc[d], c.loc[d], b


def trades(tk, days, a, p, c, b, kinds):
    sp, out = splits(tk), []
    for day in days:
        exp, S, r = a.expiration[day], a.S[day], a.r[day]
        if exp > b.index[-1] or spans_split(sp, day, exp) or p.expiration[day] != exp or c.expiration[day] != exp:
            continue
        ST, K, KP, KC = b.close.asof(exp), a.strike[day], p.strike[day], c.strike[day]
        sig = (a.ivc[day] + a.ivp[day]) / 2
        row = dict(tk=tk, date=day)
        if 'straddle' in kinds:
            hd = hedge(b, day, exp, [(-1, 'C', K, sig), (-1, 'P', K, sig)], r)
            pay = abs(ST - K)
            row['straddle'] = (a.Cb[day] + a.Pb[day] - pay + hd) / S * 100
            row['straddle_mid'] = ((a.Cb[day] + a.Ca[day] + a.Pb[day] + a.Pa[day]) / 2 - pay + hd) / S * 100
            row['margin'] = 20 + (a.Cb[day] + a.Pb[day]) / S * 100       # Reg-T-ish naked margin, % of spot
        hp = hedge(b, day, exp, [(-1, 'P', KP, p.ivp[day])], r)
        pp = max(KP - ST, 0)
        row['put25'] = (p.Pb[day] - pp + hp) / S * 100
        row['put25_mid'] = ((p.Pb[day] + p.Pa[day]) / 2 - pp + hp) / S * 100
        if 'rr' in kinds:
            hr = hedge(b, day, exp, [(-1, 'P', KP, p.ivp[day]), (1, 'C', KC, c.ivc[day])], r)
            pay = -pp + max(ST - KC, 0)
            row['rr'] = (p.Pb[day] - c.Ca[day] + pay + hr) / S * 100
            row['rr_mid'] = ((p.Pb[day] + p.Pa[day] - c.Cb[day] - c.Ca[day]) / 2 + pay + hr) / S * 100
        out.append(row)
    return pd.DataFrame(out)


def split_stats(s, col, overlap):
    full = stats(s[col], overlap=overlap)
    return dict(n=full['n'], mid=s[col + '_mid'].mean(), net=full['mean'], t=full['t'], win=full['win'], worst=full['worst'],
                IS=s.loc[s.date < OOS, col].mean(), t_IS=stats(s.loc[s.date < OOS, col], overlap=overlap)['t'],
                OOS=s.loc[s.date >= OOS, col].mean(), t_OOS=stats(s.loc[s.date >= OOS, col], overlap=overlap)['t'])


def vrp():
    rows, iwm = [], None
    for tk in ETFS:
        try:
            a, p, c, b = legs(tk)
        except Exception as x:                # ticker without a usable chain / bars
            print(f'{tk}: skipped ({x})')
            continue
        exp = a.expiration
        mon, d = [], a.index[0]               # monthly: next entry on/after the previous expiry
        while (ds := a.index[a.index >= d]).size and exp[ds[0]] <= b.index[-1]:
            mon.append(ds[0]); d = exp[ds[0]]
        for freq, days, ov in (('monthly', mon, 1), ('weekly', a.index[::5], 4)):
            t = trades(tk, days, a, p, c, b, ('straddle',))
            for col in ('straddle', 'put25'):
                rows.append(dict(tk=tk, freq=freq, trade=col, **split_stats(t, col, ov)))
            if tk == 'IWM' and freq == 'monthly':
                iwm = t
    r = pd.DataFrame(rows)
    show('hedged VRP: ~30 DTE to expiry, daily BS-delta hedge, 1 bp hedge cost (% of spot per trade; mid = gross)',
         r.to_dict('records'))
    for (freq, trade), g in r.groupby(['freq', 'trade']):
        rank = f'{int((g.t > g.t[g.tk == "IWM"].iloc[0]).sum()) + 1}' if (g.tk == 'IWM').any() else 'n/a (IWM skipped)'
        print(f'{freq} {trade}: IWM net t rank {rank}/{len(g)}, '
              f'tickers net > 0 {int((g.net > 0).sum())}/{len(g)}, OOS > 0 {int((g.OOS > 0).sum())}/{len(g)}, mean net {g.net.mean():.3f}')
    if iwm is not None:                       # return on margin, one IWM straddle at a time
        rom = iwm.straddle / iwm.margin * 100
        per_yr = len(iwm) / ((iwm.date.iloc[-1] - iwm.date.iloc[0]).days / 365)
        print(f'IWM monthly hedged straddle: {rom.mean():.2f}% of margin per trade (margin ~20% of spot + premium), '
              f'~{rom.mean() * per_yr:.1f}%/yr ({per_yr:.1f} trades/yr) on top of T-bills, worst {rom.min():.1f}%, '
              f'IS {rom[iwm.date < OOS].mean() * per_yr:.1f}%/yr, OOS {rom[iwm.date >= OOS].mean() * per_yr:.1f}%/yr')


def skew():
    rows = []
    for tk in ('SPY', 'QQQ'):
        a, p, c, b = legs(tk)
        sk = (p.ivp - c.ivc) / ((a.ivc + a.ivp) / 2)
        pct = sk.expanding(126).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True)   # expanding, no look-ahead
        t = trades(tk, a.index, a, p, c, b, ('rr',))
        t['pct'] = t.date.map(pct)
        t = t.dropna(subset=['pct'])
        for lab, m in (('all', t.pct.notna()), ('< 1/3', t.pct < 1 / 3), ('1/3-2/3', t.pct.between(1 / 3, 2 / 3)),
                       ('> 2/3 (puts richest)', t.pct > 2 / 3)):
            for col in ('put25', 'rr'):
                rows.append(dict(set=f'{tk} {lab}', trade=col, **split_stats(t[m], col, 21)))
    show('skew terciles (expanding pct), daily entries ~30 DTE to expiry, hedged, 1 bp hedge cost (% of spot)', rows)


if __name__ == '__main__':
    for job in sys.argv[1:] or ('vrp', 'skew'):
        globals()[job]()
