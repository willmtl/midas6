"""Borrow stress (market_borrow_stress.md: share of liquid names with IBKR fee >= 5%, 252-day z-score) as a gate on our
techniques. Stress state = z on the signal date (IBorrowDesk date d known by the close of d): high = above IS 80th pct,
low = below IS 20th pct. (a) wheel stack (wheel_final_equity.csv): next-20-session return by state; sizing gate 1.5x / 2x
for 20 sessions after dip + stress (market_borrow_stress3 rule), 0.5x / 0x in low stress; (b) buyback authorization
(buyback_authsize_rows.csv, lead cut sz >= 0.05, mcap >= $1B, open -> close oc) by state on the filing date;
(c) QQQ noise band intraday share trades (noise_band_options_trades.csv, one row per day and side) by state of the
previous session. IS <= 2023, OOS 2024+. Medians; ex-top 5%.
  deck-stack exec backend -- python -W ignore -m engine.experiments.borrow_stress_gate"""
import numpy as np, pandas as pd
S = pd.read_csv('engine/reports/market_borrow_stress_rows.csv', index_col=0, parse_dates=True)
z = ((S.htb - S.htb.rolling(252, 120).mean().shift(1)) / S.htb.rolling(252, 120).std().shift(1)).dropna()
zi = z[z.index < '2024']; hi, lo = zi.quantile(.8), zi.quantile(.2)
state = pd.cut(z, [-np.inf, lo, hi, np.inf], labels=['low', 'mid', 'high'])
def st(r):
    r = r.dropna()
    if len(r) < 5: return f'n {len(r)}'
    top = max(1, len(r) // 20); o = r.index >= '2024'
    return (f'n {len(r):4d} med {r.median() * 100:+6.2f} win {(r > 0).mean():4.0%} ex-top5% mean {r.sort_values().iloc[:-top].mean() * 100:+6.2f} '
            f'| IS {r[~o].median() * 100:+6.2f} OOS n {o.sum()} {r[o].median() * 100:+6.2f}')
out = []
# (a) wheel
W = pd.read_csv('engine/reports/wheel_final_equity.csv', index_col=0, parse_dates=True).wheel
idx = W.index.intersection(z.index); W = W[idx]; wr = W.pct_change().fillna(0)
w20 = (W.shift(-20) / W - 1).shift(-1)  # from the next session's close-to-close start
out.append('(a) wheel stack, next 20 sessions return by stress state on the signal day')
for s in ('low', 'mid', 'high'):
    out.append(f'  {s:5s} {st(w20[state.reindex(idx) == s])}')
q = pd.read_parquet(f'engine/.cache/grouped/{idx[0]:%Y-%m-%d}.parquet')  # noqa: sanity that cache exists
C = pd.Series({d: pd.read_parquet(f'engine/.cache/grouped/{d:%Y-%m-%d}.parquet', columns=['ticker', 'close']).set_index('ticker').close.get('QQQ', np.nan) for d in z.index})
past = C / C.shift(20) - 1; dip = past < past[past.index < '2024'].quantile(1 / 3)
sig = (dip & (state == 'high')).reindex(idx).fillna(False).values
def stats(r):
    eq = (1 + r).cumprod(); yrs = len(r) / 252
    return f'CAGR {eq.iloc[-1] ** (1 / yrs) - 1:+6.1%} Sharpe {r.mean() / r.std() * 252 ** .5:4.2f} maxDD {(eq / eq.cummax() - 1).min():6.1%}'
def gated(mult_on, mult_low):
    m = np.ones(len(idx)); i = 0
    while i < len(idx) - 21:
        if sig[i]: m[i + 1:i + 21] = mult_on; i += 21
        else: i += 1
    if mult_low is not None: m[np.r_[False, (state.reindex(idx) == 'low').values[:-1]] & (m == 1)] = mult_low
    return pd.Series(wr.values * m, index=idx)
out.append('  sizing gate on the wheel (whole period | 2024+):')
for name, a, b in [('wheel alone', 1, None), ('1.5x after QQQ dip + stress', 1.5, None), ('2x after QQQ dip + stress', 2, None),
                   ('0.5x the day after low stress', 1, .5), ('1.5x dip + stress, 0.5x low', 1.5, .5)]:
    r = gated(a, b); out.append(f'    {name:32s} {stats(r)} | {stats(r[idx >= "2024"])}')
# (b) buyback
B = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed']).sort_values('filed')
B = B[(B.sz >= .05) & (B.mcap >= 1e9)]
B = pd.merge_asof(B, state.rename('state').reset_index().rename(columns={'index': 'filed', 'date': 'filed'}).sort_values('filed'), on='filed')
out.append('\n(b) buyback authorization >= 5% of mcap, mcap >= $1B, open -> close (oc), by stress state on the filing date')
for s in ('low', 'mid', 'high'):
    out.append(f'  {s:5s} {st(B[B.state == s].set_index("filed").oc)}')
# (c) noise band
N = pd.read_csv('engine/reports/noise_band_options_trades.csv', parse_dates=['d']).drop_duplicates(['d', 'side']).sort_values('d')
N['state'] = state.shift(1).reindex(N.d).values
out.append('\n(c) QQQ noise band intraday share trade (return per trade), by stress state of the previous session')
for side, nm in ((1, 'long'), (-1, 'short')):
    for s in ('low', 'mid', 'high'):
        out.append(f'  {nm:5s} {s:5s} {st(N[(N.side == side) & (N.state == s)].set_index("d").share)}')
print('\n'.join(out)); open('engine/reports/borrow_stress_gate.txt', 'w').write('\n'.join(out) + '\n')
