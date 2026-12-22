"""Thousands of Reddit daily-bar setups at once (r/Daytrading, r/algotrading, r/stocks, r/futures): ~35 rule families
(trend: SMA/EMA/MACD/Donchian/TSMOM/Supertrend/ADX/Keltner/Bollinger/52w high; mean reversion: RSI(2/3/14), Connors,
IBS, down streaks, Bollinger/SMA dips, stochastic, Williams %R, CCI, big down day, volume capitulation; momentum
follow-through) x parameter grids x 100 tickers: 40 ETFs standing in for futures (index, bonds, gold, silver, oil, gas,
grains, copper, dollar, FX, credit, countries, sectors; Polygon has no futures) and 60 large caps (today's names:
survivorship flatters every rule and buy-hold alike). Trend rules also long/short.
Signal at the close, held from the next session, 1 bp a side, cash earns 0, no borrow cost. Polygon daily from 2016-12:
in-sample 2017-2021, out-of-sample 2022+. Overfitting check: the top in-sample picks vs random picks, out of sample.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/reddit_mass.py"""
import os
import itertools
import warnings
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

COST, IS, OOS = 1e-4, slice('2017-01-01', '2021-12-31'), slice('2022-01-01', None)
ETFS = ('SPY QQQ IWM DIA MDY TLT IEF SHY TIP GLD SLV USO UNG DBA DBC CPER UUP FXE FXY FXB FXA HYG LQD EMB EEM EFA EWJ '
        'FXI EWZ INDA XLE XLF XLK XLV XLU XLI XLP XLB SMH XBI').split()
STOCKS = ('AAPL MSFT NVDA AMZN GOOGL META TSLA AVGO AMD NFLX COST JPM V MA UNH HD PG XOM CVX LLY ABBV MRK PEP KO WMT BAC '
          'DIS ADBE CRM ORCL INTC CSCO QCOM TXN MU AMAT LRCX PYPL SHOP UBER ABNB COIN PLTR SNOW CRWD PANW NOW INTU BA CAT '
          'GE GS MS NKE SBUX MCD T VZ ISRG').split()


def state(entry, exit_):
    """1 from an entry close until an exit close (entry wins ties)."""
    return pd.Series(np.where(entry, 1.0, np.where(exit_, 0.0, np.nan)), entry.index).ffill().fillna(0)


def hold(entry, n):
    return entry.astype(float).rolling(n, min_periods=1).max()


def rsi(c, n):
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n).mean(), (-d.clip(upper=0)).ewm(alpha=1 / n).mean()
    return 100 - 100 / (1 + up / dn)


def atr(b, n):
    tr = pd.concat([b.high - b.low, (b.high - b.close.shift()).abs(), (b.low - b.close.shift()).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n).mean()


def supertrend(b, n, k):
    mid, a = (b.high + b.low) / 2, atr(b, n)
    up, dn, c = (mid + k * a).values, (mid - k * a).values, b.close.values
    pos, lo, hi = np.zeros(len(c)), dn[0], up[0]
    for i in range(1, len(c)):
        lo = max(dn[i], lo) if c[i - 1] > lo else dn[i]
        hi = min(up[i], hi) if c[i - 1] < hi else up[i]
        pos[i] = 1 if c[i] > hi else 0 if c[i] < lo else pos[i - 1]
    return pd.Series(pos, b.index)


def adx(b, n):
    upm, dnm = b.high.diff(), -b.low.diff()
    pdm = pd.Series(np.where((upm > dnm) & (upm > 0), upm, 0), b.index)
    ndm = pd.Series(np.where((dnm > upm) & (dnm > 0), dnm, 0), b.index)
    a = atr(b, n)
    pdi, ndi = 100 * pdm.ewm(alpha=1 / n).mean() / a, 100 * ndm.ewm(alpha=1 / n).mean() / a
    return 100 * ((pdi - ndi).abs() / (pdi + ndi)).ewm(alpha=1 / n).mean(), pdi, ndi


def stoch(b, n):
    lo, hi = b.low.rolling(n).min(), b.high.rolling(n).max()
    return 100 * (b.close - lo) / (hi - lo)


def rules():
    """(family, params, trend?, fn(b) -> 0/1 long position, warm-up sessions: long/short is flat until the rule is defined)."""
    R = []
    add = lambda fam, p, trend, f, L=0: R.append((fam, p, trend, f, L))
    for n in (10, 20, 50, 100, 150, 200):
        add('close>SMA', n, 1, lambda b, n=n: (b.close > b.close.rolling(n).mean()).astype(float), n)
    for f, s in ((5, 20), (10, 50), (20, 50), (50, 200), (20, 100)):
        add('SMA cross', f'{f}/{s}', 1, lambda b, f=f, s=s: (b.close.rolling(f).mean() > b.close.rolling(s).mean()).astype(float), s)
    for f, s in ((9, 21), (8, 21), (12, 26), (21, 55)):
        add('EMA cross', f'{f}/{s}', 1, lambda b, f=f, s=s: (b.close.ewm(span=f).mean() > b.close.ewm(span=s).mean()).astype(float), s)
    for f, s, g in ((12, 26, 9), (5, 35, 5)):
        def macd(b, f=f, s=s, g=g):
            m = b.close.ewm(span=f).mean() - b.close.ewm(span=s).mean()
            return (m > m.ewm(span=g).mean()).astype(float)
        add('MACD', f'{f}/{s}/{g}', 1, macd, s + g)
    for n, m in ((20, 10), (55, 20), (20, 20), (100, 50)):
        add('Donchian', f'{n}/{m}', 1, lambda b, n=n, m=m: state(b.close > b.high.shift().rolling(n).max(),
                                                                  b.close < b.low.shift().rolling(m).min()), n + 1)
    for n in (21, 63, 126, 252):
        add('TSMOM', n, 1, lambda b, n=n: (b.close.pct_change(n) > 0).astype(float), n)
    for n, k in ((10, 2), (10, 3), (20, 3)):
        add('Supertrend', f'{n}/{k}', 1, lambda b, n=n, k=k: supertrend(b, n, k), n)
    for t in (20, 25):
        add('ADX+DI', t, 1, lambda b, t=t: (lambda a, p, m: ((a > t) & (p > m)).astype(float))(*adx(b, 14)), 28)
    for k in (1, 2):
        add('Keltner break', k, 1, lambda b, k=k: state(b.close > b.close.ewm(span=20).mean() + k * atr(b, 20),
                                                       b.close < b.close.ewm(span=20).mean()), 20)
    add('BB break', '20/2', 1, lambda b: state(b.close > b.close.rolling(20).mean() + 2 * b.close.rolling(20).std(),
                                              b.close < b.close.rolling(20).mean()), 20)
    for x in (.98, .95):
        add('near 52w high', x, 1, lambda b, x=x: (b.close >= x * b.close.rolling(252).max()).astype(float), 252)
    for n, lo, hi in [(2, l, h) for l in (5, 10, 20) for h in (50, 70, 90)] + [(3, l, h) for l in (10, 20) for h in (50, 80)] + \
                     [(14, l, h) for l in (30, 40) for h in (50, 70)]:
        add('RSI dip', f'{n}<{lo}>{hi}', 0, lambda b, n=n, lo=lo, hi=hi: state(rsi(b.close, n) < lo, rsi(b.close, n) > hi))
    for lo in (5, 10):
        add('Connors RSI2', lo, 0, lambda b, lo=lo: state((rsi(b.close, 2) < lo) & (b.close > b.close.rolling(200).mean()),
                                                         b.close > b.close.rolling(5).mean()))
    for x in (.1, .2, .3):
        add('IBS', x, 0, lambda b, x=x: ((b.close - b.low) / (b.high - b.low) < x).astype(float))
    for n in (2, 3, 4, 5):
        add('down streak', n, 0, lambda b, n=n: state((b.close.diff() < 0).rolling(n).sum() == n, b.close.diff() > 0))
    for k in (1.5, 2, 2.5):
        add('BB dip', k, 0, lambda b, k=k: state(b.close < b.close.rolling(20).mean() - k * b.close.rolling(20).std(),
                                                b.close > b.close.rolling(20).mean()))
    for n, x in itertools.product((20, 50), (.03, .05, .10)):
        add('SMA dip', f'{n}/{x}', 0, lambda b, n=n, x=x: state(b.close < (1 - x) * b.close.rolling(n).mean(),
                                                              b.close > b.close.rolling(n).mean()))
    for n in (5, 10, 20):
        add('n-day low', n, 0, lambda b, n=n: state(b.close <= b.close.rolling(n).min(), b.close > b.close.rolling(5).mean()))
    for n in (5, 14):
        add('stochastic', n, 0, lambda b, n=n: state(stoch(b, n) < 20, stoch(b, n) > 80))
    for n in (2, 10):
        add('Williams %R', n, 0, lambda b, n=n: state(stoch(b, n) < 10, stoch(b, n) > 80))
    add('CCI', 20, 0, lambda b: (lambda tp: (lambda cci: state(cci < -100, cci > 0))(
        (tp - tp.rolling(20).mean()) / (.015 * tp.rolling(20).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True))))(
        (b.high + b.low + b.close) / 3))
    for k, n in itertools.product((2, 3), (1, 5)):
        add('big down day', f'{k}sd/{n}d', 0, lambda b, k=k, n=n: hold(
            b.close.pct_change() < -k * b.close.pct_change().rolling(60).std(), n))
        add('big up day', f'{k}sd/{n}d', 0, lambda b, k=k, n=n: hold(
            b.close.pct_change() > k * b.close.pct_change().rolling(60).std(), n))
    for n in (3, 5):
        add('capitulation', n, 0, lambda b, n=n: hold((b.volume > 2 * b.volume.rolling(20).mean()) & (b.close < b.open), n))
    add('close>prior high', 1, 0, lambda b: (b.close > b.high.shift()).astype(float))
    add('inside-day break', 5, 0, lambda b: hold((b.close > b.high.shift()) & (b.high.shift() < b.high.shift(2)) &
                                                 (b.low.shift() > b.low.shift(2)), 5))
    return R


def sharpe(x):
    return x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0.0


def cagr(x):
    return (1 + x).prod() ** (252 / max(len(x), 1)) - 1


warnings.filterwarnings("ignore")
RULES = rules()
rows, port = [], {}
for tk in ETFS + STOCKS:
    try:
        raw = data.bars(tk, start='2016-12-01')
    except Exception as e:
        print(tk, 'skip', e); continue
    k = raw.adj_close / raw.close
    b = pd.DataFrame({c: raw[c] * k for c in ('open', 'high', 'low', 'close')}).assign(volume=raw.volume / k)   # raw volume -> split-adjusted
    r = total_return(tk, "2016-12-01")[0].reindex(b.index).pct_change().fillna(0)   # with dividends (bond / dividend ETFs)
    grp = 'ETF' if tk in ETFS else 'stock'
    rows.append(dict(tk=tk, grp=grp, fam='buy-hold', p='', side='long', is_shp=sharpe(r[IS]), oos_shp=sharpe(r[OOS]),
                     is_cagr=cagr(r[IS]), oos_cagr=cagr(r[OOS]), expo=1.0))
    port.setdefault((grp, 'buy-hold', '', 'long'), []).append(r)
    for fam, p, trend, f, L in RULES:
        long = f(b).fillna(0)
        for side, pos in [('long', long)] + ([('long/short', (2 * long - 1).where(np.arange(len(b)) >= L, 0))] if trend else []):
            pos = pos.where(b.close.notna(), 0)
            x = pos.shift().fillna(0) * r - pos.diff().abs().fillna(0) * COST
            rows.append(dict(tk=tk, grp=grp, fam=fam, p=str(p), side=side, is_shp=sharpe(x[IS]), oos_shp=sharpe(x[OOS]),
                             is_cagr=cagr(x[IS]), oos_cagr=cagr(x[OOS]), expo=pos.abs().mean()))
            port.setdefault((grp, fam, str(p), side), []).append(x)

df = pd.DataFrame(rows)
bh = df[df.fam == 'buy-hold'].set_index('tk')
df = df[df.fam != 'buy-hold'].copy()
df['is_ex'] = df.is_shp - df.tk.map(bh.is_shp)
df['oos_ex'] = df.oos_shp - df.tk.map(bh.oos_shp)
_tmp = str('/app/engine/.cache/mass.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, '/app/engine/.cache/mass.parquet')
print(f"{len(RULES)} rule configs, {len(df)} rule x ticker x side strategies on {df.tk.nunique()} tickers")
print(f"rank corr in-sample vs out-of-sample Sharpe excess over buy-hold: {df.is_ex.rank().corr(df.oos_ex.rank()):+.2f}")
print(f"share beating buy-hold Sharpe: IS {(df.is_ex > 0).mean() * 100:.0f}%  OOS {(df.oos_ex > 0).mean() * 100:.0f}%")
for n in (20, 100, 500):
    top = df.nlargest(n, 'is_ex')
    print(f"top {n:3d} by IS excess: IS ex {top.is_ex.mean():+.2f}  OOS ex {top.oos_ex.mean():+.2f}  OOS beat B&H "
          f"{(top.oos_ex > 0).mean() * 100:.0f}%  OOS Sharpe {top.oos_shp.mean():.2f}  OOS CAGR {top.oos_cagr.mean() * 100:.1f}%")
rnd = np.random.default_rng(0)
pl = [df.iloc[rnd.choice(len(df), 100, replace=False)].oos_ex.mean() for _ in range(1000)]
print(f"random 100 picks OOS ex: mean {np.mean(pl):+.2f}, 95% band {np.percentile(pl, 2.5):+.2f}..{np.percentile(pl, 97.5):+.2f}")
print("\ntop 25 by IS excess:")
print(df.nlargest(25, 'is_ex')[['tk', 'fam', 'p', 'side', 'is_shp', 'oos_shp', 'is_ex', 'oos_ex', 'oos_cagr', 'expo']]
      .round(2).to_string(index=False))
print("\nby family (median over params x tickers):")
print(df.groupby(['grp', 'fam', 'side'])[['is_ex', 'oos_ex']].median().round(2)
      .assign(both=lambda x: (x.is_ex > 0) & (x.oos_ex > 0)).sort_values('oos_ex', ascending=False).to_string())

# equal-weight portfolio of one rule config over a whole group: fewer, sturdier strategies
P = []
for (grp, fam, p, side), xs in port.items():
    x = pd.concat(xs, axis=1).mean(axis=1)
    P.append(dict(grp=grp, fam=fam, p=p, side=side, is_shp=sharpe(x[IS]), oos_shp=sharpe(x[OOS]), oos_cagr=cagr(x[OOS]),
                  oos_dd=((1 + x[OOS]).cumprod() / (1 + x[OOS]).cumprod().cummax().clip(lower=1) - 1).min()))
P = pd.DataFrame(P)
for grp, g in P.groupby('grp'):
    ref = g[g.fam == 'buy-hold'].iloc[0]
    print(f"\n{grp} equal-weight books: buy-hold IS Sharpe {ref.is_shp:.2f} OOS {ref.oos_shp:.2f} CAGR {ref.oos_cagr * 100:.1f}% "
          f"DD {ref.oos_dd * 100:.0f}%; rank corr IS/OOS {g.is_shp.rank().corr(g.oos_shp.rank()):+.2f}; "
          f"beat B&H OOS {(g.oos_shp > ref.oos_shp).sum()}/{len(g) - 1}")
    print(g.nlargest(12, 'is_shp').round(2).to_string(index=False))
    print('best OOS (hindsight):'); print(g.nlargest(5, 'oos_shp').round(2).to_string(index=False))
