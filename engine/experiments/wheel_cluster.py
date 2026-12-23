"""Final QQQ wheel + washout-cluster swing trades (docs/swing_research.md, 2026-12-22).
Cluster rule: RSI14 first < 25 with the close >= 50% below its 252-day high, volume >= 1.3x the 50-day mean, and >= 10 scanner BUY signals
across ~500 (or ~1,500 incl. S&P 400/600) names in the 7 days up to the signal; buy next open, sell +10% limit or day-63 close, no stop.
engine/reports/cluster_sleeve.csv (built from Yahoo OHLC, today's lists): per day f_<v> = fraction of equity in cluster trades, r_<v> = their return.
Blends daily: switch = (1 - f) * wheel + f * cluster (money comes out of the wheel); margin = wheel + f * (cluster - T-bill) (wheel untouched,
cluster on margin: check max f against the no-margin-call-on-a-10%-gap rule). x_<v> = excess-of-T-bill daily return of the
low-drawdown book (<= 2 new names a day, slot x min(1, 20/VIX), short IWM = open positions; RESEARCH_LOG 2026-12-22), added to the wheel.
IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))[0].reindex(sess)
rw = e.pct_change().fillna(0)
S = pd.read_csv('engine/reports/cluster_sleeve.csv', index_col=0, parse_dates=True).reindex(sess).fillna(0)
eq = lambda r: CAP * (1 + r).cumprod()
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
yr = lambda v: (v.groupby(v.index.year).last() / v.groupby(v.index.year).last().shift(1, fill_value=v.iloc[0]) * 100 - 100).round(1)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"{'wheel alone':34s} {f(e)} | {f(e[IS])} | {f(e[OOS])}  2022 {yr(e).get(2022):5.1f}  2020 {yr(e).get(2020):5.1f}")
for v in [c[2:] for c in S.columns if c.startswith('x_')]:   # hedged / VIX-scaled books: excess-of-T-bill return per unit of equity
    m = eq(rw + S[f'x_{v}'])                               # overlay paid from the wheel's T-bill cash (needs idle cash or margin when assigned)
    print(f"{'overlay ' + v:34s} {f(m)} | {f(m[IS])} | {f(m[OOS])}  2022 {yr(m).get(2022):5.1f}  2020 {yr(m).get(2020):5.1f}  corr {S[f'x_{v}'].corr(rw):.2f}")
for v in [c[2:] for c in S.columns if c.startswith('f_')]:
    fr, rc = S[f'f_{v}'].clip(0, 1), S[f'r_{v}']
    print(f"{v:34s} avg in trades {fr.mean() * 100:4.1f}%  max {fr.max() * 100:5.1f}%  corr(cluster, wheel) on trade days {rc[fr > 0].corr(rw[fr > 0]):.2f}")
    for name, r in (('switch', (1 - fr) * rw + fr * rc), ('margin', rw + fr * (rc - tb))):
        m = eq(r); print(f"    {name:30s} {f(m)} | {f(m[IS])} | {f(m[OOS])}  2022 {yr(m).get(2022):5.1f}  2020 {yr(m).get(2020):5.1f}")
