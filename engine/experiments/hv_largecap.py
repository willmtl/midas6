"""Wheel rules for high-volatility large caps, standalone. Universe point-in-time each month start: Polygon market cap
>= $50B and 60-session realized vol >= 40%, from a candidate list that includes names that later fell (ZM, MRNA, PYPL,
INTC, NIO...), not only today's winners. Market cap = Polygon month-start weighted shares (scaled to today's split basis,
as top_mcap.py) x adjusted close. `universe` prints the monthly universe; default runs the rule grid:
put delta 0.20/0.30, 7/30 DTE; put gate all days / 20d RV above its own 1y median / top third of its 1y; no puts
within 0/7/30 days before the name's own report; assigned shares wheeled (0.20 call daily) or sold at the next close.
Book = equal weight over the names in the universe at the last month-end (shortcut: a name's open position drops out
of the book when it leaves the universe). Rules ranked on 2021-23 Sharpe, checked 2024+.
  deck-stack exec backend -- python -m engine.experiments.hv_largecap [universe]"""
import dataclasses, itertools, json, multiprocessing as mp, os, sys, urllib.error
import numpy as np
import pandas as pd
from engine import data

CANDS = ('TSLA NVDA AMD META NFLX AVGO MU PLTR SNOW CRWD PANW COIN SHOP UBER ABNB MRNA ZM PYPL INTC XYZ NIO RIVN LCID SMCI '
         'ARM MSTR APP HOOD ANET NOW DDOG NET SE BNTX ENPH BA AMZN GOOGL AAPL MSFT ORCL CRM ADBE QCOM AMAT LRCX KLAC MRVL '
         'DELL BABA PDD JD DASH CVNA RBLX LLY GE F GM INTU TXN NKE SBUX DIS').split()
CAP, VOL = 50e9, 0.40


def shares(tk, months):
    def build():
        out = {}
        for m in months:
            try:   # 404 before a ticker existed under this symbol
                r = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{tk}?date={m:%Y-%m-%d}"
                                         f"&apiKey={os.environ['POLYGON_API_KEY']}"))['results']
                out[m] = r.get('weighted_shares_outstanding') or r.get('share_class_shares_outstanding')
            except urllib.error.HTTPError:
                out[m] = None
        return pd.DataFrame({'month': list(out), 'shares': list(out.values())})
    s = data._cached(f"shares/{tk}_{months[0]:%Y%m}_{months[-1]:%Y%m}", build).set_index('month')['shares'].astype(float)
    sp = data.splits(tk)
    last = s.dropna().iloc[-1] if s.notna().any() else np.nan
    for m in s.index:   # Polygon counts before a later split are pre-split: pick the later-split factor nearest today's count
        f, cands = 1.0, [1.0]
        for _, x in sp[pd.to_datetime(sp.execution_date) > m].sort_values('execution_date').iterrows():
            f *= x.split_to / x.split_from; cands.append(f)
        s[m] = s[m] * min(cands, key=lambda c: abs(np.log(s[m] * c / last))) if s[m] == s[m] else np.nan
    return s


def universe(start='2020-10-01'):
    months = pd.date_range(start, pd.Timestamp.today(), freq='MS')
    px, mc = {}, {}
    for t in CANDS:
        try:
            px[t] = data.bars(t, start='2020-06-01')['adj_close']
            mc[t] = shares(t, months).reindex(px[t].index, method='ffill') * px[t]
        except Exception as e:
            print(t, 'skip', type(e).__name__, str(e)[:80])
    px, mc = pd.DataFrame(px), pd.DataFrame(mc)
    rv = px.pct_change().rolling(60).std() * np.sqrt(252)
    ends = px.index[px.index.to_series().groupby(px.index.to_period('M')).transform('max') == px.index]   # last session of each month
    return ((mc.loc[ends] >= CAP) & (rv.loc[ends] >= VOL)), px


def run(job):
    t, (pd_, dte, gate, skip, assign) = job
    try:
        puts = INU[t] & G[gate][t]
        if skip:
            puts &= ~earnings_block(BT.sessions, days=skip, names=(t,))
        kw = dict(calls=pd.Series(True, SESS), cd=0.20) if assign == 'wheel' else dict(calls=pd.Series(False, SESS), exit=pd.Series(True, SESS))
        e = wheel(BT, t, roll=False, pd_=pd_, dte=dte, puts=puts, **kw)[0].reindex(SESS)
        return job, e.pct_change()
    except Exception as x:
        return job, f"{type(x).__name__} {str(x)[:80]}"


def sharpe(r):
    return r.mean() / r.std() * 252 ** .5


def row(r):
    e = (1 + r.fillna(0)).cumprod()
    return f"{(e.iloc[-1] ** (252 / len(e)) - 1) * 100:6.1f} / {sharpe(r):5.2f} / {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f}"


if __name__ == '__main__' and sys.argv[1:] == ['universe']:
    u, px = universe()
    print('names per month:', u.sum(1).describe().round(1).to_dict())
    for y, g in u['2020-12':].groupby(u['2020-12':].index.year):
        print(y, {t: int(n) for t, n in g.sum().sort_values(ascending=False).items() if n})

elif __name__ == '__main__':
    from engine.backtest import Backtest
    from engine.config import Config
    from engine.experiments.wheel import wheel, earnings_block
    u, px = universe()
    names = [t for t in u.columns if u['2020-12':][t].any()]
    BT = Backtest(dataclasses.replace(Config(), universe=tuple(names)), '2021-01-04')
    SESS = pd.DatetimeIndex(BT.sessions)
    INU = u[names].astype(float).reindex(SESS.union(u.index)).ffill().reindex(SESS).fillna(0).astype(bool)   # month-end signal, puts from the next fill
    rv = px[names].pct_change().rolling(20).std()
    G = {'all': pd.DataFrame(True, SESS, names), 'rv>med1y': (rv > rv.rolling(252).median()).reindex(SESS).fillna(False),
         'rv>top3rd1y': (rv > rv.rolling(252).quantile(2 / 3)).reindex(SESS).fillna(False)}
    combos = list(itertools.product((0.20, 0.30), (7, 30), G, (0, 7, 30), ('wheel', 'sell')))
    for t in names:   # earnings cache warm-up before forking
        try: data.earnings(t)
        except Exception: pass
    with mp.get_context('fork').Pool(24) as pool:
        out = dict(pool.map(run, [(t, c) for t in names for c in combos], chunksize=4))
    bad = sorted({j[0] for j, r in out.items() if isinstance(r, str)})
    print('names', len(names), 'failed:', {t: next(r for j, r in out.items() if j[0] == t and isinstance(r, str)) for t in bad})
    ok = [t for t in names if t not in bad]
    act = INU[ok].shift(1, fill_value=False)   # membership flips on d's close: held from d+1
    from engine.experiments.income_etfs import total_return   # bars adj_close is split-only: buy-hold benchmarks with dividends
    bh = pd.DataFrame({t: total_return(t, '2020-06-01')[0] for t in ok}).pct_change().reindex(SESS)
    spy = total_return('SPY', '2020-06-01')[0].pct_change().reindex(SESS)
    book = lambda R: (R * act).sum(1) / act.sum(1).replace(0, np.nan)
    IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
    res = []
    for c in combos:
        b = book(pd.DataFrame({t: out[(t, c)] for t in ok})).fillna(0)
        res.append((c, b))
    res.sort(key=lambda x: -sharpe(x[1][IS]))
    print('names in book per day:', act.sum(1).describe().round(1).to_dict())
    print(f"{'rule (put delta, dte, gate, earnings skip days, assigned)':48s} all cagr/sharpe/dd   |  2021-23   |  2024+")
    for c, b in res[:12] + [('...', None)] + res[-3:]:
        if b is None: print(c); continue
        print(f"{str(c):48s} {row(b)} | {row(b[IS])} | {row(b[OOS])}")
    for k, b in (('EW buy-hold same names', book(bh).fillna(0)), ('SPY buy-hold', spy.fillna(0))):
        print(f"{k:48s} {row(b)} | {row(b[IS])} | {row(b[OOS])}")
    oos = sorted(range(len(res)), key=lambda i: -sharpe(res[i][1][OOS]))
    print('IS-best rule OOS rank', oos.index(0) + 1, 'of', len(res), '| IS/OOS Sharpe rank corr',
          round(pd.Series([sharpe(b[IS]) for _, b in res]).rank().corr(pd.Series([sharpe(b[OOS]) for _, b in res]).rank()), 2))
