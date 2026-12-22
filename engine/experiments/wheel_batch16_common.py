"""Shared setup for wheel_batch16a/b (2026-12-16 list of 10 + MNQ skew proxy): final QQQ wheel (0.20 put 7d, 0.50 calls
on down+intra, +roll, earnings skip, $208,627) and the standalone weekly put-write (0.20 put 7d, no roll / skip / calls,
assigned shares sold at the next close)."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
t = bt.t['QQQ']
sess = pd.DatetimeIndex(bt.sessions)
S, O, LO = t.close.reindex(sess), t.bars.open.reindex(sess), t.bars.low.reindex(sess)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
blk = ~pd.Series(earnings_block(bt.sessions), sess)
calls0 = rules(bt, 'QQQ')['down+intra']
never, every = pd.Series(False, sess), pd.Series(True, sess)
run = lambda L=1.0, calls=calls0, puts=blk, **kw: wheel(bt, 'QQQ', calls, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
                                                      puts=puts, lev=L, **kw)
alone = lambda puts=None, L=1.0, **kw: wheel(bt, 'QQQ', never, False, 0.20, dte=7, exp_same=True, cap=CAP, puts=puts, exit=every,
                                             lev=L, **kw)
fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
YRS = len(sess) / 252
_grid = {}


def lev_grid(fn=run):
    """CAGR of fn at constant leverage 0.6-1.6 by max DD: matched-DD benchmark."""
    if fn not in _grid:
        g = {L: stats(fn(L=L)[0].reindex(sess).ffill()) for L in np.round(np.arange(0.6, 1.61, 0.1), 2)}
        d, c = np.array([-g[L]['max_dd'] for L in g]), np.array([g[L]['cagr'] for L in g])
        o = np.argsort(d); _grid[fn] = (d[o], c[o])   # np.interp needs ascending x
    return _grid[fn]


def row(name, e, n="", fn=None):
    """CAGR / Sharpe / DD all | IS | OOS | count | matched-DD CAGR of fn at constant leverage and the edge over it."""
    e = e.reindex(sess).ffill()
    tail = ""
    if fn is not None:
        dds, cg = lev_grid(fn)
        L = np.interp(-stats(e)['max_dd'], dds, cg)
        tail = f" | {L * 100:6.2f} | {(stats(e)['cagr'] - L) * 100:+.2f}"
    print(f"  {name:36s} {fs(e)} | {fs(e[IS])} | {fs(e[OOS])} | {n!s:>5}{tail}", flush=True)


def exp_session(x):
    return sess[min(np.searchsorted(sess, pd.Timestamp(x), side="right") - 1, len(sess) - 1)]


def nxt(d):
    i = sess.get_loc(d)
    return sess[i + 1] if i + 1 < len(sess) else None


def sales(log, e=None):
    """Put sales of a wheel log: DataFrame f, K, bid, exp, x (expiry session), n (contracts, from e.attrs)."""
    rows = [dict(f=l[0], K=l[2], bid=l[3], exp=pd.Timestamp(l[4])) for l in log if l[1] == "sold P"]
    df = pd.DataFrame(rows)
    df["x"] = [exp_session(x) for x in df.exp]
    df["n"] = [e.attrs["n"].get(f, 0) for f in df.f] if e is not None else 1
    return df[df.x > df.f]


def tstat(x):
    x = pd.Series(x).dropna()
    return x.mean() / x.std() * len(x) ** .5 if len(x) > 2 else np.nan


def ols(y, X):
    """OLS with White (HC1) t-stats; X DataFrame without constant."""
    X = np.column_stack([np.ones(len(X)), X.to_numpy(float)]); y = np.asarray(y, float)
    b = np.linalg.lstsq(X, y, rcond=None)[0]; u = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); V = XtXi @ (X.T * u ** 2) @ X @ XtXi * len(y) / (len(y) - X.shape[1])
    return b, b / np.sqrt(np.diag(V))


okspread = lambda g: g[(g.ask - g.bid) <= bt.cfg.costs.max_spread_pct * (g.ask + g.bid) / 2 + 0.05]


def miss_table(surf):
    g = surf[(surf.dte >= 4) & (surf.dte <= 10) & ((surf.ask - surf.bid) <= bt.cfg.costs.max_spread_pct * (surf.ask + surf.bid) / 2 + 0.05)]
    out = []
    for _, h in g.groupby("expiration"):
        h = h.sort_values("strike")
        if len(h) < 3:
            continue
        mid = ((h.bid + h.ask) / 2).to_numpy()
        h = h.assign(dig=np.gradient(mid, h.strike.to_numpy()))
        out.append(h.assign(miss=mid / h.dig))
    g = pd.concat(out) if out else g.iloc[:0].assign(dig=0.0, miss=0.0)
    g = g[(g.dig >= 0.17) & (g.dig <= 0.25)]
    return g.assign(mk=g.miss / g.strike)


def budget(b):
    def ch(f, right, surf, sh, cash):
        if right != "C" or surf is None:
            return None
        g = okspread(surf[surf.dte == surf.dte.unique()[np.argmin(np.abs(surf.dte.unique() - 7))]])
        if not len(g):
            return None
        s0, best = g.spot.iloc[0], None
        for n in range(1, sh // 100 + 1):
            ok = g[np.maximum(1.1 * s0 - g.strike, 0) * 100 * n <= b * sh * s0]
            if len(ok) and (best is None or ok.bid.max() * n > best[0].bid * best[1]):
                best = (ok.loc[ok.bid.idxmax()], n)
        return best or (g.iloc[0], 0)
    return ch


def frac(x):
    def ch(f, right, surf, sh, cash):
        if right != "C":
            return None
        r = pick(surf, 0.5, 7, (0.4, 0.6), bt.cfg.costs)
        return None if r is None else (r, int(round(x * (sh // 100))))
    return ch
