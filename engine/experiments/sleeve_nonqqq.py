"""Non-QQQ sleeves next to the final QQQ wheel: assets that don't fall with QQQ (bonds, gold, managed futures, a trend basket).
Each sleeve mixed 20/80 and 30/70 with the wheel, weights reset daily (shortcut: no drift, no rebalance cost). IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))[0].reindex(sess)
rw = e.pct_change().fillna(0)
A = pd.DataFrame({k: data.bars(k, start='2019-01-01').adj_close for k in ('GLD', 'TLT', 'IEF', 'DBMF', 'DBC', 'UUP', 'SPY', 'SCHD', 'VYM', 'DGRO', 'JEPI')})
A = A.reindex(A.index[A.index < sess[0]].union(sess)).ffill()   # trading days only before sess[0] (calendar days would shrink the SMA200 warmup)
R = pd.DataFrame({k: total_return(k, "2019-01-01")[0] for k in A}).pct_change().reindex(sess).fillna(0)   # holding returns incl. dividends (adj_close is split-only)
on = (A > A.rolling(200).mean()).shift(1).reindex(sess).fillna(False)   # held after a close above its SMA200, T-bills otherwise (signal lagged one day)
trend = lambda k: R[k].where(on[k], tb)
S = {k: R[k] for k in ('GLD', 'TLT', 'IEF', 'DBMF', 'SCHD', 'VYM', 'DGRO', 'JEPI')} | {f'{k} > SMA200 else T-bills': trend(k) for k in ('GLD', 'TLT', 'DBC')}   # returns incl. dividends (R); JEPI listed 2020-05 (0 return before)
S['trend basket GLD/TLT/DBC/UUP/SPY, each > SMA200 else T-bills'] = sum(trend(k) for k in ('GLD', 'TLT', 'DBC', 'UUP', 'SPY')) / 5
S['GLD/TLT 50/50'] = (R.GLD + R.TLT) / 2

eq = lambda r: CAP * (1 + r).cumprod()
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
yr = lambda v: (v.groupby(v.index.year).last() / v.groupby(v.index.year).last().shift(1, fill_value=v.iloc[0]) * 100 - 100).round(1)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"{'wheel alone':62s} {f(e)} | {f(e[IS])} | {f(e[OOS])}  2022 {yr(e).get(2022):5.1f}")
for k, r in S.items():
    print(f"{k:62s} sleeve {f(eq(r))}  corr to wheel {r.corr(rw):5.2f}  2022 {yr(eq(r)).get(2022):5.1f}")
    for w in (0.2, 0.3):
        m = eq((1 - w) * rw + w * r)
        print(f"{'':4s}{w:.0%} mix{'':50s} {f(m)} | {f(m[IS])} | {f(m[OOS])}  2022 {yr(m).get(2022):5.1f}")
