"""Follow-up on gap_count_month.py FREQ=W: QQQ long next week only if this week's net gap count (|gap|>0.25%) >= 0.
1) robustness: threshold 0/0.1/0.25/0.5/1%, net cut -1/0/+1, by era 1999-08 / 09-19 / 20 / 21-23 / 24+
2) is it just last-week momentum? same rule on last-week return >= 0, overnight-sum >= 0, intraday >= 0; OLS next week on net + ret
3) placebo 2021+: circular shift of the signal (keeps its clustering), 2000 draws, p of Sharpe and DD
4) costs: switches/yr, CAGR at 5 bp per switch
5) other ETFs 2021+: SPY IWM DIA XLK SMH
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/gap_week_qqq.py"""
import numpy as np
import pandas as pd
import yfinance as yf

ERAS = [('1999', '2008'), ('2009', '2019'), ('2020', '2020'), ('2021', '2023'), ('2024', '2026'), ('2021', '2026')]


def stats(r):
    r = r.dropna()
    eq = (1 + r).cumprod()
    return eq.iloc[-1] ** (52 / len(r)) - 1, r.mean() / r.std() * np.sqrt(52), (eq / eq.cummax().clip(lower=1) - 1).min()


def fmt(s):
    return f'{s[0]*100:5.1f}/{s[1]:5.2f}/{s[2]*100:6.1f}'


def weeks(tk):
    b = yf.download(tk, start='1993-01-01', auto_adjust=True, progress=False, multi_level_index=False)
    g = b.Open / b.Close.shift() - 1
    w = pd.DataFrame({th: (g > th).astype(int) - (g < -th) for th in [0, .001, .0025, .005, .01]}).resample('W-FRI').sum()
    w['ret'] = b.Close.resample('W-FRI').last().pct_change()
    w['on'] = np.log1p(g).resample('W-FRI').sum()                      # overnight part of the week
    w['intra'] = np.log(b.Close / b.Open).resample('W-FRI').sum()       # open-to-close part
    w = w[w.index <= b.index[-1]].copy()                                # drop a partial last week
    w['nxt'] = w.ret.shift(-1)
    return w.iloc[1:-1]


def book(w, sig, cost=0.0):
    on = sig.astype(float)
    return (w.nxt * on - on.diff().abs().fillna(0) * cost)


w = weeks('QQQ')
print('1) QQQ rule long next week if net(th) >= k, CAGR/Sharpe/DD; B&H first')
rows = []
for a, b in ERAS:
    s = w[a:b]
    r = {'era': f'{a}-{b}', 'B&H': fmt(stats(s.nxt))}
    for th in [0, .001, .0025, .005, .01]:
        r[f'{th*100:.2f}% k0'] = fmt(stats(book(s, s[th] >= 0)))
    for k in [-1, 1]:
        r[f'0.25% k{k:+d}'] = fmt(stats(book(s, s[.0025] >= k)))
    rows.append(r)
print(pd.DataFrame(rows).to_string(index=False))

print('\n2) other signals, same eras: long next week if ... >= 0')
rows = []
for a, b in ERAS:
    s = w[a:b]
    rows.append({'era': f'{a}-{b}', 'net 0.25%': fmt(stats(book(s, s[.0025] >= 0))), 'week ret': fmt(stats(book(s, s.ret >= 0))),
                 'overnight': fmt(stats(book(s, s.on >= 0))), 'intraday': fmt(stats(book(s, s.intra >= 0))),
                 'corr(net,ret)': round(s[.0025].corr(s.ret), 2), 'corr(net,on)': round(s[.0025].corr(s.on), 2)})
print(pd.DataFrame(rows).to_string(index=False))
for a, b in [('2009', '2019'), ('2021', '2023'), ('2024', '2026')]:
    s = w[a:b].dropna()
    X = np.column_stack([np.ones(len(s)), s[.0025] / s[.0025].std(), s.ret / s.ret.std(), s.on / s.on.std()])
    beta, res = np.linalg.lstsq(X, s.nxt, rcond=None)[:2]
    se = np.sqrt(np.diag(res[0] / (len(s) - 4) * np.linalg.inv(X.T @ X)))
    print(f'  OLS nxt% {a}-{b} per 1 sd:  net {beta[1]*100:+.2f} (t {beta[1]/se[1]:+.1f})  ret {beta[2]*100:+.2f} (t {beta[2]/se[2]:+.1f})'
          f'  overnight {beta[3]*100:+.2f} (t {beta[3]/se[3]:+.1f})')

print('\n3) placebo 2021+: circular shift of the signal, 2000 draws')
s = w['2021':]
sig = (s[.0025] >= 0).values
real = stats(book(s, pd.Series(sig, s.index)))
rng = np.random.default_rng(0)
pl = np.array([stats(book(s, pd.Series(np.roll(sig, k), s.index)))
               for k in rng.integers(4, len(sig) - 4, 2000)])
print(f'  real {fmt(real)}  in-market {sig.mean():.0%}  placebo median Sharpe {np.median(pl[:,1]):.2f} DD {np.median(pl[:,2])*100:.1f}'
      f'  p(Sharpe) {(pl[:,1] >= real[1]).mean():.3f}  p(DD) {(pl[:,2] >= real[2]).mean():.3f}  p(CAGR) {(pl[:,0] >= real[0]).mean():.3f}')

print('\n4) costs 2021+')
sw = pd.Series(sig.astype(float)).diff().abs().sum() / len(sig) * 52
for c in [0, .0005, .001]:
    print(f'  {c*1e4:3.0f} bp/switch ({sw:.0f} switches/yr): {fmt(stats(book(s, s[.0025] >= 0, c)))}   B&H {fmt(stats(s.nxt))}')

print('\n5) other ETFs, net 0.25% >= 0 rule vs B&H, 2021-23 | 24+')
for tk in ['SPY', 'IWM', 'DIA', 'XLK', 'SMH']:
    x = weeks(tk)
    print(f'  {tk}  ' + '  |  '.join(f'{fmt(stats(book(x[a:b], x[a:b][.0025] >= 0)))} vs {fmt(stats(x[a:b].nxt))}'
                                    for a, b in [('2021', '2023'), ('2024', '2026')]))
