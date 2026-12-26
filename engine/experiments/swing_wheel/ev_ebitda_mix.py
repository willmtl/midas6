"""EV/EBITDA on the main strategy (2026-12-26: "try ev/ebitda in all our techniques"), report engine/reports/ev_ebitda.md.
Only three legs of the main mix (mix_sweep.md, IS Sharpe >= 3.1 row) pick single stocks: the shares leg (pullback10 swing trades),
the buyback day trade and the bull call (same swing entries). The stack (QQQ wheel + overlays) and the BTC legs hold no single
stock, so EV/EBITDA does not apply to them.
Per trade: EBITDA/EV at entry, point in time = last report available before the entry day (engine/.cache/ev_ebitda_pit.parquet
from backend/ev_ebitda.py: TTM operating income + D&A, debt, cash, reported shares), market cap = previous raw close x shares.
Buckets: no data, EBITDA <= 0, then terciles of positive EBITDA/EV, cutoffs from that leg's IS (2020-23) trades.
Mix: weights fixed, each leg filtered alone and all three together: drop EBITDA <= 0 / drop it + the expensive tercile / cheap only.
Shortcut: shares are as reported, so a split between the report and the entry misprices market cap until the next report.
Usage: python -m engine.experiments.swing_wheel.ev_ebitda_mix > engine/reports/ev_ebitda_mix.txt"""
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
from engine.experiments.bull_call.bull_call_swing2 import T as T2, run as bc_run, sess as sess2

F = pd.read_parquet('engine/.cache/ev_ebitda_pit.parquet').dropna(subset=['avail_date', 'oi4', 'da4', 'shares_outstanding'])
F = F.assign(avail_date=pd.to_datetime(F.avail_date).astype('datetime64[ns]')).sort_values('avail_date').rename(columns={'ticker': 'tk'}).astype({'tk': str})
CL = {}


def prev_close(tk, day):
    if tk not in CL:
        try: c = D_.bars(tk).close.astype(float)
        except Exception: c = pd.Series(dtype=float)
        c.index = pd.to_datetime(c.index).normalize(); CL[tk] = c
    c = CL[tk]; c = c[c.index < day]
    return c.iloc[-1] if len(c) else np.nan


def bucket(tk, day):
    """per trade: (EBITDA/EV, bucket); terciles cut on IS trades with positive EBITDA"""
    q = pd.DataFrame({'tk': pd.Series([str(x) for x in tk], dtype=str), 'day': pd.to_datetime(list(day)).astype('datetime64[ns]')}).reset_index()
    m = pd.merge_asof(q.sort_values('day'), F, left_on='day', right_on='avail_date', by='tk', allow_exact_matches=False).set_index('index').sort_index()
    ev_ = np.array([prev_close(t, d) for t, d in zip(m.tk, m.day)]) * m.shares_outstanding + m.total_debt.fillna(0) - m.cash_and_equivalents.fillna(0)
    eb = m.oi4 + m.da4; y = (eb / ev_).where(ev_ > 0)
    q1, q2 = y[(y > 0) & (m.day < '2024')].quantile([1 / 3, 2 / 3])
    return y.values, np.select([y.isna(), y <= 0, y >= q2, y >= q1], ['no data', 'EBITDA <= 0', 'cheap', 'mid'], 'expensive')


def stats(name, r, b, d):
    print(f"\n{name}: per-trade return by EBITDA/EV bucket (IS 2020-23 | OOS 2024+): n, mean, median, p10, p90, mean without its 5 best")
    for k in ('cheap', 'mid', 'expensive', 'EBITDA <= 0', 'no data'):
        out = []
        for per in (d < '2024', d >= '2024'):
            x = r[(b == k) & per].sort_values()
            out.append(f"{len(x):4d} {x.mean():+6.2%} {x.median():+6.2%} {x.quantile(.1):+6.2%} {x.quantile(.9):+6.2%} {x.iloc[:-5].mean():+6.2%}" if len(x) > 5 else f"{len(x):4d}")
        print(f"  {k:12s} " + " | ".join(out))


# shares leg
V0 = V['pullback10'].query("d_in >= '2020-01-01'").reset_index(drop=True)
yS, bS = bucket(V0.t, V0.d_in); stats('shares leg (pullback10)', V0.r, bS, V0.d_in)
# buyback day trade, as built in combo_longonly3.py
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
spy = D_.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
E['td'] = sess2[np.minimum(sess2.searchsorted(E.filed) + 1, len(sess2) - 1)]
E['raw'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values
E = E[E.td >= '2020-01-01'].reset_index(drop=True)
yB, bB = bucket(E.ticker, E.td); stats('buyback day trade', E.raw - .001, bB, E.td)
bb_ = lambda keep: (E.raw - .001)[keep].groupby(E.td[keep]).mean().reindex(ix).fillna(0)
print(f"rebuilt buyback stream vs S.bb: max abs diff {(bb_(np.ones(len(E), bool)) - S.bb).abs().max():.1e}")
# bull call (picked rule of combo_longonly3.py)
BC = ('b', (30, .85, .2, 'expiry', True))
T2v = T2[T2.d_in >= '2020-01-01']
yC, bC = bucket(T2v.tk, T2v.d_in)
Rc, Pc = bc_run(T2v, dict([BC]))['b']
stats('bull call', Rc.r, pd.Series(bC, T2v.index).reindex(Rc.index).values, Rc.d_in)
print(f"rebuilt bull call stream vs S.bcs: corr {Pc.reindex(ix).fillna(0).corr(S.bcs):.3f}")

W0 = np.array([dict(zip(O.columns, [.72, .22, 0, .04, 0, 0, .18, .20, .44]))[c] for c in O.columns])
print(f"\nmain mix, weights fixed ({', '.join(f'{c} {v:.0%}' for c, v in zip(O.columns, W0) if v)}); full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days | by year")
LONG0, A0 = LONG.copy(), A.copy()
FILT = {'all trades': lambda b: np.ones(len(b), bool), 'drop EBITDA <= 0': lambda b: b != 'EBITDA <= 0',
        'drop EBITDA <= 0 + expensive': lambda b: ~np.isin(b, ['EBITDA <= 0', 'expensive']), 'cheap only': lambda b: b == 'cheap'}
for leg in ('shares', 'buyback', 'bull call', 'all three'):
    for lbl, f in FILT.items():
        if lbl == 'all trades' and leg != 'shares': continue
        L, A = LONG0.copy(), A0.copy()
        if leg in ('shares', 'all three'):
            TT, M = mat(V0[f(bS)]); k = capped(20); n_ = pd.Series((M[k] != 0).sum(0), ix)
            L['shares'] = pd.Series(M[k].sum(0), ix) * .5 - n_ / 20 * bill; A['shares'] = (n_ / 20).clip(upper=1)
        if leg in ('buyback', 'all three'):
            L['buyback'] = bb_(f(bB)); A['buyback'] = (L.buyback != 0).astype(float)
        if leg in ('bull call', 'all three'):
            L['bull call'] = bc_run(T2v[f(bC)], dict([BC]))['b'][1].reindex(ix).fillna(0)
        Ov, Av = L.drop(columns='stack').to_numpy(), A.to_numpy()
        row(f"{leg}: {lbl}"[:34], pd.Series(ev(W0), ix))
