"""Post-earnings drift on the cached large caps (EODHD earnings, Polygon bars), 2020-03 to 2026-12. Reaction day R = the
report day (BeforeMarket) or the next session (AfterMarket / unknown); its return is the close before -> close R.
Signal at close R, buy at close R+1, hold N sessions, 10 bps a side. Excess = minus SPY over the same days.
Groups: beat (surprise > +5%) and up on R; gap up (R return > +4%, no surprise needed); misses / gap downs for contrast.
Book: equal weight across open positions of a group, T-bills when none; mixed 20/80 with the final QQQ wheel.
Caveat: EODHD's eps_estimate is not verified point in time (the price-only 'gap up' group avoids it)."""
import dataclasses, os
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

C, START = 0.001, pd.Timestamp('2020-03-02')
ETF = {'DIA', 'GLD', 'IVV', 'IWF', 'IWM', 'MGK', 'ONEQ', 'QLD', 'QQEW', 'QQQ', 'QQQE', 'QQQM', 'SCHG', 'SMH', 'SOXX', 'SPY', 'SPYG',
       'TQQQ', 'VGT', 'VOO', 'VUG', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLV'}
NAMES = sorted({f.split('_eps')[0] for f in os.listdir('engine/.cache/earnings') if '_eps' in f} - ETF)
spy = data.bars('SPY', start='2019-06-01').adj_close
P = pd.DataFrame({tk: data.bars(tk, start='2019-06-01').adj_close for tk in NAMES}).reindex(spy.index)
sess = P.index
R = P.pct_change(fill_method=None)
ev = []
for tk in NAMES:
    e = data.earnings(tk)
    e = e[pd.to_datetime(e.report_date).between(START, sess[-1])]
    for d, w, s in zip(pd.to_datetime(e.report_date), e['when'], e.surprise_pct):
        i = int(np.searchsorted(sess, d)) + (0 if w == 'BeforeMarket' else 1)
        if i + 1 < len(sess) and pd.notna(R[tk].iat[i]):
            ev.append(dict(tk=tk, i=i, d=sess[i], s=s, r=R[tk].iat[i]))
ev = pd.DataFrame(ev)
G = {'beat > 5% and up on R': (ev.s > 5) & (ev.r > 0), 'gap up > 4% (price only)': ev.r > 0.04,
     'miss < -5% and down on R': (ev.s < -5) & (ev.r < 0), 'gap down < -4% (price only)': ev.r < -0.04, 'all events': ev.r.notna()}
px, sp = P.to_numpy(), spy.reindex(sess).to_numpy()
print(f'{len(NAMES)} names, {len(ev)} events. Excess vs SPY after the buy at close R+1: mean / median / win / t')
for g, m in G.items():
    line = f'{g:30s} n{m.sum():5d}'
    for N in (5, 20, 60):
        x = np.array([px[i + 1 + N, NAMES.index(t)] / px[i + 1, NAMES.index(t)] - sp[i + 1 + N] / sp[i + 1] for t, i in zip(ev.tk[m], ev.i[m]) if i + 1 + N < len(sess)]) - 2 * C
        line += f'  | {N:2d}d {x.mean() * 100:+5.2f}% {np.median(x) * 100:+5.2f}% {(x > 0).mean():.0%} t{x.mean() / x.std() * len(x) ** .5:5.1f}'
    print(line)

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), str(START.date()))
ws = pd.DatetimeIndex(bt.sessions)
tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in ws})
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))[0].reindex(ws)
rw = e.pct_change().fillna(0)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
yr = lambda v: (v.groupby(v.index.year).last() / v.groupby(v.index.year).last().shift(1, fill_value=v.iloc[0]) * 100 - 100).round(1)
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
OOSE = slice('2023-12-29', None)   # from the 2023 year-end close (equity levels; OOS stays for returns)
eq = lambda r: CAP * (1 + r).cumprod()


def book(m, N):   # held from close R+1 to close R+1+N: earns days R+2 .. R+1+N, costs on its first and last held days
    on = pd.DataFrame(False, sess, NAMES); cost = pd.Series(0.0, sess)
    for t, i in zip(ev.tk[m], ev.i[m]):
        on.iloc[i + 2:i + 2 + N, NAMES.index(t)] = True
        cost.iloc[min(i + 2, len(sess) - 1)] += C   # entry cost booked where the position is in n (day R+1 may have n == 0)
        cost.iloc[min(i + 1 + N, len(sess) - 1)] += C   # exit cost on the last held day
    n = on.sum(axis=1)
    r = (R.where(on).sum(axis=1) - cost) / n.where(n > 0)
    return r.reindex(ws).fillna(tb).where(n.reindex(ws) > 0, tb), n.reindex(ws)


print('\n[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"{'wheel alone':40s} {f(e)} | {f(e[IS])} | {f(e[OOSE])}  2022 {yr(e).get(2022):5.1f}")
sb = total_return('SPY', '2019-06-01')[0].reindex(ws).ffill(); print(f"{'SPY buy-hold':40s} {f(sb)}")
for g in ('beat > 5% and up on R', 'gap up > 4% (price only)'):
    for N in (20, 60):
        r, n = book(G[g], N)
        print(f"{g + f', {N}d':40s} {f(eq(r))} | {f(eq(r[IS]))} | {f(eq(r)[OOSE])}  2022 {yr(eq(r)).get(2022):5.1f}  names held avg {n.mean():.1f}, empty {(n == 0).mean():.0%}, corr {r.corr(rw):.2f}")
        m = eq(0.8 * rw + 0.2 * r)
        print(f"{'    20% mix':40s} {f(m)} | {f(m[IS])} | {f(m[OOSE])}  2022 {yr(m).get(2022):5.1f}")
