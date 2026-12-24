"""List 12 #89: TBF (-1x 20+yr Treasury) call spread vs TLT put spread on the same rate-rise trigger, matched exposure.
Liquidity first: near-the-money (strike within 5% of spot), 20-60 DTE, ThetaData EOD chains (16:15; no 15:50 chain for
either: shortcut, EOD spreads on ETF options are wider than 15:50, so costs here are an upper bound): two-sided quote share,
median bid-ask as % of mid, open interest.
Trade: 10y Treasury (FRED DGS10) up >= 25 bp over 10 sessions; enter at the next session's EOD quotes (the FRED print is
a day late), one trade at a time. TLT: buy the put nearest spot, sell the put nearest 0.95 x spot; TBF: buy the call
nearest spot, sell the call nearest 1.05 x spot; same target expiry (nearest to 35 DTE, 20-60). Exit after 10 sessions
(or at expiry if sooner) at the bid/ask. Size: same underlying dollar notional (contracts x 100 x spot), P&L in % of
that notional; fee $0.65 per contract per leg each way. Mid-to-mid shown too (the structure without the quoted spread).
  deck-stack exec backend -- timeout 1800 env PYTHONPATH=/app python -u engine/experiments/list12/tbf_vs_tlt.py"""
import numpy as np
import pandas as pd
import engine.data as D

YEARS = range(2020, 2027)
ch = {t: pd.concat([D.chain_eod(t, y) for y in YEARS]) for t in ('TBF', 'TLT')}
oi = {t: pd.concat([D.open_interest(t, y) for y in YEARS]) for t in ('TBF', 'TLT')}
px = {t: D.bars(t, '2019-06-01')['close'] for t in ('TBF', 'TLT')}
for t in px:
    px[t].index = pd.to_datetime(px[t].index).tz_localize(None).normalize()
out = []


def liq(t):
    c = ch[t].copy(); s = px[t].reindex(c.date.values).values
    c['dte'] = (c.expiration - c.date).dt.days
    c = c[(c.dte >= 20) & (c.dte <= 60) & (abs(c.strike / s - 1) <= 0.05)]
    two = (c.bid > 0) & (c.ask > c.bid)
    sp = ((c.ask - c.bid) / ((c.ask + c.bid) / 2))[two]
    o = oi[t].copy(); o['dte'] = (o.expiration - o.date).dt.days
    o = o[(o.dte >= 20) & (o.dte <= 60)]
    o = o.merge(pd.DataFrame({'date': px[t].index, 's': px[t].values}), on='date')
    o = o[abs(o.strike / o.s - 1) <= 0.05]
    col = [x for x in o.columns if 'open_interest' in x or x == 'oi'][0]
    days = c.groupby('date').apply(lambda g: ((g.bid > 0) & (g.ask > g.bid)).any())
    r = [f"{t}: near-the-money 20-60 DTE rows {len(c)}, two-sided {two.mean():.0%}; sessions with any two-sided quote {days.mean():.0%} of {len(days)}"]
    for lab, a, b in (('IS 2020-23', '2020', '2024'), ('OOS 2024+', '2024', '2100')):
        cc = c[(c.date >= a) & (c.date < b)]; tw = (cc.bid > 0) & (cc.ask > cc.bid)
        s2 = ((cc.ask - cc.bid) / ((cc.ask + cc.bid) / 2))[tw]
        oo = o[(o.date >= a) & (o.date < b)]
        r.append(f"   {lab}: bid-ask % of mid median {s2.median():.0%} (p75 {s2.quantile(.75):.0%}), median $ width {(cc.ask - cc.bid)[tw].median():.2f}, "
                 f"OI per contract median {oo[col].median():.0f}, total near-money OI per session median {oo.groupby('date')[col].sum().median():.0f}")
    return r


def leg(c, d, right, k, e):
    g = c[(c.date == d) & (c.right == right) & (c.expiration == e)]
    g = g.iloc[(g.strike - k).abs().argsort()[:1]]
    return g.iloc[0] if len(g) else None


def trades(t, sigd):
    c = ch[t]; P = px[t]; sess = P.index[P.index >= '2020-01-01']
    right, far = ('P', 0.95) if t == 'TLT' else ('C', 1.05)
    rows, busy = [], pd.Timestamp('1900-01-01')
    for d0 in sigd:
        i = sess.searchsorted(d0 + pd.Timedelta(days=1))
        if i >= len(sess) or sess[i] <= busy:
            continue
        d = sess[i]; S = P[d]
        ex = c[(c.date == d)].expiration.drop_duplicates()
        ex = ex[((ex - d).dt.days >= 20) & ((ex - d).dt.days <= 60)]
        if not len(ex):
            continue
        e = ex.iloc[((ex - d).dt.days - 35).abs().argmin()]
        L, Sh = leg(c, d, right, S, e), leg(c, d, right, S * far, e)
        if L is None or Sh is None or L.strike == Sh.strike or L.ask <= 0:
            continue
        j = min(i + 10, len(sess) - 1); x = sess[j]
        if x >= e:
            x = sess[sess.searchsorted(e) - (0 if e in sess else 1)]
        busy = x
        Sx = P[x]
        def val(row, side):                                   # exit quote; at/after expiry use intrinsic
            if x >= e:
                return max(row.strike - Sx, 0) if right == 'P' else max(Sx - row.strike, 0)
            q = c[(c.date == x) & (c.right == right) & (c.expiration == e) & (c.strike == row.strike)]
            if not len(q):
                return np.nan
            return q.iloc[0][side] if side != 'mid' else (q.iloc[0].bid + q.iloc[0].ask) / 2
        n = 1.0 / (100 * S)                                   # contracts per $1 of underlying notional
        deb = L.ask - Sh.bid; fee = 4 * 0.65 / 100
        pnl = (val(L, 'bid') - val(Sh, 'ask') - deb) - fee
        mid = (val(L, 'mid') - val(Sh, 'mid')) - ((L.bid + L.ask) / 2 - (Sh.bid + Sh.ask) / 2)
        rows.append(dict(date=d, exit=x, S=S, Sx=Sx, deb=deb, width=abs(L.strike - Sh.strike), pnl=pnl * 100 * n * 100,
                         mid=mid * 100 * n * 100, und=(Sx / S - 1) * 100 * (-1 if right == 'P' else 1), cost=(L.ask - L.bid + Sh.ask - Sh.bid) / 2 * 100 * n * 100))
    return pd.DataFrame(rows).set_index('date')


def summ(lab, s):
    s = s.dropna()
    if not len(s):
        return f"   {lab}: no trades"
    k = max(1, len(s) // 10)
    return (f"   {lab}: n {len(s)} median {s.median():+.2f} mean {s.mean():+.2f} sum {s.sum():+.1f} win {(s > 0).mean():.0%} "
            f"ex-top10%|x| sum {s.drop(s.abs().nlargest(k).index).sum():+.1f} worst {s.min():+.2f} best {s.max():+.2f}")


if __name__ == '__main__':
    for t in ('TBF', 'TLT'):
        out += liq(t)
    y = D.fred('DGS10').dropna(); y.index = pd.to_datetime(y.index)
    sig = y[(y - y.shift(10)) >= 0.25].index
    sig = sig[sig >= '2020-01-01']
    out.append(f"\nTrigger days (10y +25bp over 10 sessions) 2020+: {len(sig)}")
    T = {t: trades(t, sig) for t in ('TBF', 'TLT')}
    for t in T:
        R = T[t]
        out.append(f"\n{t} spread, % of matched underlying notional (P&L at bid/ask after fees | mid-to-mid | quoted half-spread cost):")
        for lab, m in (('all', slice(None)), ('IS 2020-23', R.index < '2024'), ('OOS 2024+', R.index >= '2024')):
            r = R.loc[m]
            out += [summ(f'{lab} net', r.pnl), summ(f'{lab} mid', r.mid)]
            if len(r):
                out.append(f"      median debit % of width {(r.deb / r.width).median():.0%}, median entry+exit half-spread cost {r.cost.median():.2f}% of notional, underlying move median {r.und.median():+.2f}%")
    J = T['TBF'][['pnl', 'mid']].join(T['TLT'][['pnl', 'mid']], lsuffix='_tbf', rsuffix='_tlt', how='inner')
    out.append(f"\nSame entry date, both traded: {len(J)}")
    out += [summ('TBF minus TLT, net', J.pnl_tbf - J.pnl_tlt), summ('TBF minus TLT, mid', J.mid_tbf - J.mid_tlt)]
    for lab, m in (('IS 2020-23', J.index < '2024'), ('OOS 2024+', J.index >= '2024')):
        out.append(summ(f'{lab} TBF minus TLT, net', (J.pnl_tbf - J.pnl_tlt)[m]))
    print('\n'.join(out)); open('engine/reports/tbf_vs_tlt.txt', 'w').write(__doc__ + '\n' + '\n'.join(out) + '\n')
