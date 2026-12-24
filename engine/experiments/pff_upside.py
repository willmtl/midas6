# List 11 #6: PFF upside when preferreds fall but their issuers' senior credit holds. Issuer bond spreads (TRACE per
# issuer) are not in the repo; proxy = Moody's Baa yield minus 10Y Treasury (FRED BAA10Y; the ICE BBB OAS on FRED now starts 2023-12; PFF issuers are mostly BBB banks,
# insurers, utilities). Event: PFF 5-session return in the bottom tenth of the past 2 years (past only) while BBB OAS
# rose <= 5bp over the same 5 sessions (stable); non-overlapping (next event >= 10 sessions later). Outcome: PFF
# 10/21-session return (adjusted) and the same minus a duration-matched bond control (IEF x rolling 1y beta of PFF on
# IEF, past only). Control events: same PFF drop with OAS up > 5bp (credit-driven drop). Options checked separately:
# `... pff_upside liq` pulls one PFF 15:50 chain per month-end (ThetaData chain_5m, serial) for spread / OI-free width.
# Output: engine/reports/pff_upside.txt
import sys, numpy as np, pandas as pd
import engine.data as D
NY = 'America/New_York'
if sys.argv[1:] == ['liq']:
    days = D.bars('PFF')['2020':].index; days = pd.to_datetime(days).tz_localize(None).normalize()
    ex = pd.to_datetime(D._cached('expirations/PFF', lambda: D._theta_call(lambda c: c.option_list_expirations(symbol='PFF').to_pandas(), 'PFF')).expiration).sort_values()
    out = []
    for d in pd.Series(days).groupby(days.to_period('Q')).last():
        e = ex[(ex >= d + pd.Timedelta(days=25)) & (ex <= d + pd.Timedelta(days=70))]
        if not len(e): out.append(f'  {d:%Y-%m-%d} no 1-2 month expiry'); continue
        try: q = D.chain_5m('PFF', str(d.date()), str(e.iloc[0].date()))
        except Exception as err: out.append(f'  {d:%Y-%m-%d} fetch failed {err}'); continue
        q = None if q is None else q[(q.right == 'C') & (q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min'))]
        s = float(D.bars('PFF').close.asof(d))
        if q is None or not len(q): out.append(f'  {d:%Y-%m-%d} no quotes'); continue
        q = q[(q.strike >= s * .98) & (q.strike <= s * 1.06)]
        two = q[q.bid > 0]
        out.append(f'  {d:%Y-%m-%d} exp {e.iloc[0]:%Y-%m-%d} spot {s:.2f}: calls 98-106% of spot {len(q)}, with a bid {len(two)}; '
                   f'(ask-bid)/mid median {((two.ask - two.bid) / ((two.ask + two.bid) / 2)).median() if len(two) else np.nan:.0%}; strikes {sorted(q.strike.round(1).tolist())}')
    print('\n'.join(out)); open('engine/reports/pff_upside_liq.txt', 'w').write('\n'.join(out) + '\n'); sys.exit()
px = pd.concat({t: D.bars(t)['adj_close'] for t in ('PFF', 'IEF')}, axis=1)
px.index = pd.to_datetime(px.index).tz_localize(None).normalize(); px = px.dropna()
oas = D.fred('BAA10Y').reindex(px.index).ffill()
r1 = px.pct_change(); r5 = px.PFF.pct_change(5); do5 = oas.diff(5) * 100
beta = (r1.PFF.rolling(252).cov(r1.IEF) / r1.IEF.rolling(252).var()).shift(1)
thr = r5.rolling(504, min_periods=252).quantile(.1).shift(1)
E, last = [], -99
for i, d in enumerate(px.index):
    if i < 260 or i >= len(px) - 21 or i - last < 10 or not r5.iloc[i] <= thr.iloc[i]: continue
    last = i
    row = dict(d=d, r5=r5.iloc[i], do5=do5.iloc[i], stable=do5.iloc[i] <= 5)
    for h in (10, 21):
        p, b = px.PFF.iloc[i + h] / px.PFF.iloc[i] - 1, px.IEF.iloc[i + h] / px.IEF.iloc[i] - 1
        row[f'p{h}'], row[f'x{h}'] = p, p - beta.iloc[i] * b
    E.append(row)
E = pd.DataFrame(E).set_index('d')
base = (px.PFF.shift(-21) / px.PFF - 1)['2010':]
out = [f'PFF 5d drops in the bottom tenth (non-overlapping): {len(E)} ({E.index.min():%Y-%m}..{E.index.max():%Y-%m}), stable BBB OAS {int(E.stable.sum())}; '
       f'PFF 21d all-session median {base.median():+.2%}']
for nm, sel in (('stable credit', E.stable), ('credit widening', ~E.stable)):
    for p_, a, b in (('2010-19', '2010', '2019'), ('IS 2020-23', '2020', '2023'), ('OOS 2024+', '2024', '2030')):
        g = E[a:b][sel[a:b]]
        if not len(g): out.append(f'  {nm:16s} {p_:10s} n 0'); continue
        for c in ('p21', 'x21', 'p10'):
            v = g[c] * 100; top = v.abs().nlargest(max(1, len(v) // 10)).index
            out.append(f'  {nm:16s} {p_:10s} {c} n {len(v):2d} median {v.median():+.2f}% win {(v > 0).mean():.0%} sum {v.sum():+6.2f} ex-top10% {v.drop(top).sum():+6.2f} worst {v.min():+.2f} best {v.max():+.2f}')
print('\n'.join(out)); open('engine/reports/pff_upside.txt', 'w').write('\n'.join(out) + '\n')
E.to_csv('engine/reports/pff_upside_rows.csv')
