"""5-bar close z-score mean reversion (video 7G8HOUttqIw, "4,360 SPY mean-reversion backtests": the best lead, daily long-only,
z = (close - mean5) / std5, entry z < -1, open-to-open execution on the next bar; holdout Nov 2019-Jul 2026 Sh ~0.97), 2026-12-23.
Exit when z >= 0 (assumed; the video doesn't state it). Signal on the close, trade the next open, 1 bp a side.
Also video 3l5YrQl9mnk's "buy Nasdaq overnight only after a red day" with daily bars (close to next open, 1 bp a side).
Daily adjusted bars 2000-2026; IS 2020-23 / OOS 2024+; tails = share of P&L from the top 5% of days.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/zscore5.py"""
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4
PER = (('all  ', '2000', '2027'), ('00-19', '2000', '2020'), ('IS   ', '2020', '2024'), ('OOS  ', '2024', '2027'))


def zpos(b, look=5, th=1.0, ex=0.0):
    c = b.adj_close
    z = (c - c.rolling(look).mean()) / c.rolling(look).std()
    p, s = 0, []
    for v in z.values:
        p = 1 if v < -th else 0 if v >= ex else p
        s.append(p)
    return pd.Series(s, c.index)


def oto(b, sig):
    """daily returns of holding open-to-open from the open after each signal day"""
    o = b.adj_open
    held = sig.shift(1).fillna(0)  # position during the open(t) -> open(t+1) interval
    r = held * (o.shift(-1) / o - 1) - held.diff().abs().fillna(0) * COST
    return r.fillna(0)


def night(b, red=True):
    c, o = b.adj_close, b.adj_open
    sig = (c < c.shift(1)) if red else pd.Series(True, c.index)
    return (sig * (o.shift(-1) / c - 1 - 2 * COST)).fillna(0)


def st(r):
    if r.std() == 0:
        return 'flat'
    eq = (1 + r).cumprod()
    cg = eq.iloc[-1] ** (252 / len(r)) - 1
    top = r.sort_values()[-max(1, int((r != 0).sum() * .05)):].sum()
    return (f"Sh {r.mean() / r.std() * 252 ** .5:+.2f} CAGR {cg * 100:+5.1f} DD {(eq / eq.cummax() - 1).min() * 100:5.1f} "
            f"exp {(r != 0).mean():3.0%} top5% {top / r.sum() * 100 if r.sum() > 0 else np.nan:4.0f}%")


if __name__ == '__main__':
    out = [__doc__.split('\n')[0]]
    for tk in ('SPY', 'QQQ', 'IWM'):
        b = data.bars(tk, '1999-01-01')
        bh = b.adj_close.pct_change().fillna(0)
        rows = {'buy & hold': bh}
        for look, th in ((5, 1.0), (5, 1.5), (10, 1.0), (3, 1.0)):
            rows[f'z{look} < -{th}'] = oto(b, zpos(b, look, th))
        rows['z5 < -1 delay+1'] = oto(b, zpos(b).shift(1).fillna(0))
        rows['every night'] = night(b, False)
        rows['night after red'] = night(b)
        out.append(f"\n{tk}")
        for nm, r in rows.items():
            out.append(f" {nm}")
            for pn, lo, hi in PER:
                out.append(f"  {pn} {st(r[(r.index >= lo) & (r.index < hi)])}")
    open('engine/reports/zscore5.txt', 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
