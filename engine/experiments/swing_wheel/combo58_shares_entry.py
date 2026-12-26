"""The 58.1% long-only mix (G 1 + P .2 + bb .1 + nb .4, combo_longonly_cagr50.py overlay) with the shares leg P rebuilt on other
swing entries (user 2026-12-25: "the next-open entry inside the final 58.1% mix, as the shares leg at 2% each"). G, bb, nb unchanged
(streams cached by combo_longonly_cagr50.py). P = 10% per trade on each entry's path, as combo_longonly3.py; the 3%-day trades
exist for pullback10 only (swing_dump3.py), so k0 variants use 4%-day signals with or without the 3%-day pullback10 trades.
Usage: python -m engine.experiments.swing_wheel.combo58_shares_entry > engine/reports/combo58_shares_entry.txt"""
import numpy as np
import pandas as pd
import exchange_calendars as xc

S = pd.read_parquet('engine/.cache/combo_longonly3_S.parquet')
bill, ix = S.pop('bill'), S.index
assert bill[ix.year == 2023].sum() > .03, "stale combo_longonly3_S.parquet (BIL bills ~0%): rerun engine.experiments.swing_wheel.combo_longonly3"
IS = ix < pd.Timestamp('2024-01-01')
sess = xc.get_calendar('XNYS').sessions_in_range('2019-01-01', '2026-12-31')
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[T.rule.str.contains('4%')]
T3 = pd.read_csv('engine/.cache/swing_entry3.csv', parse_dates=['d_in', 'd_out'])
T3 = T3[T3.entry == 'pullback10']


def stream(TT):
    TT = TT.query("d_in >= '2020-01-01'"); P = pd.Series(0., sess)
    for r in TT.itertuples():
        p = np.r_[1., np.array(r.path.split(), float)]; d = sess[sess >= r.d_in][:len(p)]
        P = P.add(.1 * pd.Series(p[:len(d)], d).diff().fillna(0), fill_value=0)
    return P.reindex(ix).fillna(0), len(TT)


sh = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0
cagr = lambda x: (1 + x).prod() ** (252 / max(len(x), 1)) - 1
mdd = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min()


def row(lbl, e):
    x = e + bill; top = e.drop(e.nlargest(10).index)
    print(f"{lbl:46s} full {cagr(x):6.1%} {sh(e):5.2f} {mdd(x):6.1%} | IS {cagr(x[IS]):6.1%} {sh(e[IS]):5.2f} {mdd(x[IS]):6.1%} | "
          f"OOS {cagr(x[~IS]):6.1%} {sh(e[~IS]):5.2f} {mdd(x[~IS]):6.1%} | ex top10 days Sharpe {sh(top):5.2f}", flush=True)


V = {'pullback10 4% + 3%-day (live)': pd.concat([T[T.entry == 'pullback10'], T3]),
     'next open 4% + pullback10 3%-day': pd.concat([T[T.entry == 'k0'], T3]),
     'next open 4% only': T[T.entry == 'k0'],
     'next open 4% + pullback10 4% + 3%-day': pd.concat([T[T.entry.isin(['k0', 'pullback10'])], T3])}
mix = lambda P, p: S.G + p * P + .1 * S.bb + .4 * S.nb - (p + .1 + .4) * .005 / 252
row('cached P (check: 58.1%)', mix(S.P, .2))
row('no shares leg', mix(S.P, 0))
for k, TT in V.items():
    P, n = stream(TT)
    print(f"\n{k}: {n} trades; leg alone (10% per trade) excess Sharpe IS {sh(P[IS]):.2f} OOS {sh(P[~IS]):.2f}, "
          f"best / worst day {P.max():+.2%} / {P.min():+.2%}")
    for p in (.1, .2, .3):
        row(f'  shares {p:.0%} ({p * 10:.0f}% per trade)', mix(P, p))
