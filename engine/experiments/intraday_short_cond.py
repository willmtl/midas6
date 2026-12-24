"""Midday 0DTE short premium, held to the close, under intraday conditions not tested before (zerodte.py, beic_1s.py,
gex_gate.py and dale_iron_fly.py covered time of day, stops, GEX and straddle decay). SPY, QQQ, SPXW, cached 0DTE
chain_5m only. Entry 11:00 / 12:30 / 14:00, no stops (defined risk by the wings, avoids the stop-fill problem), out at
15:55: exe = sell at bid / buy at ask both ways + $0.65 a leg each side; mid; settle = intrinsic at the 16:00 close
(raw 5-minute bars; SPXW: 15:55 parity spot times SPY's 15:55 -> 16:00 move, shortcut), no closing spread. P&L in % of max risk.
Structures: condor short .20 / long .05 delta, iron fly .50 / .10, put spread and call spread .20 / .05, trend spread
(put spread on an up morning, call spread on a down morning) and fade spread (the opposite).
Conditions known at entry: morning realized / ATM implied vol (low / high 20% of past days, 60-day warm-up), morning
trend |S / S(09:35) - 1| (low / high 20%), opening-range break (S outside the 09:35-10:05 range), VIX prior close
bucket, SPY daily ADX(14) at the prior close (> 25 trend / < 20 range), calm = low rv/iv and low trend.
  deck-stack exec backend -- env PYTHONPATH=/app timeout 1h python -m engine.experiments.intraday_short_cond"""
import numpy as np
import pandas as pd
from engine import data, vol
from engine.indicators import dmi
from engine.experiments.intraday import frame
from engine.experiments.short_leg_carry import greeks, stats

ENTRIES = ('11:00', '12:30', '14:00')
SPREADS = {'condor': [('P', .20, -1), ('P', .05, 1), ('C', .20, -1), ('C', .05, 1)],
           'iron fly': [('P', .50, -1), ('P', .10, 1), ('C', .50, -1), ('C', .10, 1)],
           'put spread': [('P', .20, -1), ('P', .05, 1)], 'call spread': [('C', .20, -1), ('C', .05, 1)]}
COMM = 0.0065


def spread(x0, x1, legs, S1):
    """(exe, mid, settle at S1) in % of max risk for legs opened at the x0 marks, closed at the x1 marks; None if unquoted."""
    exe = mid = sett = credit = 0.0
    ks = {}
    for k, d, s in legs:
        y = x0[(x0[k + 'b'] > 0) & ((x0.index - x0.S.iloc[0]) * (1 if k == 'C' else -1) >= 0)] if d < .5 else x0
        kk = y.index[np.argmin(np.abs(np.abs(y[k + 'd']) - d))]
        if kk not in x1.index:
            return None
        ks.setdefault(k, []).append(kk)
        b0, a0, b1, a1 = x0.at[kk, k + 'b'], x0.at[kk, k + 'a'], x1.at[kk, k + 'b'], x1.at[kk, k + 'a']
        exe += ((b0 - a1) if s < 0 else (b1 - a0)) - 2 * COMM
        mid += -s * ((b0 + a0) / 2 - (b1 + a1) / 2)
        sett += -s * ((b0 if s < 0 else a0) - max(0.0, (S1 - kk) if k == 'C' else (kk - S1))) - COMM
        credit += -s * (b0 + a0) / 2
    width = max(abs(v[0] - v[1]) for v in ks.values() if len(v) == 2)
    risk = width - credit
    if risk <= 0 or width == 0:
        return None
    return exe / risk * 100, mid / risk * 100, sett / risk * 100


def run(tk, vix, adx):
    rows = []
    days = sorted(pd.Timestamp(f.stem.split('_')[0]) for f in (data.ROOT / 'chain5m' / tk).glob('*.parquet')
                  if f.stem.split('_')[0] == f.stem.split('_')[1])
    for d in days:
        try:
            g = frame(tk, d, d)
        except Exception as ex:                                  # noqa: BLE001  bad cached file: skip the day
            print('skip', tk, d.date(), repr(ex)[:120]); continue
        if g is None:
            continue
        S = g.groupby('t').S.first()
        if '09:35' not in S or '15:55' not in S:
            continue
        x1 = g[g.t == '15:55'].set_index('strike')
        try:
            b = data.bars_5m('SPY' if tk == 'SPXW' else tk, d.date()).close
            S1 = b.iloc[-1] * (S['15:55'] / b.iloc[-2] if tk == 'SPXW' else 1)
        except Exception:                                        # noqa: BLE001  no bars: no settle price, skip the day
            continue
        orr = S[S.index <= '10:05']
        for te in ENTRIES:
            x0 = greeks(g, te)
            if x0 is None or te not in S:
                continue
            s = S[S.index <= te]
            rv = np.log(s).diff().std() * (78 * 252) ** .5
            atm = x0.index[np.argmin(np.abs(x0.index - S[te]))]
            iv = np.nanmean([vol.implied_vol(np.array([(x0.at[atm, k + 'b'] + x0.at[atm, k + 'a']) / 2]), S[te], np.array([atm]),
                                             x0['T'].iloc[0], k, x0.r.iloc[0])[0] for k in 'CP'])
            mv = S[te] / S['09:35'] - 1
            r = dict(d=d, te=te, rviv=rv / iv if iv > 0 else np.nan, trend=abs(mv),
                     brk=bool(S[te] > orr.max() or S[te] < orr.min()), vix=vix.asof(d - pd.Timedelta(days=1)),
                     adx=adx.asof(d - pd.Timedelta(days=1)))
            for name, legs in SPREADS.items():
                v = spread(x0, x1, legs, S1)
                if v:
                    r |= {f'{name} {k}': x for k, x in zip(('exe', 'mid', 'settle'), v)}
            for name, up in (('trend spread', mv > 0), ('fade spread', mv <= 0)):
                v = spread(x0, x1, SPREADS['put spread' if up else 'call spread'], S1)
                if v:
                    r |= {f'{name} {k}': x for k, x in zip(('exe', 'mid', 'settle'), v)}
            rows.append(r)
    return pd.DataFrame(rows)


def main():
    vix = data.fred('VIXCLS')
    vix = vix.iloc[:, -1] if isinstance(vix, pd.DataFrame) else vix
    b = data.bars('SPY')
    adx = dmi(b.high, b.low, b.close).adx
    out = []
    for tk in ('SPY', 'QQQ', 'SPXW'):
        df = run(tk, vix, adx)
        df.to_pickle(data.ROOT / f'intraday_short_cond_{tk}.pkl')
        for te, g in df.groupby('te'):
            g = g.reset_index(drop=True)
            q = lambda c, p: g[c].expanding(60).quantile(p).shift()      # past days only
            lo_rv, hi_rv, lo_tr, hi_tr = (g.rviv < q('rviv', .2)), (g.rviv > q('rviv', .8)), (g.trend < q('trend', .2)), (g.trend > q('trend', .8))
            conds = {'all': g.d.notna(), 'rv/iv low20': lo_rv, 'rv/iv high20': hi_rv, 'trend low20': lo_tr, 'trend high20': hi_tr,
                     'OR break': g.brk, 'inside OR': ~g.brk, 'VIX<15': g.vix < 15, 'VIX 15-20': g.vix.between(15, 20),
                     'VIX 20-30': g.vix.between(20, 30), 'VIX>30': g.vix > 30, 'ADX>25': g.adx > 25, 'ADX<20': g.adx < 20,
                     'calm (rv/iv & trend low)': lo_rv & lo_tr}
            d = g.d.astype(str)
            for cn, m in conds.items():
                for name in list(SPREADS) + ['trend spread', 'fade spread']:
                    for k in ('exe', 'mid', 'settle'):
                        c = f'{name} {k}'
                        st = stats(g.loc[m.fillna(False), c], d) if c in g else None
                        if st:
                            out.append(dict(tk=tk, te=te, cond=cn, struct=name, kind=k) | st)
    res = pd.DataFrame(out)
    res.to_csv(data.ROOT / 'intraday_short_cond.csv', index=False)
    pd.set_option('display.width', 250, 'display.max_rows', 3000)
    print(res.round(2).to_string(index=False))


if __name__ == '__main__':
    main()
