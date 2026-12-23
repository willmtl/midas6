"""Pre-ex-dividend run-up as a book (dividend_opts.py found event +0.98% vs control +0.56% per 10 sessions): hold each
payer from close E-11 to close P (sell the day before ex, no dividend), equal weight across open names, T-bills when
none, 10 bps a side. 20% / 80% mix with the final QQQ wheel. Same 36 names as dividend_opts.py (survivors: biased up)."""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

NAMES = ('AAPL', 'ABBV', 'ABT', 'AMAT', 'AVGO', 'AXP', 'BAC', 'CAT', 'COST', 'CSCO', 'CVX', 'GS', 'HD', 'IBM', 'JNJ', 'JPM',
         'KO', 'LIN', 'LLY', 'MA', 'MCD', 'MRK', 'MS', 'MSFT', 'ORCL', 'PEP', 'PG', 'PM', 'QCOM', 'TMO', 'TXN', 'UNH', 'V',
         'WFC', 'WMT', 'XOM')
C, CAP = 0.001, 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
ws = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in ws})
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))[0].reindex(ws)
rw = e.pct_change().fillna(0)
P = pd.DataFrame({tk: data.bars(tk, start='2019-12-01').adj_close for tk in NAMES}).reindex(ws)   # split-adjusted only: never held over ex
R = P.pct_change(fill_method=None)
on = pd.DataFrame(False, ws, NAMES); cost = pd.Series(0.0, ws)
for tk in NAMES:
    for d in pd.to_datetime(data.dividends(tk).ex_dividend_date):
        E = ws.searchsorted(d)
        if 11 <= E < len(ws):
            on.iloc[E - 10:E, NAMES.index(tk)] = True          # earns days E-10 .. P (bought close E-11)
            cost.iloc[E - 11] += C; cost.iloc[E - 1] += C
n = on.sum(axis=1)
r = ((R.where(on).sum(axis=1) - cost) / n.where(n > 0)).where(n > 0, tb).fillna(tb)
spy = total_return('SPY', '2019-12-01')[0].reindex(ws).pct_change().fillna(0)
TR = pd.DataFrame({tk: total_return(tk, '2019-12-01')[0] for tk in NAMES}).reindex(ws)
ctrl = TR.pct_change(fill_method=None).mean(axis=1).fillna(0)   # equal weight all 36 every day, dividends in (the run-up book never holds over ex, price-only would charge the control the ex-day drops), no cost
f = lambda v: (lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}")(stats(v))
eq = lambda x: CAP * (1 + x).cumprod()
print(f"names held avg {n.mean():.1f}, empty {(n == 0).mean():.0%}, corr to wheel {r.corr(rw):.2f}")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
for k, x in (('final wheel', rw), ('div run-up book', r), ('equal weight 36 (control, total return)', ctrl), ('SPY', spy),
             ('20% run-up + 80% wheel', 0.2 * r + 0.8 * rw), ('run-up minus control (daily excess)', (r - ctrl).where(n > 0, 0) + tb)):
    v = eq(x); print(f"{k:40s} {f(v)} | {f(v[IS])} | {f(v[OOS])}")
