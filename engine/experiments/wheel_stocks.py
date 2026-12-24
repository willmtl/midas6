"""Three fixes for the wheel on single stocks (it lost to buy-hold on the trenders, RESEARCH_LOG 2026-12-12), on the final
wheel settings (0.20d 7DTE puts, down+intra calls at 0.50d, +roll):
  1 puts only: no calls (upside never capped); assigned shares held, or sold on red DD below EMA50 (down50)
  2 sell a put only when the stock's put IV (0.2-0.5 |delta|, 5-35 DTE, median) is above 1.0x / 1.2x its 20-day realized
    vol, and never within 10 days before its own earnings
  3 put spread: each put also buys the same-expiry put 10% below its strike (wing)
Base skips the mega-cap earnings weeks as on QQQ. IS <= 2023, OOS 2024+. Buy-hold on the dividend-adjusted close."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

CAP = 208_627
NAMES = ('QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'META', 'GOOGL', 'AVGO', 'AMD', 'TSLA')
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))


def ivrv(bt, tk, sess):
    t, out = bt.t[tk], {}
    for d in sess:
        s = t.surface(d, 'P', bt.rate.get(d, 0))
        if s is not None:
            s = s[s.delta.between(-0.5, -0.2) & s.dte.between(5, 35)]
            out[d] = s.iv.median() if len(s) else np.nan
    rv = t.ind.adj.pct_change().rolling(20).std() * np.sqrt(252)
    return (pd.Series(out) / rv.reindex(sess)).reindex(sess)


print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for tk in NAMES:
    bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', tk)), '2020-03-02')
    sess = pd.DatetimeIndex(bt.sessions)
    R, ER = rules(bt, tk), ~earnings_block(bt.sessions)
    own = ~earnings_block(bt.sessions, names=(tk,)) if tk != 'QQQ' else ER
    q = ivrv(bt, tk, sess)
    al = pd.Series(True, sess)
    w = lambda calls=R['down+intra'], **k: wheel(bt, tk, calls, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, **({'puts': ER} | k))[0].reindex(sess).ffill()
    V = {'final wheel': w(),
         '1 puts only, hold shares': w(R['never']),
         '1 puts only, sell on down50': w(R['never'], exit=R['down50'] if 'down50' in R else R['down']),
         '2 IV/RV > 1.0, own earnings skip': w(puts=ER & own & (q > 1.0)),
         '2 IV/RV > 1.2, own earnings skip': w(puts=ER & own & (q > 1.2)),
         '3 put spread, wing 10%': w(wing=(0.10, al)),
         '1+2+3 puts only, down50 exit, IV/RV > 1.0, wing': w(R['never'], exit=R['down'], puts=ER & own & (q > 1.0), wing=(0.10, al)),
         'buy-hold': (lambda v: v / v.iloc[0] * CAP)(total_return(tk, '2020-01-01')[0].reindex(sess).ffill())}   # ind.adj is split-only: no dividends
    print(f"{tk}  IV/RV median {q.median():.2f}, days > 1.0 {(q > 1.0).mean():.0%}, > 1.2 {(q > 1.2).mean():.0%}")
    for k, v in V.items():
        print(f"  {k:48s} {f(v)} | {f(v[IS])} | {f(v[OOS])}", flush=True)
