"""Sell the rip: short-side mean reversion (video APyaYpeG6tg, Quantified Strategies "Sell the Rip"), 2026-12-23.
No captions and the article blocks fetches, so the rules are the standard ones, fixed before the run:
short when RSI(2) > 90 (rip) [with close < SMA200 = bear filter], cover on the first close below the prior day's low
(or RSI(2) < 50 variant). Signal on the close, trade the next open, 1 bp a side, borrow cost ignored.
Daily adjusted bars 2000-2026; IS 2020-23 / OOS 2024+; top5% = share of P&L from the best 5% of days.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/sell_rip.py"""
import pandas as pd
from engine import data
from engine.experiments.zscore5 import oto, st, PER


def rsi(c, n=2):
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n).mean(), (-d).clip(lower=0).ewm(alpha=1 / n).mean()
    return 100 - 100 / (1 + up / dn)


def short(b, th=90, bear=True, ex='low'):
    c, lo = b.adj_close, b.adj_low
    r2, bearish = rsi(c), c < c.rolling(200).mean()
    p, s = 0, []
    for i in range(len(c)):
        if p and (c.iloc[i] < lo.iloc[i - 1] if ex == 'low' else r2.iloc[i] < 50):
            p = 0
        elif not p and r2.iloc[i] > th and (bearish.iloc[i] or not bear):
            p = -1
        s.append(p)
    return pd.Series(s, c.index)


if __name__ == '__main__':
    out = [__doc__.split('\n')[0]]
    for tk in ('SPY', 'QQQ', 'IWM'):
        b = data.bars(tk, '1999-01-01')
        rows = {'buy & hold': b.adj_close.pct_change().fillna(0)}
        for th in (90, 95):
            rows[f'bear RSI2>{th} exit<low'] = oto(b, short(b, th))
        rows['bear RSI2>90 exit RSI<50'] = oto(b, short(b, 90, ex='rsi'))
        rows['always RSI2>90 exit<low'] = oto(b, short(b, 90, bear=False))
        out.append(f"\n{tk}")
        for nm, r in rows.items():
            out.append(f" {nm}")
            for pn, lo, hi in PER:
                out.append(f"  {pn} {st(r[(r.index >= lo) & (r.index < hi)])}")
    open('engine/reports/sell_rip.txt', 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
