"""Moving-average put gate on the final wheel (earnings skip, exp_same): new puts only while QQQ's switch is on.
'sma150' = close over its 150d simple average, 'ema50/200' = 50d EMA over 200d EMA. IS <= 2023, OOS 2024+, and by year."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
c = bt.t['QQQ'].ind.adj
earn = ~pd.Series(earnings_block(bt.sessions), sess)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))


def on(k):
    if "/" in k:
        a, b = map(int, k[3:].split("/"))
        return c.ewm(span=a).mean() > c.ewm(span=b).mean()
    return c > (c.ewm(span=int(k[3:])).mean() if k.startswith("ema") else c.rolling(int(k[3:])).mean())


print("[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd | yearly % " + " ".join(str(y) for y in sorted(set(sess.year))))
for k in ("final", "sma150", "sma200", "ema25/50", "ema50/100", "ema100/200", "ema50/200"):
    g = earn if k == "final" else earn & on(k).reindex(sess).fillna(False).astype(bool)
    e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=g)[0].reindex(sess).ffill().fillna(CAP)
    yl = e.groupby(e.index.year).last(); yr = yl / yl.shift(1).fillna(e.iloc[0]) - 1   # from the prior year-end close
    print(f"  {k:12s} puts on {g.mean():4.0%} {f(e)} | {f(e[IS])} | {f(e[OOS])} | " + " ".join(f"{v * 100:5.1f}" for v in yr))
