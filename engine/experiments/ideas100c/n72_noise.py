"""Idea 72 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: noise band on SPY and IWM as a sleeve of the main strategy.
Rules as engine/experiments/noise_band.py (sigma = 14-session mean |close / open - 1| per minute, bands from max/min(open, prev close),
checks every :00 / :30 10:00-15:30, trailing exit through max(UB, VWAP) / min(LB, VWAP), flat at 16:00, 1x notional), on Polygon 1m
bars (engine/.cache/bars1m_m). No shorting: 'long-only' takes only upside breakouts; 'with inverse ETF' takes the downside breakout as a
buy of a 1x inverse ETF (approximated as -1x the index's intraday return; real SH / RWM spreads are wider). Cost per side COSTS.
Sleeve: 30% of equity capped at free capital (n68_75.py sleeve(); no margin); the sleeve return is the intraday return (cash earns
the bill overnight, so it is already an excess return). CONTROL = same capital cut with zero P&L.
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -u -W ignore engine/experiments/ideas100c/n72_noise.py"""
import os
src = open('engine/experiments/ideas100c/n68_75.py').read()
exec(src[:src.index("# ---------------------------------------------------------------- 68")])
from engine.experiments.vwap_fade import bars1


def nb_daily(tk, cost, mode, look=14):
    b = bars1(tk)
    m = b.index.hour * 60 + b.index.minute - 570; d = b.index.date
    C = pd.DataFrame({'d': d, 'm': m, 'c': b.close.values}).pivot(index='d', columns='m', values='c').ffill(axis=1)
    V = pd.DataFrame({'d': d, 'm': m, 'v': b.vwap.values}).pivot(index='d', columns='m', values='v').ffill(axis=1)
    O = b.open.groupby(d).first().reindex(C.index)
    C = C[C.columns[C.columns < 390]]
    full = C.notna().all(axis=1) & (C.shape[1] == 390)
    C, V, O = C[full], V.loc[C[full].index], O[full]
    pc = C[389].shift(1)
    split = (O / pc - 1).abs() > .25
    sig = (C.div(O, axis=0) - 1).abs().rolling(look).mean().shift(1)
    UB = sig.add(1).mul(np.maximum(O, pc), axis=0); LB = (1 - sig).mul(np.minimum(O, pc), axis=0)
    out = {}
    for day in C.index[15:]:
        if split[day] or np.isnan(pc[day]):
            continue
        c, v, ub, lb = C.loc[day].values, V.loc[day].values, UB.loc[day].values, LB.loc[day].values
        pos, px, r = 0, 0., 0.
        for k in range(29, 360, 30):
            if pos == 1 and c[k] < max(ub[k], v[k]) or pos == -1 and c[k] > min(lb[k], v[k]):
                r += pos * (c[k] / px - 1) - cost; pos = 0
            if pos == 0 and (c[k] > ub[k] or (mode == 'inv' and c[k] < lb[k])):
                pos, px = (1 if c[k] > ub[k] else -1), c[k]; r -= cost
        if pos:
            r += pos * (c[389] / px - 1) - cost
        out[pd.Timestamp(day)] = r
    return pd.Series(out)


def st(x):
    eq = (1 + x).cumprod(); srt = x.sort_values(ascending=False)
    return (f"Sharpe {x.mean() / x.std() * 252 ** .5:+.2f} CAGR {eq.iloc[-1] ** (252 / len(x)) - 1:+.1%} | IS {x[:'2023'].mean() / x[:'2023'].std() * 252 ** .5:+.2f}"
            f" OOS {x['2024':].mean() / x['2024':].std() * 252 ** .5:+.2f} | traded {(x != 0).mean():.0%} | sum {x.sum():+.1%}, without top 10 days "
            f"{srt[10:].sum():+.1%}")


one = pd.Series(1., ix)
c0, s0 = sleeve(one, {'x': 0 * bill}, cap=.3)
E0 = run("72 CONTROL: 30% cut from the stack, zero P&L", cols={'nb': (c0, s0)}, wx=[1.])
for mode, ml in (('lo', 'long-only'), ('inv', 'with inverse ETF for the short side')):
    R = {}
    for tk in ('SPY', 'IWM', 'QQQ'):
        for cost in (0., .00003, .0001):
            x = nb_daily(tk, cost, mode)
            print(f"  {tk} {ml}, cost {cost * 1e4:.1f} bp/side: {st(x)}")
            if cost == .00003:
                R[tk] = x.reindex(ix).fillna(0)
    for nm, rr in (('SPY', R['SPY']), ('IWM', R['IWM']), ('SPY+IWM half/half', (R['SPY'] + R['IWM']) / 2), ('QQQ (reference)', R['QQQ'])):
        c_, s_ = sleeve(one, {'x': rr}, cap=.3)
        e = run(f"72 noise band {nm}, {ml}, 0.3 bp/side, 30% sleeve", cols={'nb': (c_, s_)}, wx=[1.])
        judge('same-capital control', e, E0)
