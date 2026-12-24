"""Overnight vs intraday option carry with ONE short leg (or a straddle / strangle), SPY and QQQ, cached chain_5m only.
Follow-up to qqq_overnight_condor.py (4-leg condor: mid +0.25% of risk overnight < 1.0% spread): fewer legs = less spread.
Sell at d0 15:55 (or 15:50) and buy back at the next session's 09:45 / 10:00 / 15:55, vs open 09:45 and close 15:55
within that next session (buyer side = minus the seller row). Expiry = nearest cached expiry >= next session (1DTE at
entry when listed; the intraday leg is then 0DTE). Strikes by |delta| from mid IV on the parity spot. Executable =
sell at bid / buy at ask + $0.65 a contract each side; mid = both at mid. Hedged = buy sum(delta) shares at the open
mark (1 cent a share round trip). P&L in bp of spot per share. Tails: q05/q50/q95, worst, mean without the top and
bottom 5% (trim); halves 2020-23 | 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app timeout 1h python -m engine.experiments.short_leg_carry"""
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.intraday import frame

STRUCTS = {'call .10': [('C', .10)], 'call .25': [('C', .25)], 'call .50': [('C', .50)],
           'put .10': [('P', .10)], 'put .25': [('P', .25)], 'put .50': [('P', .50)],
           'straddle': [('C', .50), ('P', .50)], 'strangle .25': [('C', .25), ('P', .25)]}
COMM = 0.0065                                                    # $0.65 a contract, per share


def greeks(g, t):
    """Rows at mark t with mid IV and delta per right."""
    x = g[g.t == t].copy()
    if len(x) < 6:
        return None
    S, T, r = x.S.iloc[0], x['T'].iloc[0], x.r.iloc[0]
    for k in 'CP':
        iv = vol.implied_vol(((x[k + 'b'] + x[k + 'a']) / 2).to_numpy(), S, x.strike.to_numpy(), T, k, r)
        x[k + 'd'] = vol.bs_delta(S, x.strike.to_numpy(), T, np.nan_to_num(iv, nan=0.3), k, r)
    return x.set_index('strike')


def quotes(tk, d, e, t):
    """Raw NBBO at mark t by strike (Cb Ca Pb Pa), bid 0 kept: intraday.frame drops a strike once either side has no bid,
    which hides the closing quote of the leg that went worthless on big-move days (survivorship bias)."""
    q = data.chain_5m(tk, d, e)
    q = q[(q.ask > 0) & (pd.to_datetime(q.timestamp).dt.strftime('%H:%M') == t)]
    w = q.pivot_table(index='strike', columns='right', values=['bid', 'ask'], aggfunc='first')
    w.columns = [r + ('b' if v == 'bid' else 'a') for v, r in w.columns]
    return w


def close_px(x1, ks, k, S1):
    """(bid, ask) to close strike ks right k at the x1 marks; intrinsic at S1 when unquoted."""
    b, a = (x1.at[ks, k + 'b'], x1.at[ks, k + 'a']) if ks in x1.index and k + 'a' in x1 else (np.nan, np.nan)
    if np.isnan(a):
        b = a = max(0.0, (S1 - ks) if k == 'C' else (ks - S1))
    return b, a


def trade(x0, x1, S1, legs):
    """Short `legs` at the x0 marks, bought back at the x1 raw quotes (spot S1): (exe bp, mid bp, hedged exe bp, premium bp)."""
    S0 = x0.S.iloc[0]
    exe = mid = dl = prem = 0.0
    for k, d in legs:
        y = x0[x0[k + 'b'] > 0.0]
        ks = y.index[np.argmin(np.abs(np.abs(y[k + 'd']) - d))]
        b0, a0 = x0.at[ks, k + 'b'], x0.at[ks, k + 'a']
        b1, a1 = close_px(x1, ks, k, S1)
        exe += b0 - a1 - 2 * COMM
        mid += (b0 + a0) / 2 - (b1 + a1) / 2
        prem += (b0 + a0) / 2
        dl += x0.at[ks, k + 'd']
    hedged = exe + dl * (S1 - S0) - abs(dl) * 0.01
    return tuple(v / S0 * 1e4 for v in (exe, mid, hedged, prem))


def stats(s, d):
    s = s.dropna()
    if len(s) < 30:
        return None
    lo, hi = s.quantile([.05, .95])
    tt = lambda v: v.mean() / v.std() * len(v) ** .5 if len(v) > 2 and v.std() > 0 else np.nan
    a, b = s[d[s.index] < '2024'], s[d[s.index] >= '2024']
    return dict(n=len(s), mean=s.mean(), t=tt(s), win=(s > 0).mean() * 100, q05=lo, q50=s.median(), q95=hi, worst=s.min(),
                trim=s[(s >= lo) & (s <= hi)].mean(), sh=s.mean() / s.std() * 252 ** .5, is_m=a.mean(), is_t=tt(a),
                oos_m=b.mean(), oos_t=tt(b))


def run(tk):
    have = {}
    for f in (data.ROOT / 'chain5m' / tk).glob('*.parquet'):
        d, e = (pd.Timestamp(s) for s in f.stem.split('_')[:2])
        have.setdefault(d, set()).add(e)
    days = sorted(have)
    rows = []
    for d0, d1 in zip(days[:-1], days[1:]):
        if (d1 - d0).days > 4:                                   # shortcut: gap in the cache, not a weekend
            continue
        es = sorted(e for e in have[d0] & have[d1] if e >= d1)
        if not es:
            continue
        try:
            g0, g1 = frame(tk, d0, es[0]), frame(tk, d1, es[0])
        except Exception as ex:                                  # noqa: BLE001  bad cached file: skip the pair
            print('skip', tk, d0.date(), repr(ex)[:120]); continue
        if g0 is None or g1 is None:
            continue
        marks = {t: greeks(g, t) for g, t in ((g0, '15:55'), (g0, '15:50'), (g1, '09:45'))}
        spot = {t: g.groupby('t').S.first().get(t) for g, t in ((g1, '09:45'), (g1, '10:00'), (g1, '15:55'))}
        try:
            xq = {t: quotes(tk, d1, es[0], t) for t in spot}
        except Exception as ex:                                  # noqa: BLE001  bad cached file: skip the pair
            print('skip', tk, d0.date(), repr(ex)[:120]); continue
        r = dict(d=d1, dte=(es[0] - d0).days, fri=d0.day_of_week == 4)
        for name, legs in STRUCTS.items():
            for win, x0, tb in (('on 1555-0945', marks['15:55'], '09:45'), ('on 1550-0945', marks['15:50'], '09:45'),
                                ('on 1555-1000', marks['15:55'], '10:00'), ('on 1555-1555', marks['15:55'], '15:55'),
                                ('day 0945-1555', marks['09:45'], '15:55')):
                v = trade(x0, xq[tb], spot[tb], legs) if x0 is not None and spot[tb] is not None else None
                if v:
                    r |= {f'{name}|{win}|{k}': x for k, x in zip(('exe', 'mid', 'hedged', 'prem'), v)}
        rows.append(r)
    return pd.DataFrame(rows)


def main():
    out = []
    for tk in ('SPY', 'QQQ'):
        df = run(tk)
        df.to_pickle(data.ROOT / f'short_leg_carry_{tk}.pkl')
        d = df.d.astype(str)
        for name in STRUCTS:
            for win in ('on 1555-0945', 'on 1550-0945', 'on 1555-1000', 'on 1555-1555', 'day 0945-1555'):
                if f'{name}|{win}|exe' not in df:
                    continue
                for k in ('exe', 'mid', 'hedged'):
                    st = stats(df[f'{name}|{win}|{k}'], d)
                    if st:
                        out.append(dict(tk=tk, struct=name, window=win, kind=k, prem=df[f'{name}|{win}|prem'].mean()) | st)
                for lbl, m in (('fri', df.fri), ('mon-thu', ~df.fri)):    # weekend night vs weeknight, exe only
                    st = stats(df.loc[m, f'{name}|{win}|exe'], d) if win.startswith('on 1555-0945') else None
                    if st:
                        out.append(dict(tk=tk, struct=name, window=f'{win} {lbl}', kind='exe', prem=df.loc[m, f'{name}|{win}|prem'].mean()) | st)
    res = pd.DataFrame(out)
    pd.set_option('display.width', 250, 'display.max_rows', 500)
    print(res.round(2).to_string(index=False))


if __name__ == '__main__':
    main()
