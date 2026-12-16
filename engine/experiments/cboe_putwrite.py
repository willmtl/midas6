"""Cboe put-write benchmarks vs buy-hold of the underlying: PUT (monthly ATM SPX put, cash-secured), WPUT (weekly),
PUTR / WPTR (Russell 2000), BXM (buy-write, reference). Index levels from cdn.cboe.com *_History.csv, saved in
engine/.cache/cboe/. Underlying = SPY / IWM total return (yfinance auto_adjust). Excess Sharpe over 3M T-bills (^IRX),
since the indices earn T-bill interest on the collateral. Beta and annualized alpha from weekly excess returns
(daily closes of SPX vs ETF close are not synchronous enough for options settled on SPX).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/cboe_putwrite.py"""
import numpy as np, pandas as pd, yfinance as yf

IDX = {'PUT': 'SPY', 'WPUT': 'SPY', 'BXM': 'SPY', 'PUTR': 'IWM', 'WPTR': 'IWM'}
ERAS = [('1993', '2008'), ('2009', '2019'), ('2020', '2026'), ('2023', '2026')]

lv = {k: pd.read_csv(f'engine/.cache/cboe/{k}.csv', index_col=0, parse_dates=True).iloc[:, 0] for k in IDX}
# WPTR drops 16-17% on 2024-09-06 and 2025-01-31 while IWM falls < 2% (impossible for a cash-secured put): zero those days
r = lv['WPTR'].pct_change(); r[['2024-09-06', '2025-01-31']] = 0; IDX['WPTR fix'] = 'IWM'
lv['WPTR fix'] = lv['WPTR'].iloc[0] * (1 + r.fillna(0)).cumprod()
px = yf.download(['SPY', 'IWM'], start='1993-01-01', progress=False, auto_adjust=True)['Close']
rf = (yf.download('^IRX', start='1993-01-01', progress=False)['Close'].squeeze() / 100 / 52).resample('W-FRI').last()


def st(s):
    s = s.dropna(); w = s.resample('W-FRI').last().pct_change().dropna(); yrs = (s.index[-1] - s.index[0]).days / 365.25
    ex = w - rf.reindex(w.index).ffill()
    return dict(cagr=((s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1) * 100, xsharpe=ex.mean() / ex.std() * 52 ** .5,
                max_dd=(s / s.cummax() - 1).min() * 100, vol=w.std() * 52 ** .5 * 100), ex


rows = {}
for k, u in IDX.items():
    s = lv[k]; d = s.groupby(s.index.year).size(); s = s[str(d[d > 200].index.min()):]   # PUT is sparse before 2007
    for a, b in [(str(s.index[0].year), '2026')] + ERAS:
        x, ub = s[a:b], px[u].dropna()[a:b]
        if len(x) < 500 or x.index[0].year > int(a) + 1 or ub.index[0] > x.index[0] + pd.Timedelta(days=10):
            continue
        ub = ub[x.index[0]:]
        (si, ex), (su, eu) = st(x), st(ub)
        j = pd.concat([ex, eu], axis=1).dropna(); beta, cov = np.polyfit(j.iloc[:, 1], j.iloc[:, 0], 1, cov=True)
        rows[(k, f'{x.index[0]:%Y}-{x.index[-1]:%Y}')] = {**{f'{k2}': v for k2, v in si.items()}, 'bh_cagr': su['cagr'],
            'bh_xsharpe': su['xsharpe'], 'bh_dd': su['max_dd'], 'beta': beta[0], 'alpha%': beta[1] * 52 * 100, 'alpha_t': beta[1] / cov[1, 1] ** .5}
print(pd.DataFrame(rows).T.round(2).to_string())
