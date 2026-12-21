"""Cross-asset lead-lag into SPY / QQQ (Quantpedia "oil predicts equity returns"): Driesprong, Jacobsen & Maat 2008
(oil price changes predict lower stock returns next month), Hong, Torous & Valkanov 2007 (some industries lead the
market: retail, metals, petroleum, real estate), and the copper / gold ratio (growth vs fear).
ETF proxies, data.bars 2017-2026: USO, XLE, XME, XRT, IYR, CPER / GLD, and TLT. Monthly: next-month SPY / QQQ return
regressed on this month's predictor return, slope t [all | <=2021 | 2022+], and a timing book (long when the signal
says up, else cash) vs buy-and-hold. Weekly the same at a 1-week lag.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/lead_lag.py"""
import numpy as np
import pandas as pd
from engine import data


def tstat(x, y):   # OLS slope t of y on x
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


px = pd.DataFrame({tk: data.bars(tk, '2016-01-01').adj_close for tk in
                   ('SPY', 'QQQ', 'USO', 'XLE', 'XME', 'XRT', 'IYR', 'CPER', 'GLD', 'TLT')}).dropna()
print(f"data {px.index[0]:%Y-%m-%d}..{px.index[-1]:%Y-%m-%d}")
for freq, lab in (('ME', 'monthly'), ('W-FRI', 'weekly')):
    q = px
    if freq == 'ME' and q.index[-1] < q.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month: drop it
        q = q[q.index < q.index[-1].to_period('M').to_timestamp()]
    if freq == 'W-FRI' and q.index[-1].dayofweek < 4:   # partial last week: drop it
        q = q[q.index < (q.index[-1] - pd.Timedelta(days=q.index[-1].dayofweek)).normalize()]
    r = q.resample(freq).last().pct_change().dropna()
    r['CPER/GLD'] = (1 + r.CPER) / (1 + r.GLD) - 1
    k = 12 if freq == 'ME' else 52
    print(f"\n{lab}: slope t of next-period return on this period's predictor [all | <=2021 | 2022+]; "
          f"book = long when the fitted sign (from <=2021) says up")
    for tk in ('SPY', 'QQQ'):
        y = r[tk].shift(-1)
        hold = r[tk]
        print(f"  {tk} buy-and-hold Shp all {hold.mean() / hold.std() * k ** .5:.2f} | 2022+ {hold['2022':].mean() / hold['2022':].std() * k ** .5:.2f}")
        for p in ('USO', 'XLE', 'XME', 'XRT', 'IYR', 'CPER/GLD', 'TLT'):
            z = pd.DataFrame({'x': r[p], 'y': y}).dropna()
            z.index = r.index[r.index.get_indexer(z.index) + 1]   # label by the return period: the <=2021 fit must not see 2022 returns
            t = [tstat(s.x, s.y) for s in (z, z[:'2021'], z['2022':])]
            sgn = np.sign(np.polyfit(z.x[:'2021'], z.y[:'2021'], 1)[0])
            on = (sgn * z.x > 0)
            bk = z.y.where(on, 0)['2022':]
            print(f"    {p:9s} t {t[0]:+.1f} | {t[1]:+.1f} | {t[2]:+.1f}   OOS book Shp {bk.mean() / bk.std() * k ** .5:+.2f}, on {on['2022':].mean():.0%}")
