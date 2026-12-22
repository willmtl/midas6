"""Sector ETF sleeve next to the final QQQ wheel: DD score (isortino vs SPY) picks the sectors. Mixed 20/80 and 30/70 with
the wheel, weights reset daily (shortcut: no drift, no rebalance cost). IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions); tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
e = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))[0].reindex(sess)
rw = e.pct_change().fillna(0)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close

SEC = ('XLK', 'XLF', 'XLE', 'XLV', 'XLI', 'XLP', 'XLU', 'XLY', 'XLB', 'XLRE', 'XLC')
spy = data.bars('SPY', start='2016-12-01').adj_close
A = pd.DataFrame({k: data.bars(k, start='2016-12-01').adj_close for k in SEC})
D = pd.DataFrame({k: ind.independent(A[k].dropna(), spy, Config().stock).isortino for k in SEC}).reindex(sess).ffill()
RSI = A.apply(lambda a: ind.rsi(a.dropna())); RM = RSI.rolling(14).mean()
RSI, RM = RSI.reindex(sess).ffill(), RM.reindex(sess).ffill()
# holding returns incl. dividends (adj_close is split-only; the sleeve collects the ETFs' distributions)
R = pd.DataFrame({k: total_return(k, start='2016-12-01')[0] for k in SEC}).pct_change().reindex(sess).fillna(0)
up = lambda a, b: (a > b) & (a.shift(1) <= b.shift(1))
G = D > 0
N3 = up(RSI, RM).astype(int).rolling(3, min_periods=1).max().astype(bool) & (RSI > RM) & G   # same entry as the top-3 stock sleeve
X0 = ~G & up(RM, RSI)                                                        # red DD + RSI crosses down its MA

def slots(N, X, P, n=3, cost=0.001, every=None, names=SEC, pick=lambda d, k: (k,), RA=None):   # n equal slots, T-bills when empty; every=k: replace the book with the top n green names every k sessions
    # pick(d, k): what a slot for sector k buys at entry (default the ETF itself), returns from RA (default R)
    RA = R if RA is None else RA
    held, pos = {}, []
    for i, d in enumerate(sess):
        if every:
            if i % every == 0: held = {k: held.get(k) or pick(d, k) for k in P.loc[d, [k for k in names if N.at[d, k]]].nlargest(n).index}
        else:
            for k in [k for k in held if X.at[d, k]]: del held[k]
            for k in P.loc[d, [k for k in names if N.at[d, k] and k not in held]].sort_values(ascending=False).index[:n - len(held)]: held[k] = pick(d, k)
        pos.append(frozenset(held.items()))
    hs = [frozenset()] * 2 + pos[:-2]   # signal on the close, fill at the next close
    r = pd.Series([(sum(RA.loc[d, list(ts)].mean() for _, ts in x) + (n - len(x)) * tb[d]) / n for d, x in zip(sess, hs)], sess)
    r = r - cost / n * pd.Series([len(x ^ y) for x, y in zip(hs, [frozenset()] + hs[:-1])], sess); r.attrs['pos'] = pos   # holdings after each close
    return r, dict(pos[-1])

nq = tuple(k for k in SEC if k not in ('XLK', 'XLC', 'XLY'))
S = {'DD/RSI entry, top 3, parked exit': slots(N3, X0, D), 'DD/RSI entry, top 3, parked exit, no XLK/XLC/XLY': slots(N3, X0, D, names=nq),
     'top 3 green DD, weekly': slots(G, None, D, every=5), 'top 3 green DD, weekly, no XLK/XLC/XLY': slots(G, None, D, every=5, names=nq),
     'top 1 green DD, weekly': slots(G, None, D, n=1, every=5), 'equal-weight 11 sectors (control)': (R.mean(axis=1), None)}
# most oversold that just went green: DD crossed up through 0 in the last 5 sessions, ranked by depth below the 52-week high or lowest 20-day RSI
NG = up(D, 0 * D).astype(int).rolling(5, min_periods=1).max().astype(bool) & G
DEEP = (1 - A / A.rolling(252).max()).reindex(sess).ffill()
LOW = -RSI.rolling(20).min()
for n in (1, 3):
    for pn, p in (('deepest below 52w high', DEEP), ('lowest 20d RSI', LOW)):
        for xn, x in (('parked exit', X0), ('exit on red DD', ~G)):
            S[f'just green, {pn}, top {n}, {xn}'] = slots(NG, x, p, n=n)

eq = lambda r: CAP * (1 + r).cumprod()
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
yr = lambda v: (v.groupby(v.index.year).last() / v.groupby(v.index.year).last().shift(1, fill_value=v.iloc[0]) * 100 - 100).round(1)
if __name__ == '__main__':
    print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
    print(f"{'wheel alone':60s} {f(e)} | {f(e[IS])} | {f(e[OOS])}  2022 {yr(e).get(2022):5.1f}")
    for k, (r, last) in S.items():
        print(f"{k:60s} sleeve {f(eq(r))}  corr to wheel {r.corr(rw):5.2f}  2022 {yr(eq(r)).get(2022):5.1f}  now {sorted(last) if last is not None else '-'}")
        for w in (0.2, 0.3):
            m = eq((1 - w) * rw + w * r)
            print(f"{'':4s}{w:.0%} mix{'':52s} {f(m)} | {f(m[IS])} | {f(m[OOS])}  2022 {yr(m).get(2022):5.1f}")
    print('DD now', D.iloc[-1].round(2).sort_values(ascending=False).to_dict())
