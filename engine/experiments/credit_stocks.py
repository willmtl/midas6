"""Wide credit spread as a stock-buying signal (2026-12-26; idea saved in reports/credit_wide.md: in wide-spread episodes since
2007 SPY beat HYG over 12m in 4 of 6).
Spread = BAA10Y daily (Moody's Baa minus 10y Treasury, 1986+), used from the day after its date (fredc lag 1).
Triggers (percentile vs trailing 10 years of daily values, no look-ahead):
  wide   spread >= 80th pct
  turn   wide and spread >= 5% below its 60-session max (peak passed)
  widen  60-session change >= 80th pct
A. Episodes (first day on after 60 sessions off): SPY (1993+) and QQQ (1999+) total return over the next 20/60/120/250
   sessions, each episode listed, vs the median of all days; IS <= 2014, OOS 2015+.
B. Main strategy (mix_sweep, IS Sharpe >= 3.1 row) with a QQQ / SPY overlay active while the trigger is on, refit.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/credit_stocks.py"""
exec(open('engine/experiments/ideas100b/mixh.py').read())
sys.path.insert(0, 'engine/experiments')
from income_etfs import total_return

s = fredc('BAA10Y', 1)
pc = s.rolling(2520, min_periods=1260).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
ch = s.diff(60)
pch = ch.rolling(2520, min_periods=1260).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
TRIG = {'wide': pc >= .8, 'turn': (pc >= .8) & (s <= .95 * s.rolling(60).max()), 'widen': pch >= .8}
print(f"Now ({s.index[-1].date()}): BAA10Y {s.iloc[-1]:.2f}pp, pct vs trailing 10y {pc.iloc[-1]*100:.0f}; "
      f"wide trigger {s.iloc[-2520:-1].quantile(.8):.2f}pp; 60d change pct {pch.iloc[-1]*100:.0f}")

TR = {tk: total_return(tk, '1993-01-01')[0] for tk in ('SPY', 'QQQ')}
H = (20, 60, 120, 250)
for name, on in TRIG.items():
    print(f"\n== {name}: on {on[on.index >= '1996'].mean():.0%} of days since 1996")
    starts = []
    for d in on[on].index:
        if not starts or (on.loc[starts[-1]:d].shape[0] > 60 and not on.loc[:d].iloc[-61:-1].any()): starts.append(d)
    print('  start       spread pct | SPY ' + ' '.join(f'{h:>6}' for h in H) + ' | QQQ ' + ' '.join(f'{h:>6}' for h in H))
    fw = {tk: {h: [] for h in H} for tk in TR}
    for d in starts:
        cells = []
        for tk, tr in TR.items():
            i = tr.index.searchsorted(d)
            for h in H:
                v = tr.iloc[i + h] / tr.iloc[i] - 1 if i > 0 and i + h < len(tr) else np.nan
                if not np.isnan(v): fw[tk][h].append((d, v))
                cells.append(f'{v*100:+6.1f}' if not np.isnan(v) else '     .')
        print(f'  {d.date()}  {s.loc[:d].iloc[-1]:5.2f} {pc.loc[:d].iloc[-1]*100:3.0f} | SPY ' + ' '.join(cells[:4]) + ' | QQQ ' + ' '.join(cells[4:]))
    for tk, tr in TR.items():
        for lab, lo, hi in (('IS <=2014', '1900', '2014-12-31'), ('OOS 2015+', '2015', '2100')):
            parts = []
            for h in H:
                v = pd.Series({d: x for d, x in fw[tk][h] if lo <= str(d.date()) <= hi}) if fw[tk][h] else pd.Series(dtype=float)
                v = v[(v.index >= lo) & (v.index <= hi)] if len(v) else v
                allf = (tr.shift(-h) / tr - 1).loc[lo:hi].dropna()
                if len(v) == 0: parts.append(f'{h}: n0'); continue
                parts.append(f'{h}: med {v.median()*100:+.1f} vs all {allf.median()*100:+.1f}, win {(v > 0).mean():.0%}, n{len(v)}, worst {v.min()*100:+.1f}')
            print(f'  {tk} {lab}: ' + ' | '.join(parts))

print('\nB. Main strategy + stock overlay while the trigger is on (refit; 2020-04+)')
w0 = main()
for tk in ('QQQ', 'SPY'):
    r = TR[tk].pct_change().reindex(ix).fillna(0)
    for name, on in TRIG.items():
        a = pv(on)
        print(f"  {tk} {name}: on {a[ix >= '2020-04'].mean():.0%} of days; activity corr with btc capitulation "
              f"{np.corrcoef(a, A0['btc capitulation'])[0, 1]:+.2f}")
        overlay(f'+{tk} while {name}', {f'{tk} {name}': (r, a)})
