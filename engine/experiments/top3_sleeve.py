"""Top-3 sleeve as traded: 3 slots, a buy takes 1/3 of the sleeve at the next close and then drifts (no daily rebalance), 10 bps a side,
empty slots earn T-bills. Prints the backtest, the holdings with entry and P&L, and tomorrow's orders in whole shares.
usage: python engine/experiments/top3_sleeve.py [sleeve USD]"""
import json, sys, dataclasses, pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.income_etfs import total_return
from engine.experiments.wheel import stats

SLEEVE, COST, n = float(sys.argv[1]) if len(sys.argv) > 1 else 62_588, 0.001, 3   # default: 30% of $208,627
TOP = {pd.Timestamp(d): [k.replace('-', '.') for k in v] for d, v in json.load(open('engine/.cache/top10_pit.json')).items()}
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
fresh = lambda b: b[(g := b.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]   # ticker reused: bars after the last gap
B = {k: fresh(data.bars(k, start='2016-12-01')) for k in sorted({k for v in TOP.values() for k in v})}
spy = data.bars('SPY', start='2016-12-01').adj_close
D = pd.DataFrame({k: ind.independent(b.adj_close, spy, Config().stock).isortino for k, b in B.items()}).reindex(sess).ffill()
A = pd.DataFrame({k: b.adj_close for k, b in B.items()}).reindex(sess).ffill()
C = pd.DataFrame({k: b.close for k, b in B.items()}).reindex(sess).ffill()
# holdings valued on total return (adj_close is split-only; idle slots earn T-bills, so price-only understates the names)
V = pd.DataFrame({k: total_return(k, start="2016-12-01")[0].reindex(b.index) for k, b in B.items()}).reindex(sess).ffill()
RSI = A.apply(ind.rsi); RM = RSI.rolling(14).mean()
up = lambda a, b: (a > b) & (a.shift(1) <= b.shift(1))
G = D > 0
N = up(RSI, RM).astype(int).rolling(3, min_periods=1).max().astype(bool) & (RSI > RM) & G   # crossed up in the last 3 sessions, still above, green DD
X = ~G & up(-RSI, -RM)   # red DD and RSI crosses down its MA the same day

cash, held, sig, eq, trades = SLEEVE, {}, (set(), set()), [], []   # held: name -> [units of V (total return), entry date, entry close]
for i, d in enumerate(sess):
    if i:   # fill yesterday's signals at today's close
        cash *= 1 + tb[d]
        sells, buys = sig
        for k in sells:
            u, d0, p0 = held.pop(k); cash += u * V.at[d, k] * (1 - COST); trades.append((k, d0, p0, d, C.at[d, k]))
        tot = cash + sum(u * V.at[d, k] for k, (u, *_) in held.items())
        for k in buys:
            amt = min(cash, tot / n); held[k] = [amt * (1 - COST) / V.at[d, k], d, C.at[d, k]]; cash -= amt
    eq.append(cash + sum(u * V.at[d, k] for k, (u, *_) in held.items()))
    sells = {k for k in held if X.at[d, k]}
    free = n - len(held) + len(sells)
    cand = [k for k in D.loc[d].sort_values(ascending=False).index if k in TOP.get(d, ()) and N.at[d, k] and k not in held]
    sig = (sells, cand[:free])
e = pd.Series(eq, sess)
s = stats(e); print(f"sleeve {SLEEVE:,.0f} -> {e.iloc[-1]:,.0f}  cagr {s['cagr']:.2%}  sharpe {s['sharpe']:.2f}  max dd {s['max_dd']:.2%}  trades {len(trades)}")
t = pd.DataFrame(trades, columns=['name', 'in', 'in px', 'out', 'out px']); t['pnl'] = t['out px'] / t['in px'] - 1
print(f"closed: win rate {(t.pnl > 0).mean():.0%}, avg {t.pnl.mean():.1%}, median days held {(t.out - t['in']).dt.days.median():.0f}")
d = sess[-1]; tot = e.iloc[-1]
print(f'\nholdings after {d.date()} (pnl on unadjusted close, dividends excluded):')
for k, (u, d0, p0) in held.items():
    print(f"  {k:6} since {d0.date()} @ {p0:.2f}  now {C.at[d, k]:.2f}  {C.at[d, k] / p0 - 1:+.1%}  value {u * V.at[d, k]:,.0f}  "
          f"DD {D.at[d, k]:+.2f}  RSI {RSI.at[d, k]:.1f} / MA {RM.at[d, k]:.1f}{'  weak: red DD, RSI under MA' if D.at[d, k] <= 0 and RSI.at[d, k] < RM.at[d, k] else ''}")
print(f'  cash/T-bills {cash:,.0f}')
sells, buys = sig
print(f'\norders for the next close ({len(sells)} sell, {len(buys)} buy):')
for k in sells: print(f'  SELL all {k}')
for k in buys: print(f'  BUY  {k}  ~{int(tot / n // C.at[d, k])} sh  ({tot / n:,.0f} at {C.at[d, k]:.2f})')
if not sells and not buys: print('  none')
