"""Does the number of gap ups / gap downs in a month predict the next month?
Gap = open_t / close_{t-1} - 1; a gap day needs |gap| > TH (default 0.25%, also 0 = any gap).
Per calendar month: n_up, n_dn, net = n_up - n_dn, share of trading days.
A) Index ETFs (yfinance total-return bars 1993+): next-month return by net-gap tercile (expanding, point in time),
   corr / t of net vs next month, era splits 1993-08 / 09-19 / 20+ / 2021+; standalone timing:
   long next month when net >= 0 (or top tercile), else cash (0), vs buy and hold.
B) Top 500 US stocks/ETFs by dollar volume each January (point in time, delisted included, as bb_rsi_standalone.py) 2021+:
   each month-end, sort stocks by n_up, n_dn, net; equal-weight quintile next-month return minus the universe mean,
   t over months; long-only top quintile book CAGR/Sharpe/DD vs SPY. Split 2021-2023 | 2024+.
  FREQ=W: same on calendar weeks (next week). START=2021: eras 2021-2023 / 2024+ / 2021+ only.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/gap_count_month.py"""
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data
from engine.experiments.auditor_scan import prices


def members(year, top=500):   # as bb_rsi_standalone.members (that module runs its study on import)
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:top]]

pd.set_option('display.width', 220)
import os
THS = [0.0025, 0.0]
FREQ, PER, WARM, FULL = ('W-FRI', 52, 156, 4) if os.environ.get('FREQ') == 'W' else ('ME', 12, 36, 15)   # FREQ=W: weeks instead of months
ERAS = [('1993', '2008'), ('2009', '2019'), ('2020', '2026'), ('2021', '2026')]
if os.environ.get('START') == '2021':   # 2021+ only; tercile cuts still use the earlier history (point in time)
    ERAS = [('2021', '2023'), ('2024', '2026'), ('2021', '2026')]


def t(x):
    x = pd.Series(x).dropna()
    return x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 and x.std() > 0 else np.nan


def stats(r, per=PER):   # r: periodic returns
    r = r.dropna()
    if len(r) < 3:
        return 'n/a'
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (per / len(r)) - 1
    sh = r.mean() / r.std() * np.sqrt(per) if r.std() > 0 else np.nan
    return f'{cagr*100:6.1f} / {sh:5.2f} / {(eq / eq.cummax().clip(lower=1) - 1).min()*100:6.1f}'


def monthly(o, c, th):
    g = o / c.shift() - 1
    m = pd.DataFrame({'up': g > th, 'dn': g < -th, 'n': g.notna()}).resample(FREQ).sum()
    m['net'] = m.up - m.dn
    m['ret'] = c.resample(FREQ).last().pct_change()
    m['nxt'] = m.ret.shift(-1)
    return m[m.n > 0]


print(f'FREQ {FREQ}: next = next period')
print('A) index ETFs, next-month total return by this month\'s gap counts')
for tk in ['SPY', 'QQQ', 'IWM', 'DIA']:
    raw = yf.download(tk, start='1993-01-01', auto_adjust=True, progress=False, multi_level_index=False)
    for th in THS:
        m = monthly(raw.Open, raw.Close, th).iloc[1:-1]   # drop the first (no prior close) and the running month
        m.loc[m.index[-1], 'nxt'] = np.nan   # its next period is the running (partial) one
        print(f'\n== {tk} |gap|>{th*100:.2f}%  {m.index[0]:%Y-%m}..{m.index[-1]:%Y-%m}  months {len(m)}'
              f'  avg up {m.up.mean():.1f} / dn {m.dn.mean():.1f} per month (of {m.n.mean():.1f} days)')
        # tercile cut from the expanding history only (no look-ahead), 36-month warm-up
        lo = m.net.expanding(WARM).quantile(1 / 3).shift()
        hi = m.net.expanding(WARM).quantile(2 / 3).shift()
        m['terc'] = np.select([m.net <= lo, m.net >= hi], ['low', 'high'], 'mid')
        m.loc[lo.isna(), 'terc'] = np.nan
        rows = []
        for a, b in ERAS:
            s = m[a:b].dropna(subset=['nxt'])
            r = {'era': f'{a}-{b}', 'n': len(s), 'corr up': s.up.corr(s.nxt), 'corr dn': s.dn.corr(s.nxt),
                 'corr net': s.net.corr(s.nxt), 'all %': s.nxt.mean() * 100}
            for k in ['low', 'mid', 'high']:
                x = s.nxt[s.terc == k]
                r[f'{k} %'], r[f'{k} n'] = x.mean() * 100, len(x)
            x = s.nxt[s.terc == 'high'] - s.nxt.mean()
            r['t hi-all'] = t(s.nxt[s.terc == 'high'] - s.nxt[s.terc != 'high'].mean())
            r['t lo-all'] = t(s.nxt[s.terc == 'low'] - s.nxt[s.terc != 'low'].mean())
            r['bh'] = stats(s.nxt)
            r['net>=0'] = stats(s.nxt.where(s.net >= 0, 0))
            r['net<0'] = stats(s.nxt.where(s.net < 0, 0))
            r['not low'] = stats(s.nxt.where(s.terc != 'low', 0))
            rows.append(r)
        print(pd.DataFrame(rows).round(3).to_string(index=False))
print('  timing columns: CAGR / Sharpe / max DD, monthly, cash 0')

print('\nB) top 500 stocks by dollar volume (PIT), cross-section 2021+. loading...')
TH = THS[0]
M = []
for y in range(2021, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        m = monthly(b.adj_open, b.adj_close, TH)
        m = m[m.index.year == y].iloc[:-1] if b.index[-1] < pd.Timestamp(f'{y}-12-01') else m[m.index.year == y]
        M.append(m.assign(tk=tk))
P = pd.concat(M).reset_index(names='m').dropna(subset=['nxt'])
P = P[P.n >= FULL]   # full periods only
P = P[P.m < P.m.max()]   # the last period's next is the running (partial) one
print('stock-months', len(P), ' avg up', round(P.up.mean(), 2), 'dn', round(P.dn.mean(), 2))
spy = data.bars('SPY', start='2020-12-01').adj_close.resample(FREQ).last().pct_change().shift(-1)
for f in ['up', 'dn', 'net']:
    P['q'] = P.groupby('m')[f].transform(lambda x: pd.qcut(x.rank(method='first'), 5, labels=False))
    ex = P.groupby(['m', 'q']).nxt.mean().unstack() .sub(P.groupby('m').nxt.mean(), axis=0)
    print(f'\n== sort on {f}: quintile next-month excess vs universe, % (q4 = most {f})')
    for name, sl in [('all', slice(None)), ('2021-2023', slice('2021', '2023')), ('2024+', slice('2024', None))]:
        e = ex.loc[sl]
        print(f'  {name:10s} ' + '  '.join(f'q{q} {e[q].mean()*100:+.2f} (t {t(e[q]):+.1f})' for q in range(5))
              + f'   q4-q0 {(e[4]-e[0]).mean()*100:+.2f} t {t(e[4]-e[0]):+.1f}')
    for q in [0, 4]:
        r = P[P.q == q].groupby('m').nxt.mean()
        print(f'  long q{q} book (CAGR/Sharpe/DD)  all {stats(r)} | 21-23 {stats(r[:"2023"])} | 24+ {stats(r["2024":])}')
ew = P.groupby('m').nxt.mean()
s = spy.reindex(ew.index)
print(f'\n  EW universe   all {stats(ew)} | 21-23 {stats(ew[:"2023"])} | 24+ {stats(ew["2024":])}')
print(f'  SPY           all {stats(s)} | 21-23 {stats(s[:"2023"])} | 24+ {stats(s["2024":])}')
