"""RSI-50 momentum system on 4h crypto (video jvKNDZ0ucSA: Freqtrade, Binance spot, 8 large caps, 2020-05..2026-03, 4h "+6047%,
DD 18.5%, 855 trades" vs the market +1656%), 2026-12-23. Long only, rules as stated:
- filter: close > EMA200.
- entry A: RSI(14) crosses above its EMA(9) while that EMA > 50. Entry B: RSI went above 56, then pulls back into 44-55 while the
  RSI EMA > 50 (arms above 56, disarms on entry or RSI < 44).
- exit: EMA20 crosses below EMA50, or a stop 1.5 ATR(14) below the entry (intrabar, a gap fills at the open).
Signals at the bar close, filled at the next open. One position per coin; portfolio = equal 1/8 notional per coin, not compounded
inside a trade. Fees 0.1% a side (Binance taker, Freqtrade default) and 0.05%. EODHD 1h resampled to UTC 4h, 2020-10..2026-12.
Compared with equal-weight buy & hold; IS 2020-23 | OOS 2024+; tails per trade.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/crypto_rsi50.py"""
import numpy as np
import pandas as pd
from engine import data

s = open('engine/experiments/btc_big4h.py').read()
exec(s[s.index('def bars4h'):s.index('def run(')])
COINS = ('BTC', 'ETH', 'BNB', 'SOL', 'XRP', 'ADA', 'DOGE', 'AVAX')


def rsi(c, n=14):
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n).mean(), (-d).clip(lower=0).ewm(alpha=1 / n).mean()
    return 100 - 100 / (1 + up / dn)


def run(df, fee):
    o, h, l, c = (df[k].values for k in 'ohlc')
    cs = df.c
    r = rsi(cs)
    re = r.ewm(span=9).mean()
    e200, e20, e50 = (cs.ewm(span=n).mean().values for n in (200, 20, 50))
    atr = pd.concat([df.h - df.l, (df.h - cs.shift()).abs(), (df.l - cs.shift()).abs()], axis=1).max(axis=1).ewm(alpha=1 / 14).mean().values
    r, re = r.values, re.values
    pnl, trades = np.zeros(len(c)), []
    pos, pend, armed, e, stop, m = False, False, False, 0, 0, 0
    for t in range(200, len(c)):
        if pend:
            pend, pos, e, m = False, True, o[t], o[t]
            stop = e - 1.5 * atr[t - 1]
            pnl[t] -= fee
            ent = t
        if pos:
            if l[t] <= stop:
                px = min(o[t], stop)
                pnl[t] += (px - m) / e - fee
                trades.append((df.index[ent], (px / e - 1) - 2 * fee))
                pos = False
            else:
                pnl[t] += (c[t] - m) / e
                m = c[t]
                if e20[t] < e50[t] and e20[t - 1] >= e50[t - 1]:      # exit at the next open
                    pnl[t + 1 if t + 1 < len(c) else t] += (o[min(t + 1, len(c) - 1)] - c[t]) / e - fee
                    trades.append((df.index[ent], (o[min(t + 1, len(c) - 1)] / e - 1) - 2 * fee))
                    pos = False
                    continue
        if r[t] > 56:
            armed = True
        if r[t] < 44:
            armed = False
        if not pos and c[t] > e200[t] and re[t] > 50:
            a = r[t] > re[t] and r[t - 1] <= re[t - 1]
            b = armed and 44 <= r[t] <= 55
            if a or b:
                pend, armed = True, False
    return pd.Series(pnl, df.index), pd.DataFrame(trades, columns=['a', 'r'])


def st(x):
    x = x.resample('D').sum()
    eq = (1 + x).cumprod()
    return f"tot {eq.iloc[-1] - 1:+7.0%} CAGR {eq.iloc[-1] ** (365 / len(x)) - 1:+6.1%} Sh {x.mean() / x.std() * 365 ** .5:+.2f} DD {(eq / eq.cummax() - 1).min():+.1%}"


B = {k: bars4h(f"{k}-USD.CC") for k in COINS}
out = [__doc__.split('\n')[0], ' '.join(f"{k} {v.index[0]:%Y-%m}" for k, v in B.items())]
bh = pd.concat({k: v.c.pct_change() for k, v in B.items()}, axis=1).fillna(0).mean(axis=1)
for fee in (.001, .0005):
    R, T = {}, []
    for k, df in B.items():
        R[k], t = run(df, fee)
        t['coin'] = k
        T.append(t)
    P = pd.concat(R, axis=1).fillna(0).mean(axis=1)
    T = pd.concat(T)
    out.append(f"\nfee {fee:.2%} a side; trades {len(T)}")
    for lab, sl in (('all', slice(None)), ('IS 2020-23', slice(None, '2023')), ('OOS 2024+', slice('2024', None)), ('2026', slice('2026', None))):
        out.append(f"  {lab:10s} system {st(P[sl])} | B&H {st(bh[sl])}")
    top = T.r.nlargest(len(T) // 20).sum()
    out.append(f"  trades: win {(T.r > 0).mean():.0%} mean {T.r.mean():+.2%} median {T.r.median():+.2%}; top 5% {top:+.0%} vs rest {T.r.sum() - top:+.0%}")
    out.append("  per coin sum (all / OOS): " + ', '.join(f"{k} {g.r.sum():+.0%}/{g[g.a >= '2024'].r.sum():+.0%}" for k, g in T.groupby('coin')))
    out.append("  by year (portfolio): " + ' '.join(f"{y} {v:+.0%}" for y, v in P.groupby(P.index.year).sum().items()))
print('\n'.join(out))
open('engine/reports/crypto_rsi50.txt', 'w').write('\n'.join(out) + '\n')
