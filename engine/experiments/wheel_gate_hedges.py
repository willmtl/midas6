"""Regime gates on the two crash-put hedges next to the final QQQ wheel (no wheel rule changes).
(a) monthly ~30d put x0.5 notional (wheel_ten.overlay): 3% / 2% OTM, held or half sold at 3x; bought only in months
    whose gate is on at the prior close. Per-month P&L comes from two runs (even / odd months; positions never span two
    buy months), so any month set is a sum: placebo = random month sets of the same size (1000 draws).
(b) reused 35-45d protective put at 0.95 x the short strike (xnd_xsp.py part 3), bought only when the gate is on;
    placebo = the gate series circularly shifted by a random offset (keeps its frequency and persistence, 300 draws).
Gates (prior close): QQQ < 200d SMA, QQQ < 50d SMA, DD from 252d high > 5% / > 10%, RSI14 < 40.
Walk-forward: each year use the gate (or none) with the best Sharpe on all earlier years.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_gate_hedges.py"""
import contextlib
import io
import numpy as np
import pandas as pd
from engine import data, indicators as ind
from engine.experiments import wheel_ten as W
from engine.experiments.wheel import stats

with contextlib.redirect_stdout(io.StringIO()):
    from engine.experiments import xnd_xsp as X

sess, e0, IS, OOS = W.sess, W.e0, W.IS, W.OOS
rng = np.random.default_rng(0)
q = data.bars('QQQ', start='2016-01-01').adj_close; q.index = pd.DatetimeIndex(q.index)
lag = lambda s: s.shift(1).reindex(sess, method='ffill').fillna(False).astype(bool)
GATES = {'none': pd.Series(True, sess),
         'QQQ < 200d SMA': lag(q < q.rolling(200).mean()),
         'QQQ < 50d SMA': lag(q < q.rolling(50).mean()),
         'DD 252d > 5%': lag(q / q.rolling(252, min_periods=1).max() - 1 < -0.05),
         'DD 252d > 10%': lag(q / q.rolling(252, min_periods=1).max() - 1 < -0.10),
         'RSI14 < 40': lag(ind.rsi(q, 14) < 40)}
YRS = sorted(set(sess.year))


def line(name, e, extra=''):
    s = W.stats(e)
    yr = ' '.join(f"{(W.yret(e, y) - W.yret(e0, y)) * 100:+5.1f}" if y in set(e.index[1:].year) else "  n/a" for y in YRS)   # base-only years: n/a, columns stay aligned with YRS
    print(f"  {name:34s} {W.f(s)} | {W.f(W.stats(e[IS]))} | {W.f(W.stats(e[OOS]))} | edge {W.edge(s):+6.2f} | {yr} {extra}")


def head(title):
    print(f"\n## {title}\n  [all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd | edge vs wheel at same DD | "
          f"yearly return diff vs wheel {' '.join(map(str, YRS))}")
    line('final wheel', e0)


def wf(curves):
    """Walk-forward over gate names: each year take the best prior-years Sharpe; returns the overlay P&L cumsum."""
    out, picks = pd.Series(0.0, sess), {}
    for y in YRS[1:]:
        best = max(curves, key=lambda g: W.stats((e0 + curves[g])[:f'{y - 1}-12-31'])['sharpe']); picks[y] = best
        yr = sess.year == y
        out[yr] = curves[best].diff().fillna(0).values[yr]
    return out.cumsum(), picks


# (a) monthly crash put
firsts = sorted(W.first)
fm = pd.Series(firsts, firsts)
head('(a) monthly 30d crash put x0.5, bought only in gated months')
for otm, k in ((0.03, None), (0.03, 3), (0.02, None), (0.02, 3)):
    tag = f"{otm:.0%} OTM {'half at 3x' if k else 'held'}"
    par = [W.overlay(otm=otm, k=k, frac=0.5 if k else 0, gate=pd.Series([d.month % 2 == p for d in sess], sess))[0] for p in (0, 1)]
    month = {}                                                  # buy month -> daily P&L series of that position
    for p, c in zip((0, 1), par):
        dp = c.diff().fillna(c)
        own = pd.Series([d for d in firsts if d.month % 2 == p], [d for d in firsts if d.month % 2 == p])
        key = own.reindex(sess, method='ffill')
        for d0, g in dp.groupby(key):
            month[d0] = g.reindex(sess, fill_value=0.0)
    M = pd.DataFrame(month).fillna(0.0)                         # columns = buy months
    full = M.sum(axis=1).cumsum()
    chk = W.overlay(otm=otm, k=k, frac=0.5 if k else 0)[0] if otm == 0.03 and not k else full
    assert abs(full - chk).max() < 1, f"month decomposition off by {abs(full - chk).max():.0f}"
    curves = {}
    for gname, g in GATES.items():
        ms = [d for d in M.columns if g[d]]
        h = M[ms].sum(axis=1).cumsum(); curves[gname] = h
        extra = ''
        if gname != 'none':
            s0, sp = W.stats(e0 + h)['sharpe'], []
            for _ in range(1000):
                sp.append(W.stats(e0 + M[list(rng.choice(M.columns, len(ms), replace=False))].sum(axis=1).cumsum())['sharpe'])
            extra = f"placebo p {np.mean(np.array(sp) >= s0):.2f} (median {np.median(sp):.2f})"
        line(f"{tag}, {gname} ({len(ms)} mo)", e0 + h, extra)
    h, picks = wf(curves)
    line(f"{tag}, walk-forward gate 2021+", (e0 + h)['2020-12-31':], ' '.join(f"{y}:{g}" for y, g in picks.items()))
    line(f"{tag}, every month 2021+", (e0 + curves['none'])['2020-12-31':])

# (b) reused 35-45d protective put
def reused(gate):
    flow, h = [], None
    for e in X.ent.itertuples():
        if h is not None and h['exp'] < e.exp:
            flow.append((e.f, h['n'] * 100 * X.bid(e.f, h) - X.FEE * h['n'])); h = None
        if h is None and gate[e.f]:
            r = X.far(e.f, 0.95 * e.k)
            if r is not None:
                h = dict(k=r.strike, exp=r.expiration, n=e.n); flow.append((e.f, -e.n * 100 * r.ask - X.FEE * e.n))
        if h is not None and e.qloss > 0:
            flow.append((e.exp_s, h['n'] * 100 * X.bid(e.exp_s, h) - X.FEE * h['n'])); h = None
    fl = pd.DataFrame(flow, columns=['d', 'v'])
    return fl.groupby('d').v.sum().reindex(sess, fill_value=0).cumsum(), int((fl.v < 0).sum())


head('(b) reused 35-45d protective put 0.95 x short strike, bought only when gated')
curves = {}
for gname, g in GATES.items():
    h, n = reused(g); curves[gname] = h
    extra = ''
    if gname != 'none':
        s0, sp = W.stats(e0 + h)['sharpe'], []
        for _ in range(300):
            sp.append(W.stats(e0 + reused(pd.Series(np.roll(g.values, rng.integers(20, len(g) - 20)), sess))[0])['sharpe'])
        extra = f"placebo p {np.mean(np.array(sp) >= s0):.2f} (median {np.median(sp):.2f})"
    line(f"reused put, {gname} ({n} buys)", e0 + h, extra)
h, picks = wf(curves)
line('reused put, walk-forward gate 2021+', (e0 + h)['2020-12-31':], ' '.join(f"{y}:{g}" for y, g in picks.items()))
line('reused put, always 2021+', (e0 + curves['none'])['2020-12-31':])
