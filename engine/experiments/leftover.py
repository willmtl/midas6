"""What to do with the final wheel's leftover cash (10.7% = what 3 QQQ contracts leave idle). Final wheel on $208,623
minus the sleeve, plus the sleeve. Sleeves: (1) an IWM wheel (same rules, one IWM put ~ the sleeve); (2) QQQ and
(3) SPY (stand-in for XSP, cash-settled) 7-day put credit spreads: sell the 0.20-delta put at its bid, buy the
same-expiry put nearest (1 - w) x strike at its ask, contracts = sleeve cash // (width x 100) so the max loss fits
the cash, settled at intrinsic on the expiry close, marked at intrinsic; puts only on the wheel's put days.
(4) Cash yield: the backtest pays the full T-bill rate on all cash; IBKR pays ~0.5% less, SGOV ~0.09% less.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/leftover.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP, SLV = 208623, round(208623 * 0.107)
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'IWM')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda tk, cap, **k: wheel(bt, tk, rules(bt, tk)['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': cap, **k})[0]


def spread(tk, w, pd_=0.20, cap=SLV, mark=False):
    """Weekly put credit spreads on tk (a ticker or a Ticker; see the module doc); returns the sleeve's equity curve.
    mark: value the open spread at the short leg's ask minus the long leg's bid (intrinsic when a quote is missing)."""
    t = bt.t[tk] if isinstance(tk, str) else tk; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    cash, pos, eq, free = cap, None, {}, False                          # free: signal at the prior close (flat, no earnings block)
    for i, d in enumerate(sess):
        cash *= 1 + bt.rate.get(d, 0) / 252
        if pos and d >= pos["exp"]:                                     # settle on the expiry close
            cash -= pos["n"] * 100 * (max(pos["k"] - S[d], 0) - max(pos["kw"] - S[d], 0)); pos = None
        if pos is None and free:                                        # enter at the session after the signal, booked on it
            f = d; surf = t.surface(f, "P", bt.rate[f])
            row = pick(surf, pd_, 7, (pd_ - 0.1, pd_ + 0.1), bt.cfg.costs)
            if row is not None:
                g = surf[(surf.expiration == row.expiration) & (surf.strike < row.strike)]
                if len(g):
                    lw = g.iloc[(g.strike - (1 - w) * row.strike).abs().argmin()]
                    n = int(cash // ((row.strike - lw.strike) * 100))
                    if n:
                        cash += n * 100 * (row.bid - lw.ask)
                        pos = dict(k=row.strike, kw=lw.strike, n=n, exp=row.expiration)   # past the data end: stays open, marked
        free = pos is None and not blk.get(d, False)
        v = max(pos["k"] - S[d], 0) - max(pos["kw"] - S[d], 0) if pos else 0
        if pos and mark:
            g = t.surface(d, "P", bt.rate[d])
            g = g[g.expiration == pos["exp"]].set_index("strike") if g is not None else None
            if g is not None and pos["k"] in g.index and pos["kw"] in g.index:
                v = g.ask[pos["k"]] - g.bid[pos["kw"]]
        eq[d] = cash - (pos["n"] * 100 * v if pos else 0)
    return pd.Series(eq)


if __name__ == '__main__':
    base = W('QQQ', CAP, puts=~blk); rest = W('QQQ', CAP - SLV, puts=~blk)
    V = {'1. IWM wheel': W('IWM', SLV)}
    V |= {f'{n}. {tk} put spread {w:.0%} wide': spread(tk, w) for n, tk in (('2', 'QQQ'), ('3', 'SPY')) for w in (0.03, 0.05, 0.10)}
    res = {'final wheel (cash at T-bills)': stats(base)}
    for k, e in V.items():
        res[f'sleeve: {k}'] = stats(e.reindex(base.index).ffill())
        res[f'wheel + {k}'] = stats(rest + e.reindex(base.index).ffill())
    res['4. final wheel, cash at IBKR (T-bills - 0.5%)'] = stats(W('QQQ', CAP, puts=~blk, cash_spread=-0.005))
    res['4. final wheel, cash in SGOV (T-bills - 0.09%)'] = stats(W('QQQ', CAP, puts=~blk, cash_spread=-0.0009))
    out = pd.DataFrame({k: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100) for k, s in res.items()}).T
    print(out.round(2).to_string())
