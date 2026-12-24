"""Call-side wheel add-ons with trend/RSI entry gates, on the final wheel (frame, overlay and equal-DD leverage frontier
from wheel_held_spread). (a) call spread long ~2% under spot / short the active covered-call strike, same expiry (batch 15
idea 16); (b) 14d 0.30/0.15 bull put spread while a covered call is open; (c) 7d bear call spread on cash days (jade
lizard). Gate for (a),(b): QQQ > SMA50 and > SMA200 and 50 <= RSI14 <= 70; for (c): RSI14 > 70 or QQQ > 3% above SMA20.
Placebo: same number of random entry days from the ungated mask, 300 draws, p = share of draws with edge >= the gate's.
IS <= 2023, OOS 2024+."""
import os
import numpy as np
from engine import indicators as ind
from engine.backtest import pick
from engine.experiments.wheel_held_spread import bt, sess, t, S, held, opt, log, overlay, lev, stats, IS, OOS, pd
from engine.experiments.wheel_jade_lizard import calls

c = t.ind.adj.reindex(sess).ffill()
sma = lambda n: c.rolling(n).mean()
rsi = ind.rsi(c)
bull = (c > sma(50)) & (c > sma(200)) & rsi.between(50, 70)
hot = {'RSI>70': rsi > 70, '>3% over SMA20': c > 1.03 * sma(20)}
hot['either'] = hot['RSI>70'] | hot['>3% over SMA20']
ERAS = {'2020-21': slice(None, '2021-12-31'), '2022': slice('2021-12-31', '2022'), '2023-24': slice('2022-12-30', '2024'),
        '2025-26': slice('2024-12-31', None)}   # each era from the prior year-end close (stats CAGR base)

grid = {L: stats(lev(L)[0].reindex(sess).ffill()) for L in np.round(np.arange(1.0, 2.01, 0.1), 2)}
dds, cg = np.array([-grid[L]['max_dd'] for L in grid]), np.array([grid[L]['cagr'] for L in grid])
o = np.argsort(dds); dds, cg = dds[o], cg[o]   # np.interp needs ascending x
base = overlay([], 1)
fs = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
edge = lambda g: (lambda s: s['cagr'] - np.interp(-s['max_dd'], dds, cg))(stats(g))


def chain(trades, days):
    """Back-to-back: take a day's trade only after the previous one expired."""
    out, busy = [], None
    for d in days:
        tr = trades.get(d)
        if tr is None or (busy is not None and d <= busy):
            continue
        out.append(tr); busy = tr[1]
    return out


def cbelow():
    """(a) per 'sold C' day: buy the strike nearest 0.98 x spot, sell the covered-call strike, same expiry."""
    out = {}
    for l in log:
        if l[1] != 'sold C':
            continue
        d, K, xd = pd.Timestamp(l[0]), l[2], pd.Timestamp(l[4])
        g = t.surface(d, 'C', bt.rate.get(d, 0))
        if g is None or xd > sess[-1]:
            continue
        g = g[pd.to_datetime(g.expiration) == xd].set_index('strike')
        if K not in g.index:
            continue
        lo = g.iloc[np.abs(g.index - S[d] * 0.98).argmin()]
        deb = lo.ask - g.loc[K].bid
        if lo.name >= K or not deb > 0:
            continue
        xs = sess[sess.searchsorted(xd)]; sx = S[xs]
        out[d] = (d, xs, max(sx - lo.name, 0) - max(sx - K, 0) - deb)
    return out


def one_day(f, mask):
    """Per mask day, the trade it would open (memo for gate and placebo draws)."""
    out = {}
    for d in sess[mask.values]:
        tr = f(pd.Series(sess == d, sess))
        if tr:
            out[d] = tr[0]
    return out


def bps(m):
    from engine.experiments.wheel_held_spread import spreads
    return spreads(m, 0.30, 0.15, 14)


rng = np.random.default_rng(0)
lines = ['[all | IS | OOS] cagr / sharpe / max dd | n | edge | era CAGR minus wheel 2020-21/2022/2023-24/2025-26 | '
         'placebo mean edge, p',
         f"  final wheel  {fs(base)} | {fs(base[IS])} | {fs(base[OOS])}"]


def report(name, trades, days, gated_days, k=1):
    sp = chain(trades, gated_days); g = overlay(sp, k); eg = edge(g)
    era = ' '.join(f"{(stats(g[s])['cagr'] - stats(base[s])['cagr']) * 100:+5.1f}" for s in ERAS.values())
    n = len([d for d in gated_days if d in trades])
    pool = [d for d in days if d in trades]
    pl = [edge(overlay(chain(trades, sorted(rng.choice(pool, n, replace=False))), k)) for _ in range(300)] \
        if 0 < n < len(pool) else [eg]
    lines.append(f"  {name:34s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | {len(sp):3d} | {eg * 100:+5.2f} | {era} | "
                 f"{np.mean(pl) * 100:+5.2f}, p {np.mean(np.array(pl) >= eg):.2f}")
    print(lines[-1], flush=True)


A = cbelow(); ad = sorted(A)
report('(a) call spread under CC, all', A, ad, ad)
report('(a) call spread under CC, bull gate', A, ad, [d for d in ad if bull[d]])

cc = held & opt
B = one_day(bps, cc); bd = sorted(B)
report('(b) CC bull put 0.30/0.15 14d, all', B, bd, bd)
report('(b) CC bull put, bull gate', B, bd, [d for d in bd if bull[d]])

for sd, ld in ((0.10, 0.05), (0.15, 0.05), (0.20, 0.10), (0.30, 0.15)):
    C = one_day(lambda m: calls(m, sd, ld), ~held); cd = sorted(C)
    report(f'(c) cash bear call {sd:.2f}/{ld:.2f}, all', C, cd, cd)
    for gname, gm in hot.items():
        report(f'(c) {sd:.2f}/{ld:.2f} {gname}', C, cd, [d for d in cd if gm[d]])

_tmp = str('engine/reports/wheel_gate_calls.txt') + ".tmp"
open(_tmp, 'w').write('\n'.join(lines) + '\n')
os.replace(_tmp, 'engine/reports/wheel_gate_calls.txt')
