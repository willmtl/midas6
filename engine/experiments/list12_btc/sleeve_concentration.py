# Idea 99: do the adopted BTC sleeves still add to the live stack without their biggest episode / best year?
# Stack: live variant (stack_iter_check "A+3D take 4x, wait"), daily equity 2020-03 -> 2026-12.
# Main sleeve 15%: BTC close > close 20d ago AND NUPL (1 - 1/MVRV, Coin Metrics) > its 180d SMA AND +DI(14) > -DI(14),
#   only while QQQ > 200d SMA; prior-close signals, 10 bp a side. (Binance L/S filter and the x1.5 boost left out.)
# OI-reset sleeve 5%: Bybit OI <= 30d ago and >= 10% under its 30d max, then 7 days within a 5% range, buy, hold 20d.
# Blend = stack x0.8 + 0.15 main + 0.05 reset (rest of capital assumed in the stack). Drop = sleeve set to cash on those days.
import os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from signals import pos_m, pos_r, ret
E = pd.read_csv('stack_iter_check.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']

def episodes(pos):   # contiguous holding spells -> (start, end)
    s = pos.diff().fillna(pos.iloc[0]); st, en = pos.index[s > 0], pos.index[s < 0]
    en = list(en) + [pos.index[-1]] * (len(st) - len(en)); return list(zip(st, en))

def sleeve_ret(pos):
    return ret * pos - .001 * pos.diff().abs().fillna(0)

def to_stack(r):   # compound BTC calendar-day returns onto stack trading days
    e = (1 + r).cumprod().reindex(E.index.union(r.index)).ffill().reindex(E.index); return e.pct_change().fillna(0)

se = E.pct_change().fillna(0)
def stats(r, lab):
    e = (1 + r).cumprod(); y = len(r) / 252; out = []
    for n, m in (('IS 2020-23', r.index < '2024'), ('OOS 2024+', r.index >= '2024'), ('all', r.index == r.index)):
        x = r[m]; ex = (1 + x).cumprod()
        out.append(f"{n} {(ex.iloc[-1] ** (252 / len(x)) - 1) * 100:5.1f}%/{x.mean() / x.std() * 252 ** .5:4.2f}/{(ex / ex.cummax() - 1).min() * 100:5.1f}%")
    print(f"  {lab:46s} " + ' | '.join(out))

base = se; print('CAGR / Sharpe / maxDD'); stats(base, 'stack alone')
for name, pos, w in (('main 15%', pos_m, .15), ('OI reset 5%', pos_r, .05)):
    eps = episodes(pos[pos.index >= E.index[0]]); r = sleeve_ret(pos)
    contrib = pd.Series({(s, e): (1 + r.loc[s:e]).prod() - 1 for s, e in eps}).sort_values(ascending=False)
    yr = (1 + r[r.index >= E.index[0]]).groupby(r[r.index >= E.index[0]].index.year).prod() - 1
    print(f"\n{name}: {len(eps)} episodes in the stack window; top 5 episodes " + ', '.join(f"{s.date()} {v*100:+.0f}%" for (s, e), v in contrib.head(5).items())
          + f"; share of summed episode returns from the top 1 / 3: {contrib.iloc[0] / contrib.sum() * 100:.0f}% / {contrib.head(3).sum() / contrib.sum() * 100:.0f}%")
    print('  by year: ' + ' '.join(f"{k}:{v*100:+.0f}%" for k, v in yr.items()))
    def blend(pp): return (1 - w) * se + w * to_stack(sleeve_ret(pp))
    stats(blend(pos), f'stack + {name}')
    for k in (1, 3):
        pp = pos.copy()
        for s, e in contrib.index[:k]: pp.loc[s:e] = 0
        stats(blend(pp), f'stack + {name}, without top {k} episode(s)')
    oos = contrib[[s >= pd.Timestamp('2024-01-01') for s, e in contrib.index]]   # overall top episodes may all be IS
    for k in (1, 3):
        pp = pos.copy()
        for s, e in oos.index[:k]: pp.loc[s:e] = 0
        stats(blend(pp), f'stack + {name}, without top {k} OOS episode(s)')
    for best in yr.nlargest(1).index:
        pp = pos.copy(); pp[pp.index.year == best] = 0; stats(blend(pp), f'stack + {name}, without best year {best}')
    stats((1 - w) * se, f'stack x{1-w:.2f} + cash')
