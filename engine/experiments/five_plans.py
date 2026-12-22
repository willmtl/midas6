"""Five trade plans from the user (2026-12-19): poor man's covered put, call backspread, big lizard, put Christmas tree
1-3-2, synthetic long + short call. SPY and QQQ, 2020-03 to 2026-12, legs from the EOD chain (max DTE in the cache
is 44-60, so no LEAPS: the PMCP long leg is the ~55-day 0.80 put, a diagonal proxy that is rolled with each short put).
One trade at a time per ticker and plan. Fill 'mid': entries and profit targets at mid, stops and time exits at bid/ask
(market order); fill 'ba': everything at bid/ask. Legs without a quote carry their last quote (intrinsic at expiry). P&L per trade in % of
spot and of capital (max loss at expiry for the defined-risk ones, the net debit for the PMCP, 20% of spot for the big
lizard's naked call, spot for the synthetic). 'high IV' = VIX 1y rank >= 0.5 on the signal day.
Arg `roll`: tested short leg (|delta| >= .5) rolled out ~40 DTE, same strike or .25 delta, once per leg; `roll@exp` rolls a short leg still ITM on its last session instead. Arg `hold`: every plan managed vs held to its first expiry (intrinsic), mid and bid/ask entries. Arg `more`: the second batch (batman, seagull, double fly, reverse jade lizard, call ladder); naked-short ones use
20% of spot as capital.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/five_plans.py [more|hold|gates|roll|rich]"""
import os
import dataclasses, sys, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import quote

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02', end='2026-12-18')   # pinned: the chain cache ends there
vrank = data.fred('VIXCLS').rolling(252).rank(pct=True)
P, C = 'P', 'C'
intr = lambda r, k, x: max(k - x, 0) if r == P else max(x - k, 0)
mid = lambda o: (o.bid + o.ask) / 2


def leg(t, d, r, sel, dte):
    s = t.surface(d, r, bt.rate[d])
    if sel[0] == 'd':
        return pick(s, sel[1], dte, (sel[1] - .08, sel[1] + .08), bt.cfg.costs)
    return pick(s, None, dte, None, bt.cfg.costs, mode='pct', pct=sel[1])   # pct > 0 = OTM, < 0 = ITM


def worst(legs, x0, cost):                   # max loss at the common expiry (same-expiry structures only)
    return cost - min(sum(l['q'] * intr(l['right'], l['strike'], x) for l in legs) for x in np.linspace(0, 3 * x0, 3001))


PLANS = {
    'PMCP proxy (+.80 put ~55d, -.25 put ~30d)': dict(
        legs=[(P, ('d', .80), 1, 55), (P, ('d', .25), -1, 30)], cap=lambda L, x, c: c,
        exit=lambda s: 'tp' if s['v'][1] <= .5 * s['L'][1]['e'] else 'stop' if abs(s['dl'][1]) >= .5 else 'time' if s['dte'] <= 7 else None),
    'call backspread (-1 ATM, +2 4% OTM)': dict(
        legs=[(C, ('p', 0), -1, 40), (C, ('p', .04), 2, 40)], cap=lambda L, x, c: worst(L, x, c),
        exit=lambda s: 'tp' if s['pnl'] >= .5 * s['cap'] else 'stop' if s['pnl'] <= -.5 * s['cap'] else 'time' if s['held'] >= 15 else None),
    'big lizard (-2% call, -2%/-4% put spread, credit > width)': dict(
        legs=[(C, ('p', .02), -1, 40), (P, ('p', .02), -1, 40), (P, ('p', .04), 1, 40)], cap=lambda L, x, c: .2 * x,
        ok=lambda L, c: -c > L[1]['strike'] - L[2]['strike'],
        exit=lambda s: 'tp' if s['pnl'] >= -.5 * s['cost'] else 'stop' if s['x'] >= 1.02 * s['L'][0]['strike'] else 'time' if s['dte'] <= 21 else None),
    'put Christmas tree (+1 2% ITM, -3 ATM, +2 2% OTM)': dict(
        legs=[(P, ('p', -.02), 1, 40), (P, ('p', 0), -3, 40), (P, ('p', .02), 2, 40)], cap=lambda L, x, c: max(worst(L, x, c), .01 * x),   # floor: a near-zero max loss makes % of capital explode
        exit=lambda s: 'tp' if s['pnl'] >= .5 * s['best'] else 'stop' if s['x'] < s['L'][2]['strike'] else 'time' if s['dte'] <= 7 else None),
    'synthetic long ATM + short 4% OTM call': dict(
        legs=[(C, ('p', 0), 1, 40), (P, ('p', 0), -1, 40), (C, ('p', .04), -1, 40)], cap=lambda L, x, c: x,
        ok=lambda L, c: L[0]['strike'] == L[1]['strike'], exit=lambda s: 'time' if s['dte'] <= 21 else None),
}
tp_best = lambda s: s['pnl'] >= .5 * s['best']
MORE = {
    'batman (+1 P -4%, -2 P -2%, -2 C +2%, +1 C +4%)': dict(
        legs=[(P, ('p', .04), 1, 40), (P, ('p', .02), -2, 40), (C, ('p', .02), -2, 40), (C, ('p', .04), 1, 40)], cap=lambda L, x, c: .2 * x,
        exit=lambda s: 'tp' if tp_best(s) else 'stop' if not s['L'][0]['strike'] <= s['x'] <= s['L'][3]['strike'] else 'time' if s['dte'] <= 7 else None),
    'bullish seagull (+C ATM, -C +4%, -P -4%)': dict(
        legs=[(C, ('p', 0), 1, 40), (C, ('p', .04), -1, 40), (P, ('p', .04), -1, 40)], cap=lambda L, x, c: .2 * x,
        exit=lambda s: 'tp' if tp_best(s) else 'stop' if s['x'] < s['L'][2]['strike'] else 'time' if s['dte'] <= 7 else None),
    'double call fly (centers -2% and +2%, wings -4/ATM/+4%)': dict(
        legs=[(C, ('p', -.04), 1, 40), (C, ('p', -.02), -2, 40), (C, ('p', 0), 2, 40), (C, ('p', .02), -2, 40), (C, ('p', .04), 1, 40)],
        cap=lambda L, x, c: worst(L, x, c), exit=lambda s: 'tp' if tp_best(s) else 'time' if s['dte'] <= 7 else None),
    'reverse jade lizard (-P -2%, -C +2% / +C +4%, credit > width)': dict(
        legs=[(P, ('p', .02), -1, 40), (C, ('p', .02), -1, 40), (C, ('p', .04), 1, 40)], cap=lambda L, x, c: .2 * x,
        ok=lambda L, c: -c > L[2]['strike'] - L[1]['strike'],
        exit=lambda s: 'tp' if s['pnl'] >= -.5 * s['cost'] else 'stop' if s['x'] <= .98 * s['L'][0]['strike'] else 'time' if s['dte'] <= 21 else None),
    'call ladder (+C ATM, -C +2%, -C +4%)': dict(
        legs=[(C, ('p', 0), 1, 40), (C, ('p', .02), -1, 40), (C, ('p', .04), -1, 40)], cap=lambda L, x, c: .2 * x,
        exit=lambda s: 'tp' if tp_best(s) else 'stop' if s['x'] >= s['L'][2]['strike'] else 'time' if s['dte'] <= 7 else None),
}
if 'more' in sys.argv:
    PLANS = MORE


def roll_leg(t, d, l, how):                  # replacement short leg ~40 DTE past the old expiry: same strike or ~.25 delta
    if how == 'd25':
        o = leg(t, d, l['right'], ('d', .25), 40)
        return o if o is not None and o.expiration > l['expiration'] else None
    s = t.surface(d, l['right'], bt.rate[d])
    s = s[(s.expiration > l['expiration']) & (s.bid > 0)]
    if s.empty:
        return None
    s = s[s.expiration == s.expiration.iloc[(s.dte - 40).abs().argmin()]]
    return s.iloc[(s.strike - l['strike']).abs().argmin()]


def run(tk, p, fill, gate=None, roll=None):
    t, rows, tried = bt.t[tk], [], 0
    S = t.close; sess = [d for d in bt.sessions if d in S.index and d in t.chain]
    i = 0
    while i + 2 < len(sess):
        if gate is not None and not gate.get(sess[i], False):    # entry only on gate days (signal-day close)
            i += 1; continue
        f, x0 = sess[i + 1], S[sess[i + 1]]
        L = []
        for r, sel, q, dte in p['legs']:
            o = leg(t, f, r, sel, dte)
            if o is None:
                break
            L.append(dict(right=r, strike=o.strike, expiration=o.expiration, q=q, e=mid(o), ba=o.ask if q > 0 else o.bid,
                          last=(mid(o), o.bid if q > 0 else o.ask, o.delta)))
        if len(L) < len(p['legs']):
            i += 1; continue
        tried += 1
        cost = sum(l['q'] * (l['e'] if fill == 'mid' else l['ba']) for l in L)     # > 0 = debit
        if not p.get('ok', lambda L, c: True)(L, cost):
            i += 1; continue
        cap = p['cap'](L, x0, cost)
        best = cost - max(sum(l['q'] * intr(l['right'], l['strike'], x) for l in L) for x in np.linspace(0, 3 * x0, 3001))
        exp = min(l['expiration'] for l in L)
        cost0 = cost
        path = {}                               # daily mark P&L in % of entry spot (realized on the exit day)
        for j in range(i + 2, len(sess)):
            d, x = sess[j], S[sess[j]]
            for l in L:                         # legs past their expiry stay settled at intrinsic on that day
                if roll and 'set' not in l and d >= l['expiration']:
                    l['set'] = intr(l['right'], l['strike'], x)
            m = [quote(t, bt, d, l) if d < l['expiration'] else None for l in L]
            for o, l in zip(m, L):              # unquoted before expiry: carry the leg's last quote (intrinsic only at/after expiry)
                if o is not None:
                    l['last'] = (mid(o), o.bid if l['q'] > 0 else o.ask, o.delta)
            lq = [l['last'] if o is None and d < l['expiration'] else None for o, l in zip(m, L)]
            v = [l['set'] if 'set' in l else mid(o) if o is not None else c[0] if c else intr(l['right'], l['strike'], x) for o, l, c in zip(m, L, lq)]
            vb = [l['set'] if 'set' in l else (o.bid if l['q'] > 0 else o.ask) if o is not None else c[1] if c else intr(l['right'], l['strike'], x) for o, l, c in zip(m, L, lq)]
            dl = [o.delta if o is not None else c[2] if c else float(intr(l['right'], l['strike'], x) > 0) for o, l, c in zip(m, L, lq)]
            pm, pb = sum(l['q'] * a for l, a in zip(L, v)) - cost, sum(l['q'] * a for l, a in zip(L, vb)) - cost
            if roll:                            # tested short leg (|delta| >= .5; 'x' = ITM on its last session): buy back at the ask, sell the new one; once per leg
                for k, (l, o) in enumerate(zip(L, m)):
                    if l['q'] < 0 and o is not None and not l.get('rolled') and (
                            abs(o.delta) >= .5 if roll[0] != 'x' else sess[min(j + 1, len(sess) - 1)] >= l['expiration'] and intr(l['right'], l['strike'], x) > 0):
                        n = roll_leg(t, d, l, roll.lstrip('x'))
                        if n is None:
                            continue
                        cost += -l['q'] * o.ask + l['q'] * (mid(n) if fill == 'mid' else n.bid)
                        L[k] = dict(right=l['right'], strike=n.strike, expiration=n.expiration, q=l['q'], e=mid(n), rolled=True, last=(mid(n), n.ask, n.delta))
                        v[k], vb[k], dl[k] = mid(n), n.ask, n.delta
                pm, pb = sum(l['q'] * a for l, a in zip(L, v)) - cost, sum(l['q'] * a for l, a in zip(L, vb)) - cost
                exp = max(l['expiration'] for l in L)
            path[d] = pm / x0 * 100
            why = 'expiry' if d >= exp else p['exit'](dict(pnl=pm, x=x, L=L, v=v, dl=dl, held=j - i - 1, dte=(exp - d).days,
                                                           cost=cost0, cap=cap, best=-best))
            if why:
                pnl = pm if why == 'tp' and fill == 'mid' else pb
                path[d] = pnl / x0 * 100
                rows.append(dict(date=sess[i], path=path, why=why, days=j - i - 1, pnl=pnl / x0 * 100, pcap=pnl / cap * 100,
                                 shares=(x / x0 - 1) * 100, hiv=vrank.asof(sess[i]) >= .5))
                break
        else:
            break
        i = j
    return pd.DataFrame(rows), tried


def summ(g):
    p, yrs = g.pcap, (g.date.max() - g.date.min()).days / 365.25
    return dict(trades=len(g), pnl_spot=g.pnl.mean(), pnl_cap=p.mean(), t=p.mean() / p.std() * len(p) ** .5 if len(p) > 1 else np.nan,
                win=(p > 0).mean() * 100, cap_yr=p.sum() / max(yrs, 1), h2020_23=p[g.date < '2024'].mean(), h2024_26=p[g.date >= '2024'].mean(),
                worst=p.min(), shares=g.shares.mean(), days=g.days.mean())


SP = {'short put -2% (baseline, reverse jade exits)': dict(    # the reverse jade minus its call spread
    legs=[(P, ('p', .02), -1, 40)], cap=lambda L, x, c: .2 * x,
    exit=lambda s: 'tp' if s['pnl'] >= -.5 * s['cost'] else 'stop' if s['x'] <= .98 * s['L'][0]['strike'] else 'time' if s['dte'] <= 21 else None)}
if 'hold' in sys.argv:                   # same entries, exits disabled: settled at intrinsic on the first expiry
    rows = []
    for name, p in {**PLANS, **MORE}.items():
        for tk in ('SPY', 'QQQ'):
            for fill in ('mid', 'ba'):
                for ex, q in (('managed', p), ('expiry', {**p, 'exit': lambda s: None})):
                    r, _ = run(tk, q, fill)
                    if len(r) > 1:
                        rows.append(dict(plan=name[:28], tk=tk, fill=fill, exits=ex, **summ(r)))
    o = pd.DataFrame(rows); o.round(3).to_csv('engine/reports/five_plans_hold.csv', index=False)
    w = o.pivot_table(index=['plan', 'tk', 'fill'], columns='exits', values=['pnl_spot', 't', 'win', 'days'])
    w.columns = [f'{a}_{b}' for a, b in w.columns]
    pd.set_option('display.width', 300); print(w.round(2).to_string())
    sys.exit()
if 'roll' in sys.argv:                   # tested short leg rolled out ~40 DTE (same strike / .25 delta) vs no roll; tp kept, stops off when rolling
    rows = []
    for name in [n for n in {**PLANS, **MORE} if n.split()[0] in ('big', 'bullish', 'reverse', 'call') and 'backspread' not in n] + list(SP):
        p = {**PLANS, **MORE, **SP}[name]
        tp = lambda s, e=p['exit']: 'tp' if e(s) == 'tp' else None
        V = {'managed': (p, None), 'expiry': ({**p, 'exit': lambda s: None}, None),
             'roll K + tp': ({**p, 'exit': tp}, 'K'), 'roll K hold': ({**p, 'exit': lambda s: None}, 'K'),
             'roll .25d + tp': ({**p, 'exit': tp}, 'd25'), 'roll .25d hold': ({**p, 'exit': lambda s: None}, 'd25'),
             'roll@exp K + tp': ({**p, 'exit': tp}, 'xK'), 'roll@exp K hold': ({**p, 'exit': lambda s: None}, 'xK'),
             'roll@exp .25d hold': ({**p, 'exit': lambda s: None}, 'xd25')}
        for tk in ('SPY', 'QQQ'):
            for fill in ('mid', 'ba'):
                for ex, (q, how) in V.items():
                    r, _ = run(tk, q, fill, roll=how)
                    if len(r) > 1:
                        rows.append(dict(plan=name[:22], tk=tk, fill=fill, exits=ex, **summ(r)))
    o = pd.DataFrame(rows); o.round(3).to_csv('engine/reports/five_plans_roll.csv', index=False)
    pd.set_option('display.width', 300)
    print(o[['plan', 'tk', 'fill', 'exits', 'trades', 'pnl_spot', 't', 'win', 'h2020_23', 'h2024_26', 'worst', 'days']].round(2).to_string(index=False))
    sys.exit()
if 'rich' in sys.argv:                   # short put entered only when puts look rich / cheap (put_richness.py conditions), hold / tp / roll@exp
    from engine import indicators as ind
    p, rows = SP['short put -2% (baseline, reverse jade exits)'], []
    tp = lambda s: 'tp' if p['exit'](s) == 'tp' else None
    V = {'managed': (p, None), 'expiry': ({**p, 'exit': lambda s: None}, None), 'roll@exp .25d hold': ({**p, 'exit': lambda s: None}, 'xd25'),
         'roll@exp .25d + tp': ({**p, 'exit': tp}, 'xd25')}
    for tk, ivs in (('SPY', 'VIXCLS'), ('QQQ', 'VXNCLS')):
        S = bt.t[tk].close; iv = data.fred(ivs).reindex(S.index, method='ffill'); r = np.log(S).diff()
        ts = (data.fred('VIXCLS') / data.fred('VXVCLS')).reindex(S.index, method='ffill'); v5 = iv / iv.shift(5) - 1
        spr = iv - r.rolling(21).std() * 252 ** .5 * 100; r14 = ind.rsi(S, 14)
        G = {'none': S > 0, 'VIX/VIX3M < .85': ts < .85, 'VIX/VIX3M < .95': ts < .95, 'not backwardated (< 1.05)': ts < 1.05,
             'IV - past RV > 6': spr > 6, 'no IV spike (5d < +20%)': v5 < .2, 'RSI14 40-70': (r14 > 40) & (r14 < 70),
             'calm: VIX/VIX3M < .95 & RSI14 > 40': (ts < .95) & (r14 > 40)}
        for g, m in G.items():
            for fill in ('mid', 'ba'):
                for ex, (q, how) in V.items():
                    res, _ = run(tk, q, fill, m, roll=how)
                    if len(res) > 1:
                        rows.append(dict(gate=g, tk=tk, fill=fill, exits=ex, **summ(res)))
    o = pd.DataFrame(rows); o.round(3).to_csv('engine/reports/five_plans_rich.csv', index=False)
    o['c'] = o.pnl_spot.round(2).astype(str) + ' t' + o.t.round(1).astype(str) + ' n' + o.trades.astype(str) + ' w' + o.worst.round(0).astype(int).astype(str)
    w = o[o.fill == 'mid'].pivot_table(index=['gate', 'exits'], columns='tk', values='c', aggfunc='first', sort=False)
    pd.set_option('display.width', 250); print(w.to_string())
    print(o[o.fill == 'ba'].pivot_table(index=['gate', 'exits'], columns='tk', values='t', sort=False).round(1).to_string())
    sys.exit()
if 'gates' in sys.argv:                  # each plan entered only on gate days; 10 plans x 9 gates x 2 tickers = 180 tests
    from engine import indicators as ind
    rows = []
    for tk in ('SPY', 'QQQ'):
        S = bt.t[tk].close; v = vrank.reindex(S.index, method='ffill'); r14 = ind.rsi(S, 14)
        G = {'none': S > 0, 'VIX rank >= .5': v >= .5, 'VIX rank < .5': v < .5, 'above SMA200': S > S.rolling(200).mean(),
             'below SMA200': S < S.rolling(200).mean(), 'above SMA50': S > S.rolling(50).mean(), 'below SMA50': S < S.rolling(50).mean(),
             'RSI14 < 40': r14 < 40, 'RSI14 > 60': r14 > 60}
        for name, p in {**PLANS, **MORE}.items():
            for g, m in G.items():
                for fill in ('mid', 'ba'):
                    r, _ = run(tk, p, fill, m)
                    if len(r) > 1:
                        rows.append(dict(plan=name[:28], gate=g, tk=tk, fill=fill, **summ(r)))
    o = pd.DataFrame(rows); o.round(3).to_csv('engine/reports/five_plans_gates.csv', index=False)
    w = o.pivot_table(index=['plan', 'gate'], columns=['tk', 'fill'], values=['pnl_spot', 't', 'trades'])
    w.columns = [f'{a}_{b}_{c}' for a, b, c in w.columns]
    pd.set_option('display.width', 300)
    print(w[[c for c in w.columns if c.endswith('_mid') or c.startswith('t_')]].round(2).sort_values('t_QQQ_mid').to_string())
    sys.exit()
out = []
for name, p in PLANS.items():
    for tk in ('SPY', 'QQQ'):
        for fill in ('mid', 'ba'):
            r, tried = run(tk, p, fill)
            if r.empty:
                out.append(dict(plan=name, tk=tk, fill=fill, cut='all', trades=0, eligible=f'0/{tried}')); continue
            for cut, g in (('all', r), ('high IV', r[r.hiv]), ('low IV', r[~r.hiv])):
                if len(g):
                    out.append(dict(plan=name, tk=tk, fill=fill, cut=cut, **summ(g), tried=tried, exits=r.why.value_counts().to_dict() if cut == 'all' else ''))
o = pd.DataFrame(out)
_dst = f"engine/reports/five_plans{'_more' if 'more' in sys.argv else ''}.csv"
_tmp = str(_dst) + ".tmp"
o.round(3).to_csv(_tmp, index=False)
os.replace(_tmp, _dst)
pd.set_option('display.width', 300); pd.set_option('display.max_colwidth', 60)
print(o.round(2).to_string(index=False))
