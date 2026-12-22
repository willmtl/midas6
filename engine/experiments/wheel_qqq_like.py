"""Final wheel settings (down+intra calls, 0.20d 7DTE puts, 0.50 calls, earnings skip) on ETFs similar to QQQ, on their own
ThetaData EOD chains (bid/ask fills, so thin chains pay their spread). Each alone, its correlation to the QQQ wheel and a
30/70 mix with it (weights reset daily, shortcut). IS <= 2023, OOS 2024+. QQQM starts 2021 (listed Oct 2020).
NDX/XND skipped: cash-settled, no shares to sell calls on, the wheel code assumes assignment."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
ETFS = ('SPY', 'IVV', 'VOO', 'QQQM', 'QQEW', 'QQQE', 'XLK', 'VGT', 'MGK', 'VUG', 'SCHG', 'IWF', 'SPYG', 'ONEQ', 'SMH', 'SOXX', 'IWM', 'DIA')
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
yr = lambda v: (v.groupby(v.index.year).last() / v.groupby(v.index.year).last().shift(1, fill_value=v.iloc[0]) * 100 - 100).round(1)


def run(tk, start='2020-03-02'):
    bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', tk)), start)
    sess = pd.DatetimeIndex(bt.sessions)
    w = lambda t: wheel(bt, t, rules(bt, t)['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))[0].reindex(sess).ffill()
    return w('QQQ'), w(tk), bt.t[tk].ind.adj.reindex(sess).ffill()


print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for tk in ETFS:
    try:
        q, e, bh = run(tk, '2021-01-04' if tk == 'QQQM' else '2020-03-02')
    except Exception as x:
        print(f'{tk:5s} failed: {x!r:.150}'); continue
    rq, re_ = q.pct_change().fillna(0), e.pct_change().fillna(0)
    m = CAP * (1 + 0.7 * rq + 0.3 * re_).cumprod()
    print(f"{tk:5s} wheel {f(e)} | {f(e[IS])} | {f(e[OOS])}  2022 {yr(e).get(2022, float('nan')):5.1f}  corr to QQQ wheel {re_.corr(rq):.2f}  buy-hold {f(bh)}")
    print(f"{'':5s} 30% mix {f(m)} | {f(m[IS])} | {f(m[OOS])}  2022 {yr(m).get(2022, float('nan')):5.1f}   QQQ wheel same window {f(q)}")
