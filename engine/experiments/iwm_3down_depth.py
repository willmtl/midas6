"""3 down days hold 5 on IWM, split by the size of the 3-day drop (2026-12-24). Same rule as smallcap_signals.py: three
down closes, buy at the signal-day close, hold 5 sessions, 2 bp a side; with and without the close > SMA200 filter.
Buckets by the 3-day % drop, then "trade only when the drop >= X" variants added 1x to the stack ("A+3D take 4x, wait")
over bills, all / IS 2020-23 / OOS 2024+. Tails per no-average-verdicts: median trade, Sharpe without the best 10 days.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/iwm_3down_depth.py [XBI]"""
import sys
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data

COST = 2e-4
TK = sys.argv[1] if len(sys.argv) > 1 else 'IWM'
b = data.bars(TK, '2000-01-01')
c = b.adj_close.astype(float)
r = c.pct_change()
drop = -(c / c.shift(3) - 1) * 100                      # 3-day % fall, positive
down3 = (c.diff() < 0).rolling(3).sum() == 3
up200 = c > c.rolling(200).mean()
fwd = c.shift(-5) / c - 1 - 2 * COST                    # 5-session trade, net

E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
stk = E.pct_change().dropna()
f = yf.download('BIL', start='2015-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change()
sh = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0.0


def stream(sig, h=5):
    """Daily returns of the 1x book: in IWM for the 5 sessions after each signal (no overlap)."""
    pos, i, s = pd.Series(0.0, c.index), 0, sig.values
    while i < len(s) - 1:
        if s[i]:
            pos.iloc[i + 1:i + 1 + h] = 1.0
            i += h
        else:
            i += 1
    return pos * r - COST * pos.diff().abs().fillna(0)


out = [__doc__.split('\n')[0], f"{TK} {c.index[0].date()}..{c.index[-1].date()}"]
for flt, ok in (('SMA200 filter', up200), ('no filter', pd.Series(True, c.index))):
    sig = down3 & ok
    t = pd.DataFrame({'drop': drop[sig], 'fwd': fwd[sig]}).dropna()
    out.append(f"\n== {flt}: {len(t)} signal days (overlapping)")
    t['bucket'] = pd.cut(t['drop'], [0, 1.5, 3, 5, 100], labels=['<1.5%', '1.5-3%', '3-5%', '>5%'])
    for p, (a, z) in {'2000-19': ('2000', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2100')}.items():
        g = t[a:z].groupby('bucket', observed=False)['fwd']
        out.append(f"  {p}: " + ' | '.join(f"{k} n={len(v)} med {v.median() * 100:+.2f}% win {(v > 0).mean() * 100:.0f}%"
                                           for k, v in g))
    for x in (0, 1.5, 2, 3, 4, 5, 6, 7):
        p = stream(sig & (drop >= x))
        top = p.nlargest(10).index
        m = pd.concat([stk, p - f.reindex(p.index).fillna(0)], axis=1, join='inner').dropna()
        mix = m.iloc[:, 0] - f.reindex(m.index).fillna(0) + m.iloc[:, 1]
        base = m.iloc[:, 0] - f.reindex(m.index).fillna(0)
        eq = (1 + p).cumprod()
        out.append(f"  drop>={x}%: trades {int((p.ne(0) & p.shift().eq(0)).sum())} | Sh 2000+ {sh(p):.2f} "
                   f"2000-19 {sh(p[:'2019']):.2f} 2020+ {sh(p['2020':]):.2f} | ex best10 {sh(p.drop(top)):.2f} | "
                   f"DD {(eq / eq.cummax() - 1).min() * 100:.0f}% | stack {sh(base):.2f}->{sh(mix):.2f} "
                   f"IS {sh(base[:'2023']):.2f}->{sh(mix[:'2023']):.2f} OOS {sh(base['2024':]):.2f}->{sh(mix['2024':]):.2f}")
out.append('\n== knife-edge, SMA200 filter: min drop x hold (stack all / IS / OOS, ex best10)')
for x in (2.5, 3, 3.5, 4, 5, 6):
    for h in (3, 5, 7):
        p = stream(down3 & up200 & (drop >= x), h)
        m = pd.concat([stk, p - f.reindex(p.index).fillna(0)], axis=1, join='inner').dropna()
        base = m.iloc[:, 0] - f.reindex(m.index).fillna(0)
        mix = base + m.iloc[:, 1]
        out.append(f"  >={x}% hold {h}: {sh(mix):.2f} / {sh(mix[:'2023']):.2f} / {sh(mix['2024':]):.2f} | "
                   f"2000-19 {sh(p[:'2019']):.2f} | ex best10 {sh(p.drop(p.nlargest(10).index)):.2f}")
print('\n'.join(out))
open(f"engine/reports/{'iwm' if TK == 'IWM' else TK.lower()}_3down_depth.txt", 'w').write('\n'.join(out) + '\n')
