"""Theta Profits "0DTE break-even iron condor" (youtube Fj41ojAdwJ8, ~MEIC): SPXW, an iron condor about every hour,
shorts ~0.12 delta (he says 10-15), 30-point wings, separate stop on each SHORT set so that side loses the whole condor
credit (short fill + total credit), long sold when its short stops, shorts bought back at 0.05, rest held to the close.
Fills: sell at bid / buy at ask on ThetaData 5-minute NBBO; commission $0.65 a leg. Stops are checked on 5-minute marks:
"mark" fills at the mark's ask (5-minute gap = slippage), "trigger" fills at the stop price (no gap, optimistic).
Settlement as in zerodte_spx.py (SPX close ~ 15:55 parity spot x SPY close / SPY 15:55 open).
Book: his risk rule, all double stops in a day <= 2% of account, so account = 50 x the day's total credit; daily return
= day P&L / account. ENV: DELTA, WING, TIMES. IS <= 2023 | OOS 2024+.
TK=QQQ runs the same on QQQ 0DTE (daily expiries 2022-11-14+; WING=3 ~ SPX 30 points; settled at the QQQ close,
early assignment ignored). IV=1m checks stops on 1-minute NBBO marks (cache from dl_chain1m.py)."""
import os
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.intraday import frame

TK, IV = os.environ.get('TK', 'SPXW'), os.environ.get('IV', '5m')
ETF = 'SPY' if TK == 'SPXW' else TK
DELTA, WING = float(os.environ.get('DELTA', .12)), float(os.environ.get('WING', 30 if TK == 'SPXW' else 3))
TIMES = os.environ.get('TIMES', '09:45,10:15,11:15,12:15,13:15,14:15,15:15').split(',')
NICKEL = float(os.environ.get('NICKEL', .05 if TK == 'SPXW' else .01))  # buy-back price; 0.05 is ~25% of a QQQ short
FEE = .0065  # $0.65 a leg, in index/share points (x100 multiplier)
spy = data.bars(ETF)['close']
days = [d for d in spy.index[spy.index >= '2021-01-01'] if d >= pd.Timestamp('2022-05-16') or d.weekday() in (0, 2, 4)] \
    if TK == 'SPXW' else list(spy.index[spy.index >= '2022-11-14'])


def pick(x, right):
    """(short strike, long strike) at the mark, or None."""
    b, a, sgn = ('Pb', 'Pa', -1) if right == 'P' else ('Cb', 'Ca', 1)
    o = x[(x.strike - x.S) * sgn > 0]
    if o.empty:
        return None
    iv = vol.implied_vol((o[b] + o[a]) / 2, o.S, o.strike, o['T'], right, o.r)
    dl = np.abs(vol.bs_delta(o.S, o.strike, o['T'], iv, right, o.r))
    if np.isnan(dl).all():
        return None
    s = o.strike.to_numpy()[np.nanargmin(np.abs(dl - DELTA))]
    want = s + sgn * WING
    ls = o.strike.to_numpy()[np.abs(o.strike.to_numpy() - want).argmin()]
    return (s, ls) if abs(ls - want) <= WING / 6 else None


def run(g, C, t0, fill):
    x0 = g[g.t == t0].set_index('strike')
    sides = {r: pick(x0.reset_index(), r) for r in 'PC'}
    if any(v is None for v in sides.values()):
        return None
    q = {(r, k): g[g.strike == k].set_index('t')[[r + 'b', r + 'a']].set_axis(['b', 'a'], axis=1).loc[t0:]
         for r, (s, l) in sides.items() for k in (s, l)}
    sfill = {r: x0.loc[s, r + ('m' if 'Cm' in x0 else 'b')] for r, (s, l) in sides.items()}
    lfill = {r: x0.loc[l, r + ('m' if 'Cm' in x0 else 'a')] for r, (s, l) in sides.items()}
    credit = sum(sfill[r] - lfill[r] for r in 'PC')
    if credit <= 0:
        return None
    pnl, stops, legs, ev = credit, 0, 4, []
    for r, (s, l) in sides.items():
        stop, qs, ql = sfill[r] + credit, q[(r, s)], q[(r, l)]
        out = None
        for t in qs.index[1:]:
            if qs.a[t] >= stop:
                out = ('stop', t, stop if fill == 'trigger' else qs.a[t]); break
            if qs.a[t] <= NICKEL:
                out = ('nickel', t, qs.a[t]); break
        if out is None:  # held to the close
            iv_ = lambda k: max((k - C) if r == 'P' else (C - k), 0)
            pnl += -iv_(s) + iv_(l)
        elif out[0] == 'stop':
            stops += 1
            lb = ql.b.loc[:out[1]].dropna()   # no long quote at the stop mark: its last known bid, not 0
            lb = lb.iloc[-1] if len(lb) else 0.0
            ev.append(dict(right=r, strike=s, long=l, t=out[1], stop=stop, ask=qs.a[out[1]], lb=lb))
            pnl += -out[2] + lb
            legs += 2
        else:  # long left to expire worthless-ish
            pnl += -out[2] + max((l - C) if r == 'P' else (C - l), 0)
            legs += 1
    return dict(credit=credit, pnl=pnl - legs * FEE, stops=stops, risk=WING - credit, ev=ev,  # legs for beic_1s.py
                **{k + r: v for r, (s, l) in sides.items() for k, v in (('s', s), ('l', l), ('f', sfill[r]))})


rows, evs = [], []
for d in days:
    try:
        g, b5 = frame(TK, d, d, IV), data.bars_5m(ETF, f'{d:%Y-%m-%d}')
    except Exception as e:
        continue
    if g is None or b5 is None or not len(b5) or not (g.t == '15:55').any():
        continue
    if os.environ.get('MID'):  # IBKR-style mid fills on every leg; MID=entry: opening orders only
        for r in 'CP':
            g[r + 'm'] = (g[r + 'b'] + g[r + 'a']) / 2
            if os.environ['MID'] != 'entry':
                g[r + 'b'] = g[r + 'a'] = g[r + 'm']
    C = g[g.t == '15:55'].S.iloc[0] * spy[d] / b5.open.iloc[-1]
    for t0 in TIMES:
        if not (g.t == t0).any():
            continue
        for fill in ('mark', 'trigger'):
            o = run(g, C, t0, fill)
            if o:
                ev = o.pop('ev')
                evs += [dict(d=d, t0=t0, **e) for e in ev] if fill == 'mark' else []
                rows.append(dict(d=d, t=t0, fill=fill, C=C, **o))
df = pd.DataFrame(rows)
_dst = f'engine/.cache/zerodte_beic_stops_{TK}_{IV}' + ('_mid' + os.environ['MID'] if os.environ.get('MID') else '') + '.parquet'
_tmp = str(_dst) + ".tmp"
pd.DataFrame(evs).to_parquet(_tmp)  # stop events for tick_stops.py
os.replace(_tmp, _dst)
_dst = f'engine/.cache/zerodte_beic_{DELTA}_{WING:.0f}' + ('' if (TK, IV) == ('SPXW', '5m') else f'_{TK}_{IV}') + '' + ('_mid' + os.environ['MID'] if os.environ.get('MID') else '') + '.parquet'
_tmp = str(_dst) + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, _dst)

sh = lambda r: r.mean() / r.std() * np.sqrt(252)
print(f"{TK} 0DTE break-even IC, {IV} marks, delta {DELTA}, wing {WING:.0f}, {df.d.nunique()} days, times {TIMES}")
for fill, x in df.groupby('fill'):
    print(f"\n[{fill} fills] per trade: n {len(x)}, credit {x.credit.mean():.2f}, mean P&L {x.pnl.mean():+.3f} pts "
          f"(t {x.pnl.mean() / x.pnl.std() * np.sqrt(len(x)):+.1f}), double stop {(x.stops == 2).mean():.1%}, "
          f"one stop {(x.stops == 1).mean():.1%}, no stop {(x.stops == 0).mean():.1%}")
    for t, y in x.groupby('t'):
        print(f"  {t}: n {len(y)} P&L {y.pnl.mean():+.3f} t {y.pnl.mean() / y.pnl.std() * np.sqrt(len(y)):+.1f} dbl {(y.stops == 2).mean():.0%}")
    dd = x.groupby('d').agg(pnl=('pnl', 'sum'), cr=('credit', 'sum'))
    ret = dd.pnl / (50 * dd.cr)
    ret = ret.reindex(spy.index[(spy.index >= ret.index[0]) & (spy.index <= ret.index[-1])], fill_value=0)   # no-trade sessions = 0 (sqrt(252) Sharpe)
    for name, m in (('all', ret.index.year > 0), ('IS', ret.index.year <= 2023), ('OOS', ret.index.year >= 2024)):
        r = ret[m]
        eq = (1 + r).cumprod()
        yrs = (r.index[-1] - r.index[0]).days / 365.25
        print(f"  book {name}: CAGR {100 * (eq.iloc[-1] ** (1 / yrs) - 1):+.1f}% Sharpe {sh(r):.2f} "
              f"DD {100 * (eq / eq.cummax().clip(lower=1) - 1).min():.1f}% days {r.index.isin(dd.index).sum()}")
    print("  by year %: " + " ".join(f"{y}:{100 * ((1 + r).prod() - 1):+.1f}" for y, r in ret.groupby(ret.index.year)))
