# Buffer ETF ladder vs QQQ (List 9 #2). Innovator Nasdaq-100 Power Buffer ETFs (15% buffer, quarterly series NJAN/NAPR/
# NJUL/NOCT; 2020+) and the S&P Power Buffer monthly series (PJAN..PDEC) from Polygon daily bars. Ladder = equal weight,
# rebalanced monthly. Compared with QQQ and with beta-matched QQQ + T-bills (BIL ETF; FRED unreachable) (same market exposure as the ladder's
# measured beta). Cap/buffer-at-purchase selection is blocked (no history of remaining cap/buffer). Output: buffer_ladder.txt
import numpy as np, pandas as pd
import engine.data as D
def get(t):   # total-return index: bars are price only, add cash dividends on the ex-date (BIL, QQQ, SPY)
    try: c = D.bars(t, start="2019-01-01").close; dv = D.dividends(t)
    except Exception as e: print('no bars', t, e); return None
    dv = dv.groupby(pd.to_datetime(dv.ex_dividend_date)).cash_amount.sum().reindex(c.index).fillna(0) if len(dv) else 0 * c
    return (1 + (c + dv) / c.shift() - 1).fillna(1).cumprod() * c.iloc[0]
N = ['NJAN', 'NAPR', 'NJUL', 'NOCT']; P = ['P' + m for m in ('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split())]
S = {t: get(t) for t in N + P + ['QQQ', 'SPY', 'BIL']}; S = {t: s for t, s in S.items() if s is not None}
def ladder(ts):
    px = pd.concat({t: S[t] for t in ts if t in S}, axis=1).dropna()
    r = px.pct_change().fillna(0); w = pd.Series(1 / px.shape[1], index=px.columns)
    eq, out = 1.0, []
    for mth, g in r.groupby(r.index.to_period('M')):   # monthly rebalance to equal weight
        v = (1 + g).cumprod() * w; out.append(v.sum(1) * eq); eq = out[-1].iloc[-1]
    return pd.concat(out)
def stats(e, name):
    r = e.pct_change().dropna(); yrs = len(r) / 252
    dd = (e / e.cummax() - 1).min()
    by = e.resample('YE').last().pct_change().dropna()
    return (f'{name:28s} CAGR {e.iloc[-1] ** (1 / yrs) - 1:+.2%} vol {r.std() * 252 ** .5:.1%} maxDD {dd:+.1%} '
            f'worst month {e.resample("ME").last().pct_change().min():+.1%} | years ' + ' '.join(f'{d:%y} {v:+.0%}' for d, v in by.items()))
out = []
for name, ts, bench in (('Nasdaq power buffer ladder', N, 'QQQ'), ('S&P power buffer ladder', P, 'SPY')):
    L = ladder(ts); b = S[bench].reindex(L.index).ffill(); b = b / b.iloc[0]
    rl, rb = L.pct_change().dropna(), b.pct_change().dropna()
    beta = rl.cov(rb) / rb.var()
    bm = (1 + beta * rb + (1 - beta) * S['BIL'].pct_change().reindex(rb.index).fillna(0)).cumprod()   # beta x bench + T-bills (BIL), daily rebalance
    out.append(f'\n== {name} ({", ".join(t for t in ts if t in S)}) {L.index[0].date()}..{L.index[-1].date()}, beta to {bench} {beta:.2f}')
    out += [stats(L, 'ladder'), stats(b, bench), stats(bm, f'{beta:.2f} x {bench} + BIL')]
    for lo, hi, lab in (('2000', '2024', 'IS ..2023'), ('2024', '2100', 'OOS 2024+')):
        x = lambda e: e[(e.index >= lo) & (e.index < hi)]
        out.append(f'  {lab}: ladder {x(L).iloc[-1] / x(L).iloc[0] - 1:+.1%}, {bench} {x(b).iloc[-1] / x(b).iloc[0] - 1:+.1%}, '
                   f'beta-matched {x(bm).iloc[-1] / x(bm).iloc[0] - 1:+.1%}')
    # down and up capture on bench months
    m = pd.concat([L.resample('ME').last().pct_change(), b.resample('ME').last().pct_change()], axis=1).dropna(); m.columns = ['l', 'b']
    out.append(f'  monthly capture: down {m.l[m.b < 0].sum() / m.b[m.b < 0].sum():.2f}, up {m.l[m.b > 0].sum() / m.b[m.b > 0].sum():.2f}; '
               f'5 worst {bench} months: ' + ' '.join(f'{d:%y%m} {m.b[d]:+.1%}/{m.l[d]:+.1%}' for d in m.b.nsmallest(5).index))
print('\n'.join(out)); open('engine/reports/buffer_ladder.txt', 'w').write('\n'.join(out) + '\n')
