"""Noise-area intraday momentum (Zarattini, Aziz & Barbon 2024 "Beat the Market"; video 0R9pRVGbnY8: the only winner of 7 viral
NQ day-trading strategies, ~+$24k on 1 MNQ 2020-2026, win 41%, 10 days = 58% of profit, ~flat 2010-19), 2026-12-23.
Rules (paper): sigma(m) = mean over the previous 14 sessions of |close at minute m / session open - 1|. UB = max(open, prev close) *
(1 + sigma), LB = min(open, prev close) * (1 - sigma). At every :00 and :30 from 10:00 to 15:30: long if close > UB, short if
close < LB; trailing exit at the same checks when the close crosses back through max(UB, VWAP) (long) / min(LB, VWAP) (short);
flat at 16:00. Filled at the check's close, 1 bp a side. 1x notional and the paper's sizing (2% daily vol target, max 4x).
SPY/QQQ/IWM 1m RTH bars 2020-2026. Tails per no-average-verdicts.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/noise_band.py"""
import numpy as np
import pandas as pd
from engine.experiments.vwap_fade import bars1

COST = .0001


def daily(tk, look=14, cost=COST, b=None, sz=1):
    """Daily returns of the rules; b = RTH bars with close/open/vwap at sz-minute bars (default: the 1m bars of tk)."""
    b = bars1(tk) if b is None else b
    nb = 390 // sz
    m = (b.index.hour * 60 + b.index.minute - 570) // sz
    d = b.index.date
    C = pd.DataFrame({'d': d, 'm': m, 'c': b.close.values}).pivot(index='d', columns='m', values='c').ffill(axis=1)
    V = pd.DataFrame({'d': d, 'm': m, 'v': b.vwap.values}).pivot(index='d', columns='m', values='v').ffill(axis=1)
    O = b.open.groupby(d).first().reindex(C.index)
    C = C[C.columns[C.columns < nb]]
    full = C.notna().all(axis=1) & (C.shape[1] == nb)
    C, V, O = C[full], V.loc[C[full].index], O[full]
    pc = C[nb - 1].shift(1)
    split = (O / pc - 1).abs() > .25                     # unadjusted bars: skip split days
    sig = (C.div(O, axis=0) - 1).abs().rolling(look).mean().shift(1)
    UB = sig.add(1).mul(np.maximum(O, pc), axis=0)
    LB = (1 - sig).mul(np.minimum(O, pc), axis=0)
    rows = []
    for day in C.index[15:]:
        if split[day] or np.isnan(pc[day]):
            continue
        c, v, ub, lb = C.loc[day].values, V.loc[day].values, UB.loc[day].values, LB.loc[day].values
        pos, px, r, side = 0, 0., 0., 0
        for k in range(30 // sz - 1, 360 // sz, 30 // sz):   # 1m: bar 9:59 closes at 10:00 ... bar 15:29 at 15:30
            if pos == 1 and c[k] < max(ub[k], v[k]) or pos == -1 and c[k] > min(lb[k], v[k]):
                r += pos * (c[k] / px - 1) - cost
                pos = 0
            if pos == 0 and (c[k] > ub[k] or c[k] < lb[k]):
                pos, px = (1 if c[k] > ub[k] else -1), c[k]
                side |= 1 if pos == 1 else 2
                r -= cost
        if pos:
            r += pos * (c[nb - 1] / px - 1) - cost
        rows.append((day, r, side, c[nb - 1] / pc[day] - 1))
    D = pd.DataFrame(rows, columns=['d', 'r', 'side', 'bh']).set_index('d')
    D.index = pd.to_datetime(D.index)
    vol = D.bh.rolling(14).std().shift(1)
    D['rv'] = D.r * np.minimum(4, .02 / vol).fillna(1)
    return D


def st(x):
    if len(x) < 20:
        return 'n/a'
    eq = (1 + x).cumprod()
    return (f"Sh {x.mean() / x.std() * 252 ** .5:+.2f} CAGR {eq.iloc[-1] ** (252 / len(x)) - 1:+.1%} "
            f"DD {(eq / eq.cummax() - 1).min():+.1%}")


out = [__doc__.split('\n')[0]]
for tk in (('SPY', 'QQQ', 'IWM') if __name__ == '__main__' else ()):
    D = daily(tk)
    out.append(f"\n{tk} {D.index[0]:%Y-%m}..{D.index[-1]:%Y-%m}, {len(D)} days, traded {(D.side > 0).mean():.0%}; "
               f"buy & hold {st(D.bh)}")
    for col, lab in (('r', '1x'), ('rv', 'vol-target 2%, max 4x')):
        x = D[col]
        out.append(f"  {lab:22s} all {st(x)} | IS20-23 {st(x[:'2023'])} | OOS24+ {st(x['2024':])}")
    x = D.r[D.side > 0]
    srt = x.sort_values(ascending=False)
    out.append(f"  1x traded days: win {(x > 0).mean():.0%} mean {x.mean() * 1e4:+.1f}bp median {x.median() * 1e4:+.1f}bp | "
               f"sum {x.sum():+.1%}, top 10 days {srt[:10].sum():+.1%}, top 5% {srt[:len(x) // 20].sum():+.1%}, "
               f"rest {srt[len(x) // 20:].sum():+.1%} | Sh without top 10 days "
               f"{D.r.drop(srt.index[:10]).mean() / D.r.drop(srt.index[:10]).std() * 252 ** .5:+.2f}")
    out.append('  by year (1x): ' + ' '.join(f"{y} {g.sum():+.1%}" for y, g in D.r.groupby(D.index.year)))
    out.append(f"  corr with buy & hold {D.r.corr(D.bh):+.2f}; down days of B&H (<-1%): mean {D.r[D.bh < -.01].mean() * 1e4:+.1f}bp "
               f"n {(D.bh < -.01).sum()}")
    D.to_pickle(f"engine/reports/noise_band_{tk}.pkl")
    print('\n'.join(out[-7:]), flush=True)
if __name__ == '__main__':
    open('engine/reports/noise_band.txt', 'w').write('\n'.join(out) + '\n')
