"""Call / put walls (r/Daytrading "trade like a pro using options data", 1domoxh): call wall = strike with the most call
OI, put wall = strike with the most put OI. Claims: (a) walls are resistance / support that "hold a majority of the
time", (b) walls bound the day's range, (c) an overnight wall shift up is bullish, down bearish.
OI dated d = OCC count at d's open (known before the open). Summed over expirations <= 30 DTE, strikes within +/-10% of
the prior close. (a) day d opens below the call wall and trades through it: hold = close below it; placebo = same test at
a level the same % from the open taken from another day's wall (20 shuffles). Put wall mirrored. (b) close inside
[put wall, call wall] vs placebo. (c) shift s = sign(dCW) + sign(dPW); open d -> close d and open d -> close d+4 by s;
timing rule = hold the ETF open d -> open d+1 unless s < 0 (or only when s > 0), 1 bp per switch, vs buy-hold.
Columns all | IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/walls.py"""
import numpy as np, pandas as pd
from engine import data

TICKERS = ('SPY', 'QQQ', 'IWM')
rng = np.random.default_rng(0)


def stats(x):
    x = pd.Series(x, dtype=float).dropna()
    if len(x) < 2:
        return f"{len(x):5d}"
    return f"{len(x):5d} {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)):+.1f}"


def perf(r):
    r = r.dropna()
    return f"CAGR {((1 + r).prod() ** (252 / len(r)) - 1) * 100:5.1f}% Sh {r.mean() / r.std() * np.sqrt(252):4.2f} " \
           f"DD {((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100:5.1f}%"


def split(df, f):
    return ' | '.join(f(g) for g in (df, df[~df.oos], df[df.oos]))


for tk in TICKERS:
    oi = pd.concat([data.open_interest(tk, y) for y in range(2020, 2027)], ignore_index=True)
    oi = oi.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float})
    b = data.bars(tk)
    prev = b.close.shift(1)
    oi = oi[((oi.expiration - oi.date).dt.days <= 30) & oi.date.isin(b.index)]
    oi = oi[(oi.strike / prev.reindex(oi.date).values - 1).abs() <= 0.10]
    w = oi.groupby(['date', 'right', 'strike']).open_interest.sum().reset_index()
    w = w.loc[w.groupby(['date', 'right']).open_interest.idxmax()].pivot(index='date', columns='right', values='strike')
    df = b.join(w.rename(columns={'C': 'cw', 'P': 'pw'}), how='inner').dropna(subset=['cw', 'pw'])
    df['oos'] = df.index.year >= 2024
    sp = data.splits(tk)
    if len(sp):                                     # a split day breaks the wall shift
        df = df[~df.index.isin(pd.to_datetime(sp['execution_date']))]
    print(f"\n=== {tk} {df.index[0].date()}..{df.index[-1].date()} days {len(df)}  call wall {((df.cw / df.open - 1) * 100).median():+.1f}%"
          f"  put wall {((df.pw / df.open - 1) * 100).median():+.1f}% from open (median)")

    # (a) resistance / support hold rate vs placebo levels
    def hold(d, cw, pw):
        up, dn = (d.open < cw) & (d.high >= cw), (d.open > pw) & (d.low <= pw)
        return (d.close < cw)[up], (d.close > pw)[dn], ((d.close >= pw) & (d.close <= cw))
    real = hold(df, df.cw, df.pw)
    plac = [[], [], []]
    for _ in range(20):
        perm = rng.permutation(len(df))
        cw = df.open * (df.cw / df.open).values[perm]
        pw = df.open * (df.pw / df.open).values[perm]
        for i, x in enumerate(hold(df, cw, pw)):
            plac[i].append(x)
    for i, name in enumerate(('call wall holds', 'put wall holds', 'close in range')):
        def f(g, i=i):
            r = real[i][real[i].index.isin(g.index)]
            p = pd.concat([x[x.index.isin(g.index)] for x in plac[i]])
            return f"{len(r):4d} {r.mean() * 100:3.0f}% vs plac {p.mean() * 100:3.0f}%"
        print(f"  {name:16s} {split(df, f)}")

    # (c) wall shift direction
    df['s'] = np.sign(df.cw.diff()) + np.sign(df.pw.diff())
    df['oc'] = (df.close / df.open - 1) * 100
    df['oc5'] = (df.close.shift(-4) / df.open - 1) * 100
    for k in (-2, -1, 0, 1, 2):
        print(f"  s={k:+d} open->close {split(df, lambda g: stats(g.oc[g.s == k]))}")
    for col in ('oc', 'oc5'):
        print(f"  {col:3s} s>0 minus s<0 {split(df, lambda g: f'{g[col][g.s > 0].mean() - g[col][g.s < 0].mean():+.3f}')}")
    dv = data.dividends(tk)   # raw opens: add the ex-dividend cash back (the holder over the ex-date open keeps it)
    dvc = (pd.Series(dv.cash_amount.values, pd.to_datetime(dv.ex_dividend_date)).groupby(level=0).sum()
           if len(dv) else pd.Series(dtype=float)).reindex(b.index).fillna(0).cumsum()   # df skips sessions: cash with ex-date in (d, next d]
    oo = (df.open.shift(-1) + dvc.reindex(df.index).diff().shift(-1)) / df.open - 1
    for name, pos in (('buy-hold', pd.Series(1.0, df.index)), ('flat if s<0', (df.s >= 0).astype(float)),
                      ('long if s>0', (df.s > 0).astype(float))):
        r = pos * oo - pos.diff().abs().fillna(0) * 1e-4
        print(f"  {name:12s} in {pos.mean() * 100:3.0f}%  {split(df, lambda g: perf(r[g.index]))}")
